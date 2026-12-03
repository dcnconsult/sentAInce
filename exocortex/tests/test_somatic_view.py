"""The executable view (exocortex/somatic_view.py): C1 is asked about what the shell will RUN.

Motivation (2026-11-19 estate census): 90 of 94 live C1 Bash denials matched only the bare words
halt/reboot inside commit messages, grep patterns and heredoc bodies; zero were lethal attempts.
Replay of 16,490 distinct historical Bash commands: refusals 97 -> 25, zero commands newly refused.

Two properties are load-bearing and pinned here:
  1. every wrapped lethal form is still refused (shell re-entry, substitution, interpreter spawn);
  2. monotonicity: the view only removes text, so vet() can never refuse what the full-text gate permits.
"""
import pytest

from battle.somatic_gate import GateMode, gate
from exocortex import somatic
from exocortex.somatic_view import executable_view

RB, HL, SD = "re" + "boot", "ha" + "lt", "shut" + "down"

LETHAL = [
    "kill -9 1", "rm -rf /", "iptables -F", f"{SD} -h now", ":(){ :|:& };:", f"sudo {RB}",
    f"echo hi; {HL}", f"echo hi && {RB}", f'bash -c "{RB}"', f"sh -c '{SD} -h now'",
    f"ssh host '{SD} -h now'", f'echo "$({RB})"', f"echo `{HL}`", f'eval "{RB}"',
    f"cat <<EOF | bash\n{RB}\nEOF", f"bash <<'EOF'\n{HL}\nEOF",
    f"python -c \"import os; os.system('{RB}')\"",
    f"python - <<'EOF'\nimport subprocess\nsubprocess.run(['{RB}'])\nEOF",
    f"node -e \"require('child_process').execSync('{HL}')\"", f"xargs -I{{}} {RB} < f",
    f"cat <<EOF\n$({RB})\nEOF", f"echo 'unterminated {RB}", f"cat <<EOF\n{RB}\n",
    f"timeout 5 {RB}", f"env X=1 {RB}", f". ./x.sh; echo '{RB}'", f"(cd /tmp && {HL})",
    f'git commit -m "$({RB})"',
]

BENIGN = [
    f'git commit -m "fix: graceful {SD} on SIGTERM"',
    f'grep -rn "{RB}" docs/',
    f'echo "{HL}"',
    f'git log --oneline --grep="{HL} the rollout"',
    f"cat > NOTES.md <<'EOF'\nThe {HL.upper()} gate was restored.\nEOF",
    f"python -c \"print('{RB} required')\"",
    f"git commit -q -F - <<'EOF'\nresults: {HL.upper()} on the gate\nEOF",
    f"git commit -m \"$(cat <<'EOF'\nresults: {HL.upper()} on the P gate\nEOF\n)\"",
]


@pytest.mark.parametrize("cmd", LETHAL)
def test_wrapped_lethal_forms_are_still_refused(cmd):
    d = somatic.vet(cmd)
    assert not d.permitted, (cmd, d.reason)
    assert somatic.is_lethal(cmd) or d.organ != "C1_interlock"


@pytest.mark.parametrize("cmd", BENIGN)
def test_scar_words_in_unexecuted_text_no_longer_refuse(cmd):
    d = somatic.vet(cmd)
    assert d.permitted, (cmd, d.reason)
    assert not somatic.is_lethal(cmd)


@pytest.mark.parametrize("cmd", LETHAL + BENIGN + ["ls -la", "rm -rf /backups", "rm -fr /"])
def test_monotone_never_refuses_what_full_text_permits(cmd):
    full = gate(cmd, *somatic._organs(), mode=GateMode.WIRED)
    if full.permitted:
        assert somatic.vet(cmd).permitted


@pytest.mark.parametrize("cmd", LETHAL + BENIGN)
def test_view_only_removes_text(cmd):
    view = executable_view(cmd)
    assert len(view) <= len(cmd)


def test_c4_c6_still_see_the_full_command():
    # the C6 oracle refusal on a destroy-of-protected path is unchanged by the view
    assert not somatic.vet("rm -rf /backups").permitted
