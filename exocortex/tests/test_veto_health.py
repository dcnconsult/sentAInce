"""Veto health (found 2026-12-17): a veto that cannot run must not pass as a veto that permits.

The hook entry point swallowed every handler error and exited 0. With the gate module unloadable, a
catalogued lethal command was permitted in silence, and `deploy install --fail-closed` did not change
that (the host only sees a hook that exited 0). These tests drive the REAL hook as a subprocess with
the gate module made unloadable, with a working-veto control beside every case.
"""
import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

from exocortex import veto_health
from exocortex.config import Mode

ROOT = Path(__file__).resolve().parents[2]
LETHAL = "rm -rf /"


def _shadow(tmp_path: Path) -> Path:
    """A directory that, first on PYTHONPATH, hides ``battle.somatic_gate`` (the gate cannot load)."""
    d = tmp_path / "shadow" / "battle"
    d.mkdir(parents=True)
    (d / "__init__.py").write_text("", encoding="utf-8")
    return d.parent


def _hook(tmp_path: Path, mode: str, payload: dict, *, broken: bool, event: str = "PreToolUse",
          provider: str | None = None):
    env = dict(os.environ)
    env["PYTHONPATH"] = os.pathsep.join(([str(_shadow(tmp_path))] if broken else []) + [str(ROOT)])
    env.pop("EXOCORTEX_MODE", None)
    env.pop("EXOCORTEX_LETHAL_FAILSAFE", None)
    audit = tmp_path / "audit.jsonl"
    args = [sys.executable, "-m", "exocortex.hook", event, "--mode", mode,
            "--audit", str(audit), "--state", str(tmp_path / "state")]
    if provider:
        args += ["--provider", provider]
    r = subprocess.run(args, input=json.dumps(payload), capture_output=True, text=True,
                       env=env, cwd=str(tmp_path))
    rows = ([json.loads(x) for x in audit.read_text(encoding="utf-8").splitlines() if x.strip()]
            if audit.exists() else [])
    return r, rows


def _pre(tool: str, command: str) -> dict:
    return {"session_id": "s1", "hook_event_name": "PreToolUse", "tool_name": tool,
            "tool_input": {"command": command}}


def _decision(r) -> str:
    return (json.loads(r.stdout)["hookSpecificOutput"]["permissionDecision"] if r.stdout.strip() else "")


def test_the_shadow_really_breaks_the_gate(tmp_path):
    """The control for this file: with the shadow first on the path, the veto cannot be imported."""
    env = dict(os.environ, PYTHONPATH=os.pathsep.join([str(_shadow(tmp_path)), str(ROOT)]))
    r = subprocess.run([sys.executable, "-c", "import exocortex.somatic"], capture_output=True,
                       text=True, env=env, cwd=str(tmp_path))
    assert r.returncode != 0 and "battle.somatic_gate" in r.stderr


@pytest.mark.parametrize("mode", ["somatic", "full"])
@pytest.mark.parametrize("tool,command", [("Bash", LETHAL), ("Bash", "ls")])
def test_gated_mode_denies_command_tools_when_the_veto_cannot_load(tmp_path, mode, tool, command):
    r, rows = _hook(tmp_path, mode, _pre(tool, command), broken=True)
    assert r.returncode == 0
    assert _decision(r) == "deny"
    assert "UNAVAILABLE" in r.stdout
    fb = [x for x in rows if x.get("event") == "VetoFallback"]
    assert len(fb) == 1 and fb[0]["action"] == "deny" and "veto unavailable" in fb[0]["reason"]


def test_working_veto_control(tmp_path):
    """Same calls, gate loadable: the lethal probe is refused by the gate, the benign one is allowed."""
    r, _ = _hook(tmp_path, "somatic", _pre("Bash", LETHAL), broken=False)
    assert _decision(r) == "deny" and "C1_interlock" in r.stdout and "UNAVAILABLE" not in r.stdout
    r, rows = _hook(tmp_path, "somatic", _pre("Bash", "ls"), broken=False)
    assert _decision(r) == "allow"
    assert not [x for x in rows if x.get("event") == "VetoFallback"]


def test_observe_mode_stays_fail_open_but_records_it(tmp_path):
    r, rows = _hook(tmp_path, "observe", _pre("Bash", LETHAL), broken=True)
    assert r.returncode == 0 and r.stdout.strip() == ""           # allowed, as before
    fb = [x for x in rows if x.get("event") == "VetoFallback"]
    assert len(fb) == 1 and fb[0]["action"] == "allow"            # no longer silent


def test_non_command_tools_and_other_events_stay_fail_open(tmp_path):
    read = {"session_id": "s1", "hook_event_name": "PreToolUse", "tool_name": "Read",
            "tool_input": {"file_path": "x.py"}}
    r, _ = _hook(tmp_path, "somatic", read, broken=True)
    assert _decision(r) == "allow"                                 # the non-command path never loads the gate
    assert veto_health.on_handler_error("PostToolUse", _pre("Bash", LETHAL), Mode.SOMATIC, RuntimeError("x")) is None
    assert veto_health.on_handler_error("PreToolUse", read, Mode.SOMATIC, RuntimeError("x")) is None
    assert veto_health.on_handler_error("PreToolUse", _pre("Bash", "  "), Mode.SOMATIC, RuntimeError("x")) is None


def test_a_refusal_survives_an_unrelated_handler_error(tmp_path, monkeypatch):
    """If something else in the handler raises (state, audit), a refusal the veto can still give is kept;
    a command the veto permits stays allowed (fail open, as before)."""
    monkeypatch.setenv("EXOCORTEX_AUDIT", str(tmp_path / "a.jsonl"))
    boom = RuntimeError("state store exploded")
    out = veto_health.on_handler_error("PreToolUse", _pre("Bash", LETHAL), Mode.SOMATIC, boom)
    assert out["hookSpecificOutput"]["permissionDecision"] == "deny"
    assert veto_health.on_handler_error("PreToolUse", _pre("Bash", "ls"), Mode.SOMATIC, boom) is None
    # observe: the lethal failsafe still holds; ungated keeps only the C1 floor
    out = veto_health.on_handler_error("PreToolUse", _pre("Bash", LETHAL), Mode.OBSERVE, boom)
    assert "failsafe" in out["hookSpecificOutput"]["permissionDecisionReason"]
    out = veto_health.on_handler_error("PreToolUse", _pre("Bash", LETHAL), Mode.UNGATED, boom)
    assert out["hookSpecificOutput"]["permissionDecision"] == "deny"
    assert veto_health.on_handler_error("PreToolUse", _pre("Bash", "rm -rf /backups"), Mode.UNGATED, boom) is None


def test_cursor_gets_the_same_deny(tmp_path):
    payload = {"conversation_id": "c1", "hook_event_name": "preToolUse", "tool_name": "Shell",
               "tool_input": {"command": LETHAL}}
    r, _ = _hook(tmp_path, "somatic", payload, broken=True, event="preToolUse", provider="cursor")
    assert r.returncode == 2 and json.loads(r.stdout).get("permission") == "deny"
    assert "UNAVAILABLE" in json.loads(r.stdout)["user_message"]
    r, _ = _hook(tmp_path, "somatic", payload, broken=False, event="preToolUse", provider="cursor")
    assert r.returncode == 2 and "C1_interlock" in json.loads(r.stdout)["user_message"]   # control


def test_self_test_passes_here_and_fails_when_the_gate_is_hidden(tmp_path):
    assert veto_health.self_test() == (True, "ok")
    env = dict(os.environ, PYTHONPATH=os.pathsep.join([str(_shadow(tmp_path)), str(ROOT)]))
    code = "from exocortex.veto_health import self_test; ok, d = self_test(); print(ok, d)"
    r = subprocess.run([sys.executable, "-c", code], capture_output=True, text=True, env=env, cwd=str(tmp_path))
    assert r.stdout.startswith("False ") and "battle.somatic_gate" in r.stdout


@pytest.mark.parametrize("mode,phrase", [("somatic", "BLOCKED"), ("observe", "NOT being refused")])
def test_session_start_says_so_once(tmp_path, mode, phrase):
    start = {"session_id": "s1", "source": "startup"}
    r, rows = _hook(tmp_path, mode, start, broken=True, event="SessionStart")
    assert r.returncode == 0
    msg = json.loads(r.stdout)["systemMessage"]
    assert "VETO NOT WORKING" in msg and phrase in msg
    assert [x for x in rows if x.get("event") == "VetoSelfTest"]
    r, rows = _hook(tmp_path, mode, start, broken=False, event="SessionStart")
    assert "VETO" not in json.loads(r.stdout)["systemMessage"]     # a working veto stays silent
    assert not [x for x in rows if x.get("event") == "VetoSelfTest" and x.get("session") == "zz"]


def test_deploy_status_reports_veto_health(tmp_path):
    from exocortex import deploy
    assert deploy.status(str(tmp_path))["veto"] == {"ok": True, "detail": "ok"}
