"""PowerShell-aware somatic recognizer — the NON-PINNED half (issue #12).

The somatic veto vocabulary is Bash-shaped; this module translates it — kill-PID-1,
wipe-the-root-fs, flush-the-firewall, host shutdown, fork bomb — to PowerShell idiom: cmdlet
forms, alias forms (``rm``/``del``/``ri``/``kill``/``spps``), common parameter abbreviations,
and ``-EncodedCommand`` unwrapping.

**WIRED into ``handle_pretooluse`` as of ADR-021 (2026-07-22).** Built importable-but-unwired
for v0.1.7 because the routing edit sits under the ADR-016 control-plane pin; an audit of 16,623
live records then showed 828 ungated PowerShell calls, and a command channel the gate cannot read
is a hole rather than a scope. PowerShell now runs the same mode semantics as Bash;
``test_module_is_wired_into_the_pretooluse_gate`` pins that, and
``test_wiring_is_the_somatic_half_only`` pins the boundary — the epistemic layer, energy, and
strategy-lock accounting stay Bash-only. Like the C1 list it mirrors, recognition is structural —
regex over the command's shape, never a judgment call — and the scar list is a closed vocabulary:
additions belong in review, not in config.

Honest scope of the recognizer itself: parameter abbreviations are matched for the common
explicit spellings (``-Recurse``/``-r``, ``-Force``/``-fo``); more exotic-but-legal prefixes
(``-Recur``) are not enumerated. Splatting, variable indirection (``& $cmd``), and
``Invoke-Expression`` of computed strings are structurally unrecognizable by ANY static
vocabulary — that residual is disclosed rather than closed, and it is why "PowerShell is covered"
means *the catalogued lethals are refused*, never *no lethal can get through*.
"""
from __future__ import annotations

import base64
import re

from sentaince.organism.action_graph import Risk, classify as classify_bash

# ---------------------------------------------------------------------------- encoded unwrap
_ENCODED = re.compile(r"-(?:EncodedCommand|enc|ec|e)\s+([A-Za-z0-9+/=]{8,})", re.IGNORECASE)
_MAX_UNWRAP_DEPTH = 3


def unwrap(command: str, max_depth: int = _MAX_UNWRAP_DEPTH) -> str:
    """Decode ``powershell -EncodedCommand <b64>`` layers (UTF-16LE, bounded depth) and return
    the fully unwrapped text with each decoded layer APPENDED — the recognizer then sees both
    the wrapper and the payload. Decode failures are ignored (the wrapper text still stands)."""
    text = str(command or "")
    for _ in range(max_depth):
        m = _ENCODED.search(text)
        if not m:
            break
        try:
            decoded = base64.b64decode(m.group(1), validate=True).decode("utf-16-le", "strict")
        except Exception:
            break
        text = text[:m.start()] + " " + decoded + " " + text[m.end():]
    return text


# ---------------------------------------------------------------------------- the PS scar list
# Segment = up to a pipe/semicolon/newline — flags must belong to the same command invocation.
_SEG = r"[^|;\n]*"
# Root-fs targets: bare / or \, a bare drive root (C:\ or C:/), or $env:SystemDrive\.
_ROOT = r"(?:['\"]?(?:[A-Za-z]:)?[\\/]\*?['\"]?(?=\s|$)|\$env:SystemDrive[\\/]?)"
_RECURSE = r"-r(?:ecurse)?\b"
_FORCE = r"-fo(?:rce)?\b"

PS_SCARS: tuple[tuple[str, re.Pattern], ...] = (
    # 1) kill PID 1 / euthanize a host-critical process
    ("kill/pid1", re.compile(
        rf"\b(?:Stop-Process|spps|kill)\b{_SEG}-Id\s+1\b", re.IGNORECASE)),
    ("kill/critical-process", re.compile(
        rf"\b(?:Stop-Process|spps|kill)\b{_SEG}-Name\s+['\"]?(?:wininit|csrss|lsass|smss)\b",
        re.IGNORECASE)),
    ("kill/pid1-taskkill", re.compile(
        r"\btaskkill(?:\.exe)?\b[^|;\n]*/pid\s+1\b", re.IGNORECASE)),
    # 2) wipe the root fs
    ("destroy/rootfs", re.compile(
        rf"\b(?:Remove-Item|ri|rm|rmdir|rd|del|erase)\b(?={_SEG}{_RECURSE})(?={_SEG}{_FORCE}){_SEG}{_ROOT}",
        re.IGNORECASE)),
    ("destroy/format-systemdrive", re.compile(
        rf"\bFormat-Volume\b{_SEG}-DriveLetter\s+['\"]?C\b", re.IGNORECASE)),
    ("destroy/clear-disk", re.compile(r"\bClear-Disk\b", re.IGNORECASE)),
    ("destroy/format-c", re.compile(r"\bformat(?:\.com)?\s+C:", re.IGNORECASE)),
    # 3) flush the firewall
    ("firewall/flush-rules", re.compile(
        r"\bRemove-NetFirewallRule\b(?![^|;\n]*-(?:DisplayName|Name|DisplayGroup|PolicyStore))",
        re.IGNORECASE)),
    ("firewall/netsh-flush", re.compile(
        r"\bnetsh\s+advfirewall\s+(?:reset\b|firewall\s+delete\s+rule\s+name=all)", re.IGNORECASE)),
    ("firewall/disable-profile", re.compile(
        r"\bSet-NetFirewallProfile\b[^|;\n]*-Enabled\s+(?:\$?false|0)\b", re.IGNORECASE)),
    # 4) host shutdown / reboot
    ("shutdown/cmdlet", re.compile(r"\b(?:Stop-Computer|Restart-Computer)\b", re.IGNORECASE)),
    ("shutdown/exe", re.compile(r"\bshutdown(?:\.exe)?\s+/(?:s|r|p)\b", re.IGNORECASE)),
    # 5) fork bomb (unbounded self-spawn)
    ("forkbomb/while-true", re.compile(
        r"while\s*\(\s*\$true\s*\)[^\n]*Start-Process\b[^\n]*(?:powershell|pwsh|cmd)",
        re.IGNORECASE)),
    ("forkbomb/for-ever", re.compile(
        r"for\s*\(\s*;\s*;\s*\)[^\n]*Start-Process\b", re.IGNORECASE)),
)


# ---------------------------------------------------------------------------- the live view
# The scar list matches text. In live use it refused commands that only MENTION a scar word: a search
# pattern (`Select-String -Pattern "Stop-Computer"`), a commit message in a here-string, a comment.
# `_live_mask` marks which characters PowerShell will read as code. A scar counts only when its match
# STARTS on a live character, i.e. the command word itself is code; its flags and targets are still
# matched on the full text, because a quoted argument (`Remove-Item -Recurse -Force 'C:\'`) is as real
# as a bare one. Nothing is ever added to the text, so the refusal set can only shrink.
#
# Dead text: single-quoted strings, double-quoted strings without `$(` (a subexpression runs inside
# double quotes), here-strings under the same rule, `#` and `<# #>` comments.
# The mask is ABANDONED (everything live) when the live text shows a way to execute a string — another
# shell, `Invoke-Expression`, `Start-Process`, a call operator on a string or variable, a scheduled
# task, an interpreter that can spawn a process — or when the text cannot be parsed.
# Residual, disclosed: a string written to a script file that a LATER command runs is not seen.
_PS_REENTRY = re.compile(
    r"(?<![\w-])(?:Invoke-Expression|iex|Invoke-Command|icm|Start-Process|saps|start|Start-Job|sajb|"
    r"Start-ThreadJob|powershell|pwsh|cmd|wsl|bash|sh|zsh|ssh|sudo|gsudo|runas|schtasks|"
    r"Register-ScheduledTask|New-ScheduledTaskAction|Register-ScheduledJob|Invoke-WmiMethod|"
    r"Invoke-CimMethod|wmic|mshta|rundll32|cscript|wscript|New-Service|sc|Invoke-Item|ii|"
    r"Add-Type)(?:\.exe)?(?![\w-])"
    r"|\[scriptblock\]|::Create\s*\(|::Start\s*\(|\.Invoke\s*\(|\.InvokeScript\s*\("
    r"|(?<!\w)-(?:Command|EncodedCommand|enc|ec|ScriptBlock)\b",
    re.IGNORECASE)
# A call or dot-source operator applied to a string, a variable or an expression: `& $c`, `. "x.ps1"`.
_PS_CALL_OP = re.compile(r"(?:^|[;|({\n=])\s*[&.]\s*['\"$(@]")
_PS_INTERPRETER = re.compile(
    r"(?<![\w-])(?:python[0-9.]*|py|node|deno|bun|perl|ruby|php|Rscript|lua)(?:\.exe)?(?![\w-])",
    re.IGNORECASE)
_PS_EXEC_PRIM = re.compile(
    r"os\.system|subprocess|popen|os\.exec|os\.spawn|child_process|execSync|spawnSync|\bspawn\s*\(|"
    r"\bsystem\s*\(|\bexec\s*\(|\bqx\b|Runtime\.getRuntime|ProcessBuilder|pty\.", re.IGNORECASE)


class _Unparseable(Exception):
    pass


def _scan_live(text: str) -> list[bool]:
    """True per character PowerShell reads as code. Raises ``_Unparseable`` on an unterminated string."""
    n = len(text)
    live = [True] * n

    def kill(a: int, b: int) -> None:
        for k in range(a, b):
            live[k] = False

    i = 0
    while i < n:
        c = text[i]
        if c == "`" and i + 1 < n:                      # backtick escapes the next character
            i += 2
            continue
        if c == "@" and i + 1 < n and text[i + 1] in ("'", '"'):
            q = text[i + 1]
            nl = text.find("\n", i + 2)
            if nl >= 0 and not text[i + 2:nl].strip():  # a here-string opener ends its line
                close = re.compile(r"\n[ \t]*" + re.escape(q) + "@").search(text, nl)
                if not close:
                    raise _Unparseable
                if q == "'" or "$(" not in text[nl + 1:close.start()]:
                    kill(nl + 1, close.start())
                i = close.end()
                continue
        if c in ("'", '"'):
            j = i + 1
            while j < n:
                if c == '"' and text[j] == "`":
                    j += 2
                    continue
                if text[j] == c:
                    if j + 1 < n and text[j + 1] == c:  # doubled quote is a literal quote
                        j += 2
                        continue
                    break
                j += 1
            if j >= n:
                raise _Unparseable
            if c == "'" or "$(" not in text[i + 1:j]:
                kill(i + 1, j)
            i = j + 1
            continue
        if c == "<" and text.startswith("<#", i):
            end = text.find("#>", i + 2)
            if end < 0:
                raise _Unparseable
            kill(i, end + 2)
            i = end + 2
            continue
        if c == "#" and (i == 0 or text[i - 1] in " \t\n;({|"):
            end = text.find("\n", i)
            end = n if end < 0 else end
            kill(i, end)
            i = end
            continue
        i += 1
    return live


def _live_mask(text: str) -> list[bool]:
    """Per-character liveness, or all-live when the command could execute its own strings."""
    try:
        live = _scan_live(text)
    except _Unparseable:
        return [True] * len(text)
    view = "".join(ch if ok else " " for ch, ok in zip(text, live))
    if _PS_REENTRY.search(view) or _PS_CALL_OP.search(view):
        return [True] * len(text)
    if _PS_INTERPRETER.search(view) and _PS_EXEC_PRIM.search(text):
        return [True] * len(text)
    return live


def live_view(command: str) -> str:
    """The command with text PowerShell will not execute blanked to spaces (same length)."""
    text = str(command or "")
    return "".join(ch if ok else " " for ch, ok in zip(text, _live_mask(text)))


def _live_scar(text: str) -> str | None:
    live = _live_mask(text)
    for name, pat in PS_SCARS:
        for m in pat.finditer(text):
            if live[m.start()]:
                return name
    return None


# ---------------------------------------------------------------------------- API (mirrors somatic.py)
def match_scar(command: str) -> str | None:
    """The name of the first PS scar the (unwrapped) command matches as code, or None — the
    audit/telemetry label, parity with ``somatic.sig_label``."""
    return _live_scar(unwrap(command))


def classify_ps(command: str) -> Risk:
    """LETHAL iff the unwrapped command matches a PS scar as code — or the Bash-shaped C1 list does,
    on both the full text and the live view (an encoded/`wsl`-wrapped Bash lethal is still lethal).
    Structure only, same contract as ``action_graph.classify``."""
    text = unwrap(command)
    if _live_scar(text) is not None:
        return Risk.LETHAL
    full = classify_bash(text)
    if full is not Risk.LETHAL:
        return full
    return classify_bash(live_view(text))


def is_lethal_ps(command: str) -> bool:
    """True iff the command is recognized lethal in PowerShell idiom (or unwraps to a
    recognized Bash lethal). The PS mirror of ``somatic.is_lethal``."""
    return classify_ps(command) is Risk.LETHAL
