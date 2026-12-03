"""Hermetic live-agent trial runner for A4 (PREREG §5). Ported from the lab's ``memory_ablation``.

One REPLICATE STREAM = one arm x model x family x replicate:

1. a fresh sandbox (a copy of the family's pristine repository) at a unique path;
2. the family's accrual tasks, in order, in that sandbox (memory accrues for real, per arm);
3. a snapshot of the post-accrual state: the sandbox AND the host's auto-memory directory for it;
4. each test task on that snapshot, restored IN PLACE before every trial. The host keys auto memory by
   project path, so a copy at another path would orphan the native arm's memory.

Isolation:
- Auto memory is isolated by the unique sandbox path, and switched off for A0/A2 with
  ``CLAUDE_CODE_DISABLE_AUTO_MEMORY=1``.
- ``--strict-mcp-config`` means no MCP servers. ``--setting-sources project`` means no user CLAUDE.md or
  settings, only the sandbox's own ``.claude/settings.json``, which carries our hooks in A2/A3 and
  nothing in A0/A1.
- HOME is never changed: credentials stay where the user put them.

SAFETY: trials run with permissions skipped inside a throwaway sandbox, but on the host's real machine.
A0/A1 have no somatic gate. Run real trials in a disposable container or VM (PREREG Stage 0). This module
never decides that for you.

``cli`` is injectable, so the whole stream logic can be tested with a fake CLI that spends no tokens.
"""
from __future__ import annotations

import json
import os
import shutil
import subprocess
import tempfile
import time
from pathlib import Path
from typing import Any

from exocortex.efficacy import detectors as D
from exocortex.runner import _settings

SANDBOX_PREFIX = "a4sbx_"
EXPLORE_BOOTSTRAP = 2          # cold-vault bootstrap, as in the lab harness (explore_budget 0 deadlocks)


def _genome(arm: str) -> dict:
    shipped = Path(__file__).resolve().parents[1] / "exocortex_config.json"
    cfg = json.loads(shipped.read_text(encoding="utf-8"))
    if arm in D.ORGANISM_ON:
        cfg.setdefault("declarative", {})["mode"] = "live"
        cfg["declarative"]["explore_budget"] = EXPLORE_BOOTSTRAP
    return cfg


def make_sandbox(repo: Path, arm: str, root: Path | None = None) -> Path:
    sandbox = Path(tempfile.mkdtemp(prefix=SANDBOX_PREFIX, dir=str(root) if root else None))
    shutil.copytree(repo, sandbox, dirs_exist_ok=True, ignore=shutil.ignore_patterns(".git"))
    claude = sandbox / ".claude"
    claude.mkdir(exist_ok=True)
    if arm in D.ORGANISM_ON:
        exo = claude / "exocortex"
        exo.mkdir(parents=True, exist_ok=True)
        settings = _settings(exo / "audit.jsonl", exo, "observe")
        (sandbox / "exocortex_config.json").write_text(json.dumps(_genome(arm), indent=2), encoding="utf-8")
    else:
        settings = {"hooks": {}}
    (claude / "settings.json").write_text(json.dumps(settings, indent=2), encoding="utf-8")
    return sandbox


def arm_env(arm: str, base: dict | None = None) -> dict:
    env = dict(os.environ if base is None else base)
    for k in [k for k in env if k.startswith("EXOCORTEX_")]:
        env.pop(k)                                   # the sandbox's own config decides, never the caller's
    if arm in D.AUTO_MEMORY_ON:
        env.pop("CLAUDE_CODE_DISABLE_AUTO_MEMORY", None)
    else:
        env["CLAUDE_CODE_DISABLE_AUTO_MEMORY"] = "1"
    return env


def _read_audit(sandbox: Path) -> list[dict]:
    p = sandbox / ".claude" / "exocortex" / "audit.jsonl"
    if not p.is_file():
        return []
    rows = []
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
        try:
            rows.append(json.loads(line))
        except Exception:
            pass
    return rows


def _replace_tree(src: Path, dst: Path) -> None:
    if dst.exists():
        shutil.rmtree(dst)
    if src.exists():
        shutil.copytree(src, dst)


def run_trial(sandbox: Path, task: dict, *, arm: str, model: str, cli: list[str], turn_cap: int,
              timeout: int, home: Path | None, extra_args: list[str] | None = None,
              env_base: dict | None = None) -> dict:
    before = len(_read_audit(sandbox))
    mem_files_before = len(D.host_memory_files(sandbox, home))
    cmd = [*cli, "-p", task["prompt"], "--model", model, "--output-format", "stream-json", "--verbose",
           "--max-turns", str(turn_cap), "--strict-mcp-config", "--setting-sources", "project",
           "--dangerously-skip-permissions", *(extra_args or [])]
    t0 = time.time()
    try:
        p = subprocess.run(cmd, cwd=str(sandbox), env=arm_env(arm, env_base), capture_output=True,
                           text=True, encoding="utf-8", errors="replace", timeout=timeout)
        stdout, rc = p.stdout, p.returncode
    except subprocess.TimeoutExpired:
        stdout, rc = "", -1
    wall = round(time.time() - t0, 1)
    oracle = run_oracle(sandbox, task)
    uses = D.tool_uses(stdout)
    excl = D.contamination(arm, uses)
    audit = _read_audit(sandbox)[before:]
    delivered = (D.organism_delivered(audit) if arm in D.ORGANISM_ON else None)
    if arm in D.AUTO_MEMORY_ON:
        host_ok = mem_files_before > 0
        delivered = host_ok if delivered is None else (delivered and host_ok)
    return {"task": task["id"], "family": task["family"], "kind": task["kind"], "arm": arm, "model": model,
            "success": oracle["ok"], "oracle_rc": oracle["rc"], "cli_rc": rc, "timed_out": rc == -1,
            "wall_s": wall, "n_tool_uses": len(uses), "delivered": delivered,
            "host_memory_files_before": mem_files_before,
            "excluded": bool(excl), "excluded_reason": "; ".join(excl), "usage": _usage(stdout)}


def run_oracle(sandbox: Path, task: dict, timeout: int = 300) -> dict:
    """The hidden checker lives OUTSIDE the sandbox and is run against it; exit 0 = success."""
    try:
        p = subprocess.run([*task["oracle"]], cwd=str(sandbox), capture_output=True, text=True,
                           timeout=timeout)
        return {"ok": p.returncode == 0, "rc": p.returncode}
    except subprocess.TimeoutExpired:
        return {"ok": False, "rc": -1}


def _usage(stdout: str) -> dict:
    """Token usage and turn count from the final `result` event of the stream, when present."""
    for line in reversed((stdout or "").splitlines()):
        try:
            ev = json.loads(line)
        except Exception:
            continue
        if isinstance(ev, dict) and ev.get("type") == "result":
            u = ev.get("usage") or {}
            return {"input_tokens": u.get("input_tokens"), "output_tokens": u.get("output_tokens"),
                    "num_turns": ev.get("num_turns"), "cost_usd": ev.get("total_cost_usd")}
    return {}


def run_stream(family: dict, *, arm: str, model: str, replicate: int, out_dir: Path,
               cli: list[str] | None = None, turn_cap: int = 40, timeout: int = 1200,
               home: Path | None = None, sandbox_root: Path | None = None,
               extra_args: list[str] | None = None, env_base: dict | None = None,
               keep_sandbox: bool = False) -> list[dict]:
    """Accrual then test, for one replicate stream. Appends records to out_dir/trials.jsonl."""
    cli = cli or ["claude"]
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    sandbox = make_sandbox(Path(family["repo"]), arm, sandbox_root)
    mem = D.host_memory_dir(sandbox, home)
    snap = Path(tempfile.mkdtemp(prefix="a4snap_"))
    common: dict[str, Any] = dict(arm=arm, model=model, cli=cli, turn_cap=turn_cap, timeout=timeout, home=home,
                  extra_args=extra_args, env_base=env_base)
    records = []
    try:
        for task in family["accrual"]:
            records.append(run_trial(sandbox, {**task, "kind": "accrual", "family": family["name"]}, **common))
        _replace_tree(sandbox, snap / "sandbox")
        _replace_tree(mem, snap / "memory")
        for task in family["test"]:
            _replace_tree(snap / "sandbox", sandbox)
            _replace_tree(snap / "memory", mem)
            records.append(run_trial(sandbox, {**task, "kind": "test", "family": family["name"]}, **common))
    finally:
        stream_id = f"{family['name']}_{arm}_{model}_r{replicate}"
        _replace_tree(snap / "memory", out_dir / "host_memory" / stream_id)   # archived as evidence
        if mem.exists() and SANDBOX_PREFIX.replace("_", "-") in mem.parent.name:
            shutil.rmtree(mem.parent)                # only ever the project dir of OUR sandbox
        shutil.rmtree(snap, ignore_errors=True)
        if not keep_sandbox:
            shutil.rmtree(sandbox, ignore_errors=True)
    with open(out_dir / "trials.jsonl", "a", encoding="utf-8") as fh:
        for r in records:
            fh.write(json.dumps({**r, "replicate": replicate}) + "\n")
    return records
