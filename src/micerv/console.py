"""Where a command runs and what it is given on stdin."""

from __future__ import annotations

import sys
from pathlib import Path

from micerv.envelope import BadInput
from micerv.work import MAX_FILE_BYTES, WORK_FILE, decode, find_root, parse_object


def work_root() -> Path:
    root = find_root(Path.cwd())
    if root is None:
        raise BadInput(f"No {WORK_FILE} here or above. Start with `micerv init`.")
    return root


def state_root() -> Path:
    """Readings and duels also work on texts that are not a MiCerv work."""
    return find_root(Path.cwd()) or Path.cwd()


def stdin_object() -> dict:
    return parse_object(decode(sys.stdin.buffer.read(MAX_FILE_BYTES + 1), "stdin"), "stdin")
