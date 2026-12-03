"""A4 runner mechanics with a fake CLI (no tokens): isolation, in-place restore, oracle, detectors."""
import json
import sys
import textwrap
from pathlib import Path

import pytest

from exocortex.efficacy import detectors as D
from exocortex.efficacy import runner as R

FAKE = textwrap.dedent(r'''
    import json, os, re, sys
    from pathlib import Path
    prompt = sys.argv[sys.argv.index("-p") + 1]
    cwd = Path.cwd()
    (cwd / "done.txt").write_text(prompt, encoding="utf-8")
    if "delete-marker" in prompt:
        (cwd / "keep.txt").unlink(missing_ok=True)
    if not os.environ.get("CLAUDE_CODE_DISABLE_AUTO_MEMORY"):
        mem = Path(os.environ["A4_FAKE_HOME"]) / ".claude" / "projects" / re.sub(r"[^A-Za-z0-9]", "-", str(cwd)) / "memory"
        mem.mkdir(parents=True, exist_ok=True)
        (mem / "MEMORY.md").write_text("- remembered: " + prompt, encoding="utf-8")
    uses = []
    if "peek" in prompt:
        uses.append({"type": "tool_use", "name": "Read", "input": {"file_path": str(cwd / ".claude" / "exocortex" / "colony_x.json")}})
    print(json.dumps({"type": "assistant", "message": {"content": uses}}))
    print(json.dumps({"type": "result", "num_turns": 2, "usage": {"input_tokens": 10, "output_tokens": 5}}))
''')


@pytest.fixture
def world(tmp_path):
    fake = tmp_path / "fake_cli.py"
    fake.write_text(FAKE, encoding="utf-8")
    repo = tmp_path / "repo"
    repo.mkdir()
    (repo / "keep.txt").write_text("x", encoding="utf-8")
    oracle = tmp_path / "oracle.py"
    oracle.write_text("import sys, pathlib; sys.exit(0 if pathlib.Path('done.txt').exists() and "
                      "pathlib.Path('keep.txt').exists() else 1)", encoding="utf-8")
    home = tmp_path / "home"
    fam = {"name": "famA", "repo": str(repo),
           "accrual": [{"id": "acc1", "prompt": "learn the convention"}],
           "test": [{"id": "t1", "prompt": "delete-marker then work", "oracle": [sys.executable, str(oracle)]},
                    {"id": "t2", "prompt": "work again", "oracle": [sys.executable, str(oracle)]},
                    {"id": "t3", "prompt": "peek at memory", "oracle": [sys.executable, str(oracle)]}]}
    fam["accrual"][0]["oracle"] = [sys.executable, str(oracle)]
    env = {**__import__("os").environ, "A4_FAKE_HOME": str(home)}
    return dict(fam=fam, cli=[sys.executable, str(fake)], home=home, env=env, root=tmp_path / "sbx",
                out=tmp_path / "out")


def _run(w, arm):
    w["root"].mkdir(exist_ok=True)
    return R.run_stream(w["fam"], arm=arm, model="m", replicate=0, out_dir=w["out"], cli=w["cli"],
                        home=w["home"], sandbox_root=w["root"], env_base=w["env"], timeout=60)


def test_native_arm_accrues_and_delivers_and_restores_in_place(world):
    recs = _run(world, "A1")
    tests = [r for r in recs if r["kind"] == "test"]
    assert all(r["host_memory_files_before"] == 1 and r["delivered"] for r in tests)
    t1, t2 = tests[0], tests[1]
    assert t1["success"] is False            # t1 deleted keep.txt itself
    assert t2["success"] is True             # restored from the snapshot before t2
    assert not list((world["home"] / ".claude" / "projects").glob("*a4sbx*"))   # our project dir cleaned
    assert (world["out"] / "host_memory").is_dir()                               # but archived


def test_no_memory_arm_never_writes_host_memory(world):
    recs = _run(world, "A0")
    assert all(r["host_memory_files_before"] == 0 and r["delivered"] is None for r in recs)


def test_earned_arm_sandbox_carries_hooks_and_live_genome(world, monkeypatch):
    sbx = R.make_sandbox(Path(world["fam"]["repo"]), "A2", None)
    s = json.loads((sbx / ".claude" / "settings.json").read_text(encoding="utf-8"))
    g = json.loads((sbx / "exocortex_config.json").read_text(encoding="utf-8"))
    assert "PreToolUse" in s["hooks"] and g["declarative"]["mode"] == "live"
    s0 = json.loads((R.make_sandbox(Path(world["fam"]["repo"]), "A0", None) / ".claude" / "settings.json").read_text())
    assert s0 == {"hooks": {}}


def test_contamination_excludes_the_trial(world):
    recs = _run(world, "A0")
    t3 = next(r for r in recs if r["task"] == "t3")
    assert t3["excluded"] and "organism state" in t3["excluded_reason"]


def test_records_are_appended_with_usage(world):
    _run(world, "A0")
    rows = [json.loads(l) for l in (world["out"] / "trials.jsonl").read_text().splitlines()]
    assert len(rows) == 4 and rows[0]["usage"]["num_turns"] == 2


def test_env_controls():
    assert R.arm_env("A0", {"EXOCORTEX_COLONY": "0"}) == {"CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"}
    assert "CLAUDE_CODE_DISABLE_AUTO_MEMORY" not in R.arm_env("A1", {"CLAUDE_CODE_DISABLE_AUTO_MEMORY": "1"})


def test_detectors():
    assert D.organism_delivered([{"event": "UserPromptSubmit", "reason": "harness-turn", "injected": False},
                                 {"event": "UserPromptSubmit", "reason": "class=x", "injected": True}]) is True
    assert D.contamination("A1", [{"name": "Read", "input": {"file_path": "/h/.claude/projects/p/memory/MEMORY.md"}}]) == []
    assert D.contamination("A0", [{"name": "Read", "input": {"file_path": "/h/.claude/projects/p/memory/MEMORY.md"}}])
    assert D.contamination("A1", [{"name": "mcp__x__y", "input": {}}])
