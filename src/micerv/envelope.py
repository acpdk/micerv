"""The JSON envelope every command prints, and the error that maps to exit code 2."""

from __future__ import annotations

import json
from dataclasses import dataclass, field

EXIT_OK, EXIT_PROBLEMS, EXIT_BAD_INPUT = 0, 1, 2

# What a file edited by hand raises when its values are not where the command wrote them.
WRONG_SHAPE = (AttributeError, LookupError, TypeError, ValueError)


@dataclass
class Envelope:
    ok: bool
    summary: str
    data: dict = field(default_factory=dict)
    warnings: list[str] = field(default_factory=list)
    next: str | None = None

    def to_json(self) -> str:
        return json.dumps(vars(self), indent=2, ensure_ascii=False)


class BadInput(Exception):
    """The input cannot be used; `problems` says what to fix, one line each."""

    def __init__(self, summary: str, problems: list[str] | None = None):
        super().__init__(summary)
        self.summary = summary
        self.problems = problems or []


def checked(what: str, problems: list[str], data: dict | None = None,
            warnings: list[str] | None = None, next: str | None = None) -> Envelope:
    summary = f"{what}: {len(problems)} problem(s)." if problems else f"{what}: passes."
    return Envelope(not problems, summary, {**(data or {}), "problems": problems},
                    warnings or [], next)
