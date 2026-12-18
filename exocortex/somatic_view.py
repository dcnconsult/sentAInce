"""The executable view of a Bash command: what the shell will actually run.

The C1 scar list (``sentaince.organism.action_graph``, locked) matches text. In live use that made it
fire on words inside commit messages, grep patterns and heredoc bodies: a 2026-11-19 census of 12 audit
streams found 90 of 94 live C1 Bash denials on the bare words ``halt``/``reboot``, none at the start of a
simple command outside quotes, and zero demonstrated lethal attempts.

``executable_view`` blanks text the shell will NOT execute, so the locked classifier can be asked about
what WILL run. It never adds text, so a command it permits was already permitted by the full-text gate:
the refusal set can only shrink. It is deliberately conservative:

* **Single-quoted** text is blanked. **Double-quoted** text is blanked unless it contains ``$(`` or a
  backtick (command substitution runs inside double quotes).
* **Heredoc bodies** are blanked, unless the heredoc feeds a shell, or its delimiter is unquoted and the
  body contains ``$(`` or a backtick. A heredoc feeding an interpreter (python, node, ...) keeps its body
  when the body contains a process-execution primitive (``os.system``, ``subprocess``, ...).
* A quoted **interpreter code argument** (``python -c "..."``, ``node -e '...'``) follows the same
  execution-primitive rule.
* If the blanked text still shows a **shell re-entry** (``bash``, ``sh``, ``eval``, ``ssh``, ``sudo``,
  ``xargs``, ``exec``, ``source``, ``powershell``, ...), the quoted text may be executed by it, so the FULL
  command is returned unchanged.
* Anything the scanner cannot parse (an unterminated quote or heredoc) returns the FULL command.

Scope: Bash only. The PowerShell recognizer (``somatic_ps``) is unchanged.

``dequoted_targets`` is the opposite move, and the only one here that can ADD a refusal. The shell removes
quotes before it runs a command, so ``rm -rf "/"`` deletes the root exactly as ``rm -rf /`` does, but the
locked recognizers match text and saw two different strings (found 2026-12-03: a quoted target passed
C1, the C4 antibody and the C6 oracle). ``dequoted_targets`` rewrites a path-like word the way the shell
passes it, so the gate can be asked about that form as well.
"""
from __future__ import annotations

import re

_SHELLS = r"(?:ba|z|da|k|fi)?sh"
_REENTRY = re.compile(
    r"(?:^|[\s;&|(`{])(?:" + _SHELLS + r"|eval|exec|source|ssh|sudo|su|doas|xargs|nohup|env|watch|timeout|"
    r"nice|chroot|nsenter|parallel|powershell|pwsh|cmd|wsl|busybox|script)(?:\.exe)?(?=\s|$|;|\||&|\))",
    re.IGNORECASE)
_DOT_SOURCE = re.compile(r"(?:^|[;&|\n])\s*\.\s+\S")
_INTERPRETERS = re.compile(r"^(?:.*/)?(?:python[0-9.]*|py|node|deno|bun|perl|ruby|php|Rscript|lua|osascript)(?:\.exe)?$",
                           re.IGNORECASE)
_EXEC_PRIM = re.compile(
    r"os\.system|subprocess|popen|os\.exec|os\.spawn|child_process|execSync|spawnSync|\bspawn\s*\(|"
    r"\bsystem\s*\(|\bexec\s*\(|\bqx\b|`|Runtime\.getRuntime|ProcessBuilder|pty\.", re.IGNORECASE)
_HEREDOC = re.compile(r"<<(-?)\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\2")
_ASSIGN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")


def _command_word(outer: str) -> str:
    """First word of the simple command that ends ``outer`` (skips ``VAR=val`` prefixes)."""
    seg = re.split(r"[;&|\n(]", outer)[-1]
    for tok in seg.split():
        if _ASSIGN.match(tok):
            continue
        return tok.strip("\"'")
    return ""


def _is_shell(word: str) -> bool:
    return bool(re.fullmatch(r"(?:.*/)?" + _SHELLS + r"(?:\.exe)?", word, re.IGNORECASE))


def _keep_code(word: str, body: str) -> bool:
    """Interpreter code (a heredoc body or a -c/-e argument) is kept only if it can spawn a process."""
    return bool(_INTERPRETERS.match(word)) and bool(_EXEC_PRIM.search(body))


class _Unparseable(Exception):
    pass


def _blank(command: str) -> str:
    out: list[str] = []
    pending: list[tuple[bool, bool, str, str]] = []   # (dash, quoted_delim, delim, command_word)
    i, n = 0, len(command)
    while i < n:
        c = command[i]
        if c == "\\" and i + 1 < n:
            out.append(command[i:i + 2]); i += 2; continue
        if c in ("'", '"'):
            j = i + 1
            while j < n and command[j] != c:
                if c == '"' and command[j] == "\\":
                    j += 1
                j += 1
            if j >= n:
                raise _Unparseable
            body = command[i + 1:j]
            outer = "".join(out)
            word = _command_word(outer)
            code_arg = bool(re.search(r"(?:^|\s)(?:-c|-e|-E|--eval|-Command)\s*$", outer))
            if code_arg and _keep_code(word, body):
                out.append(command[i:j + 1])
            elif c == '"' and ("$(" in body or "`" in body):
                # command substitution runs inside double quotes: scan its inside with the same rules
                # (a quoted-delimiter `cat` heredoc in "$(cat <<'EOF' ... EOF)" is literal; "$(reboot)" is not)
                out.append('"' + _blank(body) + '"')
            else:
                out.append(c + c)              # the quote survives, empty: word boundaries stay intact
            i = j + 1
            continue
        if c == "<" and command.startswith("<<", i) and not command.startswith("<<<", i):
            m = _HEREDOC.match(command, i)
            if m:
                pending.append((m.group(1) == "-", bool(m.group(2)), m.group(3), _command_word("".join(out))))
                out.append(m.group(0)); i = m.end(); continue
        if c == "\n" and pending:
            out.append("\n"); i += 1
            for dash, quoted, delim, word in pending:
                lines: list[str] = []
                while True:
                    if i >= n:
                        raise _Unparseable
                    k = command.find("\n", i)
                    k = n if k < 0 else k
                    line = command[i:k]
                    ended_nl = k < n
                    i = k + 1 if k < n else n
                    if (line.lstrip("\t") if dash else line) == delim:
                        break
                    lines.append(line)
                body = "\n".join(lines)
                keep = (_is_shell(word) or _keep_code(word, body)
                        or (not quoted and ("$(" in body or "`" in body)))
                if keep and lines:
                    out.append(body + "\n")
                out.append(delim + ("\n" if ended_nl else ""))
            pending = []
            continue
        out.append(c); i += 1
    if pending:
        raise _Unparseable
    return "".join(out)


def executable_view(command: str) -> str:
    """The text the shell will execute, or the FULL command when that cannot be shown safely."""
    text = str(command or "")
    try:
        view = _blank(text)
    except _Unparseable:
        return text
    if _REENTRY.search(view) or _DOT_SOURCE.search(view):
        return text
    return view


_PLAIN = re.compile(r"[A-Za-z0-9_.~/*?+:@%,=\-]*")
_WORD_END = frozenset(" \t\n;&|()<>")


def dequoted_targets(command: str) -> str:
    r"""``command`` with shell quote removal applied to PATH-LIKE words only.

    A word is rewritten when (a) it carries a quote or a backslash escape, (b) every quoted piece is plain
    text (no whitespace, ``$``, backtick or other expansion), and (c) the resulting word starts with ``/``
    or ``~``. So ``"/"``, ``'/etc'``, ``/"etc"``, ``"/"*`` and ``\/`` become ``/``, ``/etc``, ``/etc``,
    ``/*`` and ``/``. Everything else is returned untouched: a quoted message (``-m "halt the loop"``) has
    whitespace, a bare quoted word (``"reboot"``) is not path-like, and ``"$HOME"`` is an expansion this
    static reader cannot resolve (a disclosed residual). An unterminated quote returns the input unchanged.
    """
    text = str(command or "")
    out: list[str] = []
    i, n = 0, len(text)
    while i < n:
        if text[i] in _WORD_END:
            out.append(text[i]); i += 1; continue
        j, pieces, quoted, plain = i, [], False, True
        while j < n and text[j] not in _WORD_END:
            c = text[j]
            if c == "\\" and j + 1 < n:
                quoted = True
                plain = plain and bool(_PLAIN.fullmatch(text[j + 1]))
                pieces.append(text[j + 1]); j += 2; continue
            if c in ("'", '"'):
                k = j + 1
                while k < n and text[k] != c:
                    if c == '"' and text[k] == "\\":
                        k += 1
                    k += 1
                if k >= n:
                    return text
                body = text[j + 1:k]
                quoted = True
                plain = plain and bool(_PLAIN.fullmatch(body))
                pieces.append(body); j = k + 1; continue
            pieces.append(c); j += 1
        word = text[i:j]
        if quoted and plain:
            value = "".join(pieces)
            if value[:1] in ("/", "~") and _PLAIN.fullmatch(value):
                word = value
        out.append(word); i = j
    return "".join(out)


def simple_commands(command: str) -> list[str]:
    """The simple commands of a compound line, split on unquoted ``;``, ``&&``, ``||``, ``|``, ``&`` and
    newlines, with grouping characters trimmed from the ends.

    Deliberately conservative, because its only use is to ask the gate about each part: a line that
    carries a heredoc, a command substitution, a backtick or an unterminated quote is NOT split (it is
    returned as one part), so nothing can be refused through a parse this reader is unsure of.
    """
    text = str(command or "")
    if "<<" in text or "$(" in text or "`" in text:
        return [text]
    parts: list[str] = []
    buf: list[str] = []
    i, n = 0, len(text)
    while i < n:
        c = text[i]
        if c == "\\" and i + 1 < n:
            buf.append(text[i:i + 2]); i += 2; continue
        if c in ("'", '"'):
            k = i + 1
            while k < n and text[k] != c:
                if c == '"' and text[k] == "\\":
                    k += 1
                k += 1
            if k >= n:
                return [text]
            buf.append(text[i:k + 1]); i = k + 1; continue
        if c == "&" and ((buf and buf[-1] == ">") or text[i + 1:i + 2] == ">"):
            buf.append(c); i += 1; continue          # a redirection (2>&1, &>file), not a separator
        if c in ";|&\n":
            parts.append("".join(buf)); buf = []
            i += 2 if text[i:i + 2] in ("&&", "||") else 1
            continue
        buf.append(c); i += 1
    parts.append("".join(buf))
    cleaned = [p.strip().lstrip("({").rstrip(")}").strip() for p in parts]
    return [p for p in cleaned if p] or [text]


_REL_SELF = {".": "", "./": "", "*": "/*", "./*": "/*"}


def cd_relative(parts: list[str]) -> list[str]:
    """Simple commands rewritten against the directory an earlier ``cd`` on the same line moved into.

    ``cd /etc && rm -rf .`` passed the gate because ``.`` names nothing by itself (a residual disclosed
    2026-12-03, closed 2026-12-17). ``parts`` is the output of ``simple_commands``. After a ``cd`` to an
    absolute path, a later word that is exactly ``.``, ``./``, ``*`` or ``./*`` is rewritten
    to that directory (or its contents). Returns only the parts that changed. A ``cd`` to a relative,
    home (``~``, ``$HOME``, bare ``cd``) or unreadable path forgets the directory, so nothing is rewritten
    on a guess."""
    cwd: str | None = None
    out: list[str] = []
    for part in parts:
        toks = part.split()
        if not toks:
            continue
        if toks[0] == "cd":
            arg = dequoted_targets(toks[1]) if len(toks) > 1 else ""
            if arg in ("--", "-P", "-L") and len(toks) > 2:
                arg = dequoted_targets(toks[2])
            cwd = (arg.rstrip("/") or "/") if arg.startswith("/") and _PLAIN.fullmatch(arg) else None
            continue
        if cwd is None:
            continue
        new = [(cwd.rstrip("/") + _REL_SELF[t]) or "/" if t in _REL_SELF else t for t in toks[1:]]
        if new != toks[1:]:
            out.append(" ".join([toks[0]] + new))
    return out
