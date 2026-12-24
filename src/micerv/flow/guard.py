"""What an agent may write in a work, decided before each tool call.

1. Evidence (.micerv/) is written by the micerv command, never by hand.
2. No prose before its design: text/ is locked until the outline passes, and every scene but the
   first until the trial scene passes.
"""

from __future__ import annotations

import re
from pathlib import Path

from micerv.envelope import BadInput
from micerv.flow import stages
from micerv.work import STATE_DIR, TEXT_DIR

PATH_KEYS = ("file_path", "notebook_path")
SEPARATORS = re.compile(r"&&|\|\||[;\n|]|(?<![>&])&(?![>&])")
READ_ONLY = re.compile(r"^\s*(?:cat|head|tail|grep|rg|ls|wc|jq|less|find(?!.*-(?:delete|exec))|"
                       r"diff|git\s+(?:add|status|diff|log|commit|show))\b")
REDIRECT = re.compile(r"(?:>>?|\btee\s+(?:-a\s+)?)\s*['\"]?([^\s'\";|&]+)")


def reason_to_refuse(root: Path, cwd: Path, tool_input: dict) -> str | None:
    """Why the call is refused, or None."""
    command = tool_input.get("command")
    if isinstance(command, str):
        return _shell_reason(root, cwd, command)
    for key in PATH_KEYS:
        if isinstance(tool_input.get(key), str):
            return _write_reason(root, cwd, tool_input[key])
    return None


def _relative(root: Path, cwd: Path, name: str) -> Path | None:
    try:
        return (cwd / name).resolve().relative_to(root.resolve())
    except (ValueError, OSError):
        return None


def _write_reason(root: Path, cwd: Path, name: str) -> str | None:
    path = _relative(root, cwd, name)
    if path is None or not path.parts:
        return None
    if path.parts[0] == STATE_DIR:
        return _evidence_reason()
    return _prose_reason(root, path) if path.parts[0] == TEXT_DIR else None


def _evidence_reason() -> str:
    return (f"{STATE_DIR}/ holds evidence that only the micerv command writes. Fix the text and "
            "run the real check (`micerv flow next` says which).")


def _prose_reason(root: Path, path: Path) -> str | None:
    try:
        work = stages.load(root)
        past_trial = stages.is_past(work, "trial")
        past_outline = past_trial or stages.is_past(work, "outline")
    except BadInput as error:
        return f"The work cannot be read, so prose stays locked: {error.summary}"
    if past_trial:
        return None
    if past_outline and path.stem == next(iter(work.planned())):
        return None
    missing = "the trial scene passes" if past_outline else "the outline passes"
    return f"{path.as_posix()} is locked until {missing}. Run `micerv flow next` and do that step."


def _shell_reason(root: Path, cwd: Path, command: str) -> str | None:
    for part in SEPARATORS.split(command):
        targets = REDIRECT.findall(part)
        for target in targets:
            reason = _write_reason(root, cwd, target)
            if reason:
                return reason
        if STATE_DIR in part and not READ_ONLY.search(part):
            return _evidence_reason()
    return None
