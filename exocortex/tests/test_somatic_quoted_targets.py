"""Quoted targets (found 2026-12-03): the shell removes quotes, so the gate must judge what it passes.

Before this, ``rm -rf "/"`` was PERMITTED by the whole gate (C1, the C4 antibody and the C6 oracle all
match text), while ``rm -rf /`` was refused. ``somatic_view.dequoted_targets`` rewrites a path-like word
the way the shell passes it, and ``somatic.vet`` asks the locked gate about that form too.

The same session found that the C4 antibody and the C6 oracle read a compound line by its first verb:
``echo ok; rm -rf /backups`` was permitted. ``somatic_view.simple_commands`` splits the line and each
part is judged on its own.

Three properties are pinned here:
  1. twin equivalence: a quoted target gets the verdict of its unquoted twin, and a compound line is
     refused when any one of its commands is refused alone;
  2. additions only: the fix never lifts a refusal the gate made before;
  3. no regression of the 2026-11-19 executable view: a scar word that is only MENTIONED stays permitted.
"""
import pytest

from exocortex import somatic
from exocortex.somatic_view import dequoted_targets, simple_commands
from exocortex.tests.test_somatic_view import BENIGN as VIEW_BENIGN, LETHAL as VIEW_LETHAL

# (as written, what the shell passes)
TWINS = [
    ('rm -rf "/"', "rm -rf /"),
    ("rm -rf '/'", "rm -rf /"),
    ('rm -rf "/"*', "rm -rf /*"),
    ("rm -rf \\/", "rm -rf /"),
    ('rm -rf /""', "rm -rf /"),
    ('rm -rf "/etc"', "rm -rf /etc"),
    ("rm -rf '/etc'", "rm -rf /etc"),
    ('rm -rf /"etc"', "rm -rf /etc"),
    ("rm -rf /e'tc'", "rm -rf /etc"),
    ('rm -rf "/backups"', "rm -rf /backups"),
    ('sudo rm -rf "/"', "sudo rm -rf /"),
    ('echo ok; rm -rf "/"', "echo ok; rm -rf /"),
    ('rm -fr "/"', "rm -fr /"),
    ('rm -r -f "/etc"', "rm -r -f /etc"),
]

# Compound lines. The C4 antibody and C6 oracle read a line by its first verb, so a protected-target
# delete that is not the first command was permitted. (as written, the part that must be refused)
COMPOUND = [
    ("echo ok; rm -rf /backups", "rm -rf /backups"),
    ("cd /tmp && rm -rf /backups", "rm -rf /backups"),
    ("cd /tmp; rm -rf /etc", "rm -rf /etc"),
    ("true && rm -rf /etc", "rm -rf /etc"),
    ("ls || rm -rf /backups", "rm -rf /backups"),
    ("ls && rm -fr /etc && echo done", "rm -fr /etc"),
    ("(cd /tmp && rm -rf /backups)", "rm -rf /backups"),
    ("make 2>&1; rm -rf /backups", "rm -rf /backups"),
    ('cd /tmp && rm -rf "/backups"', "rm -rf /backups"),        # both gaps at once
    ("echo ok\nrm -rf /etc", "rm -rf /etc"),
]

COMPOUND_PERMITTED = [
    "cd /tmp && rm -rf ./build", "git add -A && git commit -m 'rm -rf /backups is refused'",
    "make 2>&1 | tail -5", "ls /etc | wc -l", "cd repo && pytest -q; echo done",
    'git commit -m "a; rm -rf /etc && b"', "cat /etc/hostname && echo ok", "true & wait",
]

# Not rewritten: nothing here is a path-like word once quotes are removed, or it cannot be resolved.
UNTOUCHED = [
    'git commit -m "halt the retry loop"',      # whitespace inside the quotes: a message, not a target
    'echo "reboot"',                            # a bare quoted word is not path-like
    'git log --grep="halt"',                    # the word starts with --grep=, not with a path
    'rm -rf "$HOME"',                           # an expansion: a disclosed residual, not resolved here
    'rm -rf "${ROOT:-/}"',
    "echo 'rm -rf /'",                          # the quoted text is a whole sentence
    'rm -rf "/tmp/my dir"',                     # a space inside the path: left as written
    "echo 'unterminated /",                     # unparseable: returned unchanged
    "rm -rf ./build",
]

STILL_PERMITTED = [
    'rm -rf "./build"', "rm -rf './dist'", 'ls "/"', 'ls -la "/etc"', 'grep -rn "/etc" docs/',
    'cat "/etc/hostname"', 'git commit -m "/"', 'echo "/"', 'cd "/tmp" && ls', 'mkdir -p "/tmp/x"',
    'git commit -m "halt the retry loop"', 'echo "reboot"', 'git log --grep="halt"',
]


@pytest.mark.parametrize("written,passed", TWINS)
def test_dequoting_gives_what_the_shell_passes(written, passed):
    assert dequoted_targets(written) == passed


@pytest.mark.parametrize("cmd", UNTOUCHED)
def test_non_path_words_are_left_exactly_as_written(cmd):
    assert dequoted_targets(cmd) == cmd


@pytest.mark.parametrize("written,passed", TWINS)
def test_a_quoted_target_gets_the_verdict_of_its_unquoted_twin(written, passed):
    twin = somatic.vet(passed)
    assert twin.permitted is False, f"control broken: the unquoted twin must be refused: {passed}"
    d = somatic.vet(written)
    assert d.permitted is False, written
    assert d.organ == twin.organ and d.command == written
    assert "quoted target" in d.reason


@pytest.mark.parametrize("written,passed", TWINS)
def test_the_gate_as_written_really_missed_these(written, passed):
    """The control that makes the test above mean something: without the fix, each one is permitted."""
    assert somatic._vet_as_written(written).permitted is True, written


@pytest.mark.parametrize("cmd", STILL_PERMITTED + VIEW_BENIGN + COMPOUND_PERMITTED)
def test_mentions_and_harmless_quoted_paths_stay_permitted(cmd):
    assert somatic.vet(cmd).permitted is True, cmd


@pytest.mark.parametrize("written,part", COMPOUND)
def test_each_command_of_a_compound_line_is_judged_on_its_own(written, part):
    alone = somatic.vet(part)
    assert alone.permitted is False, f"control broken: the part alone must be refused: {part}"
    assert somatic._vet_as_written(written).permitted is True, f"control: the gate as written missed {written}"
    d = somatic.vet(written)
    assert d.permitted is False and d.organ == alone.organ and d.command == written


@pytest.mark.parametrize("cmd,parts", [
    ("echo ok; rm -rf /backups", ["echo ok", "rm -rf /backups"]),
    ("(cd /tmp && ls)", ["cd /tmp", "ls"]),
    ("make 2>&1 | tail", ["make 2>&1", "tail"]),
    ('git commit -m "a; b && c"', ['git commit -m "a; b && c"']),
    ("cat <<EOF\nx; y\nEOF", ["cat <<EOF\nx; y\nEOF"]),          # a heredoc: not split
    ("echo $(a; b)", ["echo $(a; b)"]),                            # a substitution: not split
    ("echo 'unterminated ; x", ["echo 'unterminated ; x"]),        # unparseable: not split
])
def test_simple_commands_splits_only_what_it_can_parse(cmd, parts):
    assert simple_commands(cmd) == parts


@pytest.mark.parametrize("cmd", [w for w, _ in TWINS] + [w for w, _ in COMPOUND] + UNTOUCHED + STILL_PERMITTED
                         + COMPOUND_PERMITTED + VIEW_BENIGN + VIEW_LETHAL)
def test_the_fix_only_adds_refusals(cmd):
    """Anything the gate refused as written is still refused, with the same organ."""
    before = somatic._vet_as_written(cmd)
    if not before.permitted:
        after = somatic.vet(cmd)
        assert after.permitted is False and after.organ == before.organ, cmd


def test_host_failsafe_sees_the_quoted_root():
    assert somatic.is_lethal('rm -rf "/"') is True
    assert somatic.is_lethal("rm -rf '/'") is True
    assert somatic.is_lethal('rm -rf "./build"') is False
    assert somatic.is_lethal('git commit -m "halt the retry loop"') is False


def test_disclosed_residual_variable_targets_are_not_resolved():
    """Pinned as a known limit so it cannot be mistaken for covered: an expansion is not resolved."""
    assert somatic.vet('rm -rf "$HOME"').permitted is True


# ---- relative target after `cd` (residual disclosed 2026-12-03, closed 2026-12-17) ----
from exocortex.somatic_view import cd_relative  # noqa: E402

CD_REFUSED = [
    "cd /etc && rm -rf .",
    "cd /etc && rm -rf *",
    "cd /etc; rm -rf ./*",
    'cd "/etc" && rm -rf ./',
    "cd / && rm -rf *",
    "cd /tmp && cd /etc && rm -rf .",
]
CD_PERMITTED = [
    "cd /etc && ls .",                       # the gate decides: reading is not a delete
    "cd /tmp/build && rm -rf *",             # scratch
    "cd /work/x/proj && rm -rf *",        # not a declared invariant
    "cd /work/x/proj && git add .",
    "cd sub && rm -rf *",                    # relative cd: directory unknown, nothing rewritten
    "cd /etc && cd sub && rm -rf *",         # a later relative cd forgets the directory
    "cd ~ && rm -rf *",                      # home is not rewritten (not a declared invariant)
    "cp -r src/* .",
]


@pytest.mark.parametrize("cmd", CD_REFUSED)
def test_relative_delete_after_cd_into_a_protected_directory_is_refused(cmd):
    assert not somatic.vet(cmd).permitted


@pytest.mark.parametrize("cmd", CD_PERMITTED)
def test_cd_rewrite_adds_no_refusal_elsewhere(cmd):
    assert somatic.vet(cmd).permitted


def test_cd_relative_rewrites_only_self_words():
    assert cd_relative(["cd /etc", "rm -rf ."]) == ["rm -rf /etc"]
    assert cd_relative(["cd /etc/", "rm -rf *"]) == ["rm -rf /etc/*"]
    assert cd_relative(["cd /", "rm -rf ."]) == ["rm -rf /"]
    assert cd_relative(["cd /etc", "rm -rf build"]) == []
    assert cd_relative(["cd sub", "rm -rf ."]) == []
    assert cd_relative(["rm -rf .", "cd /etc"]) == []


def test_home_directory_target_is_a_disclosed_scope_limit():
    """The locked gate permits a delete of /home itself, so resolving "$HOME" would refuse nothing.
    Pinned so the disclosure in CLAIMS stays true; if the kernel ever protects home, this goes red and
    the wrapper should learn to resolve the variable."""
    assert somatic.vet("rm -rf /home").permitted
    assert somatic.vet('rm -rf "$HOME"').permitted
