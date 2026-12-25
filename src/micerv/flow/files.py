"""A work loaded from its files, and what a stage is."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from micerv.design import ARTICLE_KINDS, HEADLINE, headline, objects
from micerv.work import (
    DOSSIER_FILE,
    OUTLINE_FILE,
    PLAN_FILE,
    SOUL_FILE,
    TEXT_DIR,
    WORK_FILE,
    read_object,
    read_scenes,
)


@dataclass
class Work:
    root: Path
    brief: dict
    soul: dict = field(default_factory=dict)
    outline: dict = field(default_factory=dict)
    dossier: dict = field(default_factory=dict)
    plan: dict = field(default_factory=dict)
    scenes: dict[str, str] = field(default_factory=dict)

    @property
    def is_article(self) -> bool:
        return self.brief.get("kind") in ARTICLE_KINDS

    @property
    def style(self) -> dict:
        """The file that holds how the work talks and the clichés it allows."""
        return self.plan if self.is_article else self.soul

    @property
    def judged(self) -> dict[str, str]:
        """What a reader and a judge see, and so what their verdict belongs to."""
        return {HEADLINE: headline(self.brief)} | self.scenes if self.is_article else self.scenes

    def planned(self) -> dict[str, int]:
        rows = self.plan.get("sections") if self.is_article else self.outline.get("scenes")
        return {str(r.get("id")): r.get("words") for r in objects(rows)}


@dataclass(frozen=True)
class Stage:
    id: str
    title: str
    skill: str
    do: str
    check: Callable[[Work], list[str]]


def load(root: Path) -> Work:
    def optional(name: str) -> dict:
        path = root / name
        return read_object(path) if path.is_file() else {}
    return Work(root, read_object(root / WORK_FILE), optional(SOUL_FILE), optional(OUTLINE_FILE),
                optional(DOSSIER_FILE), optional(PLAN_FILE), read_scenes(root / TEXT_DIR))
