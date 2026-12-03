"""Turns the host harness starts on its own, which arrive on UserPromptSubmit like a human prompt.

Claude Code fires ``UserPromptSubmit`` for background-task notifications, subagent hand-backs,
scheduled tasks and messages from other sessions ("UserPromptSubmit hooks don't fire only on prompts
you type", hooks reference, read 2026-11-19). The payload carries no source field, so the only signal
is the text. Before this module the hook classified those turns as goal-classes and re-rooted the trail
(estate census 2026-11-19: class ``task-id#1`` = 193 of 342 prompt rows in one repo since 2026-10-01).

Only prefixes VERIFIED by a capture probe on a real payload are listed (2026-11-19, Claude Code, lab
repo). Add a prefix only with the same evidence; a guessed prefix could swallow a human prompt.
This module is deliberately outside the ADR-016 pin so the list can grow without a re-baseline.
"""
from __future__ import annotations

VERIFIED_PREFIXES: tuple[str, ...] = (
    "<task-notification>",     # background Bash / agent completion (probe 2026-11-19)
    "<agent-message from=",    # subagent hand-back / teammate message (probe 2026-11-19)
)


def is_harness_turn(prompt: str) -> bool:
    """True when the prompt is a harness-started turn, not a person's request."""
    return str(prompt or "").lstrip().startswith(VERIFIED_PREFIXES)
