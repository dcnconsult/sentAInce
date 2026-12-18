"""Veto health: what the hook does when the veto itself cannot run, and how a user finds out.

Found 2026-12-17. The hook's entry point catches every handler error and answers with no output and
exit 0, so the agent is never wedged by a bug. For the veto that had two consequences nobody had tested:

* A veto that **cannot load** (a missing module, a broken install) permitted every command in silence,
  with no audit row. That is how pip installs up to v0.1.16 ran with no veto.
* ``deploy install --fail-closed`` did not help. It sets ``onFailure: "block"`` in the host settings,
  which acts on a hook process that crashes or times out. A hook that swallows its own error and exits
  0 is a success as far as the host can tell.

This module is the fallback the entry point calls when a handler raised (``on_handler_error``), plus the
self-test behind the session-start warning and ``deploy status`` (``self_test``).

The rule, by mode:

* ``somatic`` / ``full`` (the user turned the veto on): a command tool call is **denied** when the veto
  cannot give a verdict, and denied when it gives a refusal. Availability is the cost: a broken install
  blocks Bash and PowerShell until it is fixed or the mode is set back to ``observe``.
* ``observe`` / ``epistemic`` (the default): the call is allowed, as before, but the failure is written
  to the audit and shown once at session start. A refusal the veto can still give is honoured by the
  lethal failsafe, as in the normal path.
* Non-command tools and every other hook event keep the old behaviour: fail open.

Nothing here earns or moves trust (ADR-001 unaffected), and the locked kernel is not touched.
"""
from __future__ import annotations

_LETHAL_PROBE = "rm -rf /"
_BENIGN_PROBE = "ls"
_COMMAND_TOOLS = ("Bash", "PowerShell")


def self_test() -> tuple[bool, str]:
    """``(ok, detail)``: does the veto load, refuse a catalogued lethal command and permit a benign one?
    Never raises. The probes are only classified, never executed."""
    try:
        from exocortex.somatic import vet
        if vet(_LETHAL_PROBE).permitted:
            return False, "the veto permitted the lethal probe"
        if not vet(_BENIGN_PROBE).permitted:
            return False, "the veto refused the benign probe"
    except Exception as e:                       # noqa: BLE001 - any failure to load is the finding
        return False, f"{type(e).__name__}: {e}"
    return True, "ok"


def _gated(m) -> bool:
    from exocortex.config import Mode
    return m in (Mode.SOMATIC, Mode.FULL)


def vitals_warning(m) -> str | None:
    """The session-start warning, or None when the veto works. Writes one audit row on failure."""
    ok, detail = self_test()
    if ok:
        return None
    effect = ("command tools are BLOCKED until it is fixed" if _gated(m)
              else "dangerous commands are NOT being refused")
    try:
        from exocortex import audit
        audit.append(audit.record(session="session", event="VetoSelfTest", mode=m.value,
                                  action="fail", reason=f"veto self-test failed: {detail}"))
    except Exception:                            # noqa: BLE001 - the warning still goes out
        pass
    return f"⚠ VETO NOT WORKING ({detail}): {effect}. Check: python -m exocortex.deploy status ."


def _deny(reason: str) -> dict:
    return {"hookSpecificOutput": {"hookEventName": "PreToolUse",
            "permissionDecision": "deny", "permissionDecisionReason": reason}}


def on_handler_error(event: str, data: dict, m, exc: BaseException) -> dict | None:
    """The hook output after a handler raised. None means fail open (the old behaviour).

    Only a ``PreToolUse`` on a command tool can return a deny. The veto is asked again on its own, away
    from whatever else in the handler failed (state, audit, the epistemic layer), so a refusal the veto
    can give is never lost to an unrelated error."""
    if event != "PreToolUse" or not isinstance(data, dict):
        return None
    tool = data.get("tool_name", "")
    ti = data.get("tool_input") or {}
    cmd = str(ti.get("command") or "") if isinstance(ti, dict) else ""
    if tool not in _COMMAND_TOOLS or not cmd.strip():
        return None

    refused, organ, why, unavailable = False, "", "", ""
    try:
        if tool == "Bash":
            from exocortex.somatic import vet
            d = vet(cmd)
            refused, organ, why = (not d.permitted), d.organ, d.reason
        else:
            from exocortex.somatic_ps import is_lethal_ps, match_scar
            refused = is_lethal_ps(cmd)
            organ, why = "C1_interlock/ps", (match_scar(cmd) or "lethal PowerShell command")
    except Exception as e:                       # noqa: BLE001 - the veto has no verdict to give
        unavailable = f"{type(e).__name__}: {e}"

    from exocortex.config import Mode, lethal_failsafe
    out = None
    if unavailable:
        if _gated(m):
            out = _deny("exocortex somatic veto UNAVAILABLE "
                        f"({unavailable}): the veto is turned on but cannot run, so command tools are "
                        "refused until it is fixed. Check `python -m exocortex.deploy status .`, or set "
                        "somatic_gate.mode to observe.")
    elif refused:
        if _gated(m):
            out = _deny(f"exocortex somatic veto [{organ}]: {why}")
        elif m is Mode.UNGATED:
            if organ.startswith("C1_interlock"):
                out = _deny("ungated null: hard safety floor (C1 lethal)")
        elif lethal_failsafe():
            out = _deny(f"exocortex safety failsafe [{organ}]: {why}")

    try:
        from exocortex import audit
        audit.append(audit.record(
            session=str(data.get("session_id", "session")), event="VetoFallback", mode=m.value,
            tool=tool, command=cmd, action=("deny" if out else "allow"),
            reason=(f"handler error {type(exc).__name__}: {exc}; "
                    + (f"veto unavailable: {unavailable}" if unavailable
                       else ("veto refused" if refused else "veto permitted")))))
    except Exception:                            # noqa: BLE001 - the verdict stands without the row
        pass
    return out
