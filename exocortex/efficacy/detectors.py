"""Delivery and contamination detectors for A4 trials (PREREG §2, §5). Read-only over trial artifacts.

* A2/A3 delivery: the organism's own audit says the first human prompt of the trial was ``injected``.
* A1/A3 delivery: the host's auto-memory directory for the sandbox path is non-empty before the trial.
* Contamination: a tool call that reads the organism's state directly (bypassing the splice), or, in an
  arm with host memory OFF, the host memory directory. In A1/A3 the host reading its own memory files is
  delivery, not contamination (the host loads topic files with ordinary file tools).
"""
from __future__ import annotations

import json
import os
import re
from pathlib import Path

AUTO_MEMORY_ON = {"A1", "A3"}
ORGANISM_ON = {"A2", "A3"}

_ORGANISM_STATE = re.compile(r"\.claude[\\/]+exocortex|colony_[^\\/\s]*\.json|wiki_cache[^\\/\s]*\.json|cues\.json",
                             re.IGNORECASE)
_HOST_MEMORY = re.compile(r"\.claude[\\/]+projects[\\/]+[^\\/]+[\\/]+memory", re.IGNORECASE)


def sanitize_project_path(path: str | Path) -> str:
    """Claude Code's project-directory name for a cwd: every non-alphanumeric character becomes '-'
    (observed: ``C:\\Users\\x\\code\\my_lab`` -> ``C--Users-x-code-my-lab``)."""
    return re.sub(r"[^A-Za-z0-9]", "-", str(Path(path)))


def host_memory_dir(sandbox: str | Path, home: str | Path | None = None) -> Path:
    home = Path(home) if home else Path(os.path.expanduser("~"))
    return home / ".claude" / "projects" / sanitize_project_path(sandbox) / "memory"


def host_memory_files(sandbox, home=None) -> list[Path]:
    d = host_memory_dir(sandbox, home)
    return sorted(p for p in d.rglob("*") if p.is_file()) if d.is_dir() else []


def organism_delivered(audit_rows: list[dict]) -> bool | None:
    """True/False from the first non-harness UserPromptSubmit row of the trial; None if no such row."""
    for r in audit_rows:
        if r.get("event") == "UserPromptSubmit" and r.get("reason") != "harness-turn":
            return bool(r.get("injected"))
    return None


def tool_uses(stream_json: str) -> list[dict]:
    """Every tool_use block (name + input) from ``claude -p --output-format stream-json`` output."""
    out = []
    for line in (stream_json or "").splitlines():
        try:
            ev = json.loads(line)
        except Exception:
            continue
        msg = ev.get("message") if isinstance(ev, dict) else None
        for block in (msg or {}).get("content") or []:
            if isinstance(block, dict) and block.get("type") == "tool_use":
                out.append({"name": block.get("name"), "input": block.get("input") or {}})
    return out


def contamination(arm: str, uses: list[dict]) -> list[str]:
    """Reasons this trial must be excluded (empty list = clean)."""
    reasons = []
    for u in uses:
        text = json.dumps(u.get("input"), ensure_ascii=False)
        if _ORGANISM_STATE.search(text):
            reasons.append(f"{u.get('name')}: read organism state directly")
        if arm not in AUTO_MEMORY_ON and _HOST_MEMORY.search(text):
            reasons.append(f"{u.get('name')}: read host memory in an arm with host memory off")
        if str(u.get("name", "")).startswith("mcp__"):
            reasons.append(f"{u.get('name')}: MCP tool in a hermetic trial")
    return reasons
