"""Claude Code hooks: `micerv flow hook --event E` with the event's JSON on stdin.

Outside a work every hook allows. Inside one, a guard that cannot decide refuses the prose
(guard.py), and any other failure allows, because a broken hook must not lock the person out.
"""

from __future__ import annotations

import hashlib
import json
from pathlib import Path

from micerv.envelope import BadInput
from micerv.flow import guard, stages
from micerv.work import STATE_DIR, find_root, parse_object, read_object, write_object

HOLD_STATE = f"{STATE_DIR}/hook.json"
MAX_HOLDS = 3  # on the same problems, so a model that cannot pass reports it to the person
MAX_SHOWN = 10
EVENTS = ("SessionStart", "UserPromptSubmit", "PreToolUse", "Stop")


def run(event: str, raw: str) -> str:
    """The JSON the agent reads, or "" to allow."""
    try:
        payload = parse_object(raw or "{}", "the event")
        cwd = Path(str(payload.get("cwd") or "."))
        root = find_root(cwd)
        if root is None:
            return ""
        if event == "PreToolUse":
            return _on_tool(root, cwd, payload.get("tool_input"))
        if event == "Stop":
            return _on_stop(root)
        return _context(event, brief(root))
    except (BadInput, OSError, KeyError, TypeError, ValueError) as error:
        return _context(event, f"MiCerv could not check this work: {error}") \
            if event in ("SessionStart", "UserPromptSubmit") else ""


def brief(root: Path) -> str:
    stage, problems = stages.evaluate(stages.load(root))
    if stage is None:
        return "MiCerv: every stage of this work passes."
    shown = "\n".join(f"- {p}" for p in problems[:MAX_SHOWN])
    more = f"\n- and {len(problems) - MAX_SHOWN} more" if len(problems) > MAX_SHOWN else ""
    return (f"MiCerv, stage {stage.id} ({stage.title}). Skill: {stage.skill}. {stage.do}\n"
            f"Missing:\n{shown}{more}")


def _context(event: str, text: str) -> str:
    return json.dumps({"hookSpecificOutput": {"hookEventName": event, "additionalContext": text}})


def _on_tool(root: Path, cwd: Path, tool_input: object) -> str:
    reason = guard.reason_to_refuse(root, cwd, tool_input if isinstance(tool_input, dict) else {})
    if reason is None:
        return ""
    return json.dumps({"hookSpecificOutput": {
        "hookEventName": "PreToolUse", "permissionDecision": "deny",
        "permissionDecisionReason": reason}})


def _on_stop(root: Path) -> str:
    """Hold a one-shot run while a stage fails; the brief waits for the person."""
    work = stages.load(root)
    stage, problems = stages.evaluate(work)
    if stage is None or stage.id == "brief" or work.brief.get("mode") != "one-shot":
        return ""
    key = hashlib.sha256(json.dumps([stage.id, problems]).encode()).hexdigest()[:16]
    path = root / HOLD_STATE
    state = read_object(path) if path.is_file() else {}
    holds = state.get("holds", 0) + 1 if state.get("key") == key else 1
    if holds > MAX_HOLDS:
        return ""
    write_object(path, {"key": key, "holds": holds})
    last = ("\nThis is the last hold: if you cannot pass it, tell the person which check fails "
            "and why, in their language.") if holds == MAX_HOLDS else ""
    return json.dumps({"decision": "block", "reason": brief(root) + last})
