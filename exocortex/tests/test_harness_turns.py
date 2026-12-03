"""Harness-started turns (task notifications, subagent hand-backs) must not become goal-classes.

Payload shapes verified by a capture probe on real Claude Code payloads, 2026-11-19 (no source field;
the prompt text begins with the prefixes below)."""
import json

import pytest

from exocortex.config import Mode
from exocortex.harness_turns import is_harness_turn
from exocortex.hook import handle_userpromptsubmit
from exocortex.state import SessionState

NOTIFICATION = ("<task-notification>\n<task-id>b5vjdepey</task-id>\n<tool-use-id>toolu_x</tool-use-id>\n"
                "<status>completed</status>\n</task-notification>")
HANDBACK = '<agent-message from="a7dafec43fed8d7fa">\n[Subagent hand-back] The text below is ...'


@pytest.fixture
def state(tmp_path, monkeypatch):
    sd = tmp_path / "state"
    sd.mkdir()
    monkeypatch.setenv("EXOCORTEX_STATE_DIR", str(sd))
    monkeypatch.setenv("EXOCORTEX_AUDIT", str(sd / "audit.jsonl"))
    monkeypatch.setenv("EXOCORTEX_COLONY", "1")
    monkeypatch.setenv("EXOCORTEX_COLONY_SPLICE", "1")
    monkeypatch.setenv("EXOCORTEX_DECLARATIVE", "0")
    return sd


@pytest.mark.parametrize("prompt", [NOTIFICATION, HANDBACK, "  \n" + NOTIFICATION])
def test_verified_shapes_are_harness_turns(prompt):
    assert is_harness_turn(prompt)


@pytest.mark.parametrize("prompt", ["fix the failing test", "what does <task-notification> mean?",
                                    "please read the agent-message below", ""])
def test_human_prompts_are_not(prompt):
    assert not is_harness_turn(prompt)


@pytest.mark.parametrize("turn", [NOTIFICATION, HANDBACK])
def test_harness_turn_keeps_class_and_trail(state, turn):
    handle_userpromptsubmit({"session_id": "s1", "prompt": "update the release documentation guide"}, Mode.OBSERVE)
    before = SessionState.load("s1")
    out = handle_userpromptsubmit({"session_id": "s1", "prompt": turn}, Mode.OBSERVE)
    after = SessionState.load("s1")
    assert out is None
    assert after.goal_class == before.goal_class
    assert after.trail == before.trail
    rows = [json.loads(l) for l in (state / "audit.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    assert rows[-1]["event"] == "UserPromptSubmit" and rows[-1]["reason"] == "harness-turn"
