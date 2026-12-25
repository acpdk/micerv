"""The stages of a work. The files on disk say which one is current, not the model."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path

from micerv import design, export, guardian, prose
from micerv.envelope import WRONG_SHAPE, BadInput
from micerv.language import count_words
from micerv.memory import store
from micerv.reader import report
from micerv.work import (
    OUTLINE_FILE,
    SOUL_FILE,
    TEXT_DIR,
    WORK_FILE,
    read_object,
    read_scenes,
    text_hash,
)

SCENE_WORDS_TOLERANCE = 0.3
MAX_TIMES_PLANNED = 3  # a longer scene is not searched for phrases: it could stall a hook


@dataclass
class Work:
    root: Path
    brief: dict
    soul: dict = field(default_factory=dict)
    outline: dict = field(default_factory=dict)
    scenes: dict[str, str] = field(default_factory=dict)

    def planned(self) -> dict[str, int]:
        scenes = design.objects(self.outline.get("scenes"))
        return {str(s.get("id")): s.get("words") for s in scenes}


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
                read_scenes(root / TEXT_DIR))


def check_brief(work: Work) -> list[str]:
    return design.check_brief(work.brief)


def check_soul(work: Work) -> list[str]:
    if not work.soul:
        return [f"{SOUL_FILE} does not exist"]
    return check_brief(work) or design.check_soul(work.soul, work.brief["language"])


def check_outline(work: Work) -> list[str]:
    if not work.outline:
        return [f"{OUTLINE_FILE} does not exist"]
    return check_brief(work) or \
        design.check_outline(work.outline, work.brief["target_words"]) or \
        design.check_secret_holders(work.outline, work.soul)


def scene_problems(work: Work, scene_ids: list[str]) -> list[str]:
    problems, searched = [], {}
    for scene_id in scene_ids:
        if scene_id not in work.scenes:
            problems.append(f"{TEXT_DIR}/{scene_id}.md does not exist")
            continue
        planned, words = work.planned()[scene_id], count_words(work.scenes[scene_id])
        if abs(words - planned) > SCENE_WORDS_TOLERANCE * planned:
            problems.append(f"{scene_id}: {words} words; the outline says {planned}, give or take "
                            f"{SCENE_WORDS_TOLERANCE:.0%}")
        if words <= MAX_TIMES_PLANNED * planned:
            searched[scene_id] = work.scenes[scene_id]
    return problems + prose.phrase_problems(searched, work.brief["language"], work.soul)


def check_trial(work: Work) -> list[str]:
    """The trial proves the voice and the pull once; later edits belong to the full reading."""
    first = next(iter(work.planned()))
    if first not in work.scenes:
        return [f"{TEXT_DIR}/{first}.md does not exist"]
    current = text_hash({first: work.scenes[first]})
    standing = report.verdict_problems(work.root, current, trial=True)
    return standing if not standing else scene_problems(work, [first]) + standing


def check_draft(work: Work) -> list[str]:
    planned = list(work.planned())
    extra = [f"{TEXT_DIR}/{i}.md is not in the outline" for i in work.scenes if i not in planned]
    return store.problems(work) + scene_problems(work, planned) + extra


def check_reading(work: Work) -> list[str]:
    return report.verdict_problems(work.root, text_hash(work.scenes), trial=False)


def check_guardian(work: Work) -> list[str]:
    return guardian.standing_problems(work.root, work.scenes)


def check_delivery(work: Work) -> list[str]:
    path = work.root / export.EXPORT_RECORD
    if not path.is_file():
        return ["the finished text has not been exported"]
    saved = read_object(path)
    if saved["content"] != export.content_hash(work.brief, work.scenes):
        return ["the text, its title or its author changed after the export"]
    return [f"{name} does not exist" for name in saved["files"] if not (work.root / name).is_file()]


STAGES = (
    Stage("brief", "The person's answers", "micerv-start",
          "Ask the kickoff questions of the skill and write work.json.", check_brief),
    Stage("soul", "What only this work can be", "literary-soul",
          "Write docs/soul.json: the obvious options discarded, how that place talks (skill "
          "native-language), the voice, the characters and the ending.", check_soul),
    Stage("outline", "The scenes and the questions that pull the reader", "story-structure",
          "Write docs/outline.json: what turns in each scene, the questions it opens and closes.",
          check_outline),
    Stage("trial", "One scene that makes a stranger want the next", "scene-writing",
          "Write the first scene, then have a fresh reader read it: `micerv read start --trial` "
          "(skill reader-bot).", check_trial),
    Stage("draft", "Every scene", "scene-writing",
          "First clear what is listed about the memory (skill work-memory): a fresh "
          "micerv-archivist reads each scene that lacks it, and a contradiction is fixed in the "
          "text (skill revision). Then write the next missing scene, in order, one worker at a "
          "time.", check_draft),
    Stage("reading", "The reader bot reads the whole text", "reader-bot",
          "If findings of a reading are listed, fix the text first (skill revision). Then have a "
          "new reader read it whole: `micerv read start`.", check_reading),
    Stage("guardian", "The soul guardian accepts the text", "soul-guardian",
          "If findings of the guardian are listed, fix the text first (skill revision), which "
          "needs a new reading. Otherwise have a fresh guardian judge it with `micerv judge`.",
          check_guardian),
    Stage("delivery", "The finished text", "micerv-start",
          "Run `micerv export`, then tell the person what no human has read yet.",
          check_delivery),
)


def evaluate(work: Work) -> tuple[Stage | None, list[str]]:
    """The first stage that fails and why; (None, []) when the work is finished."""
    for stage in STAGES:
        try:
            problems = stage.check(work)
        except BadInput as error:
            problems = [error.summary, *error.problems]
        except WRONG_SHAPE as error:
            problems = [f"a file of this work is damaged ({type(error).__name__}: {error}). If it "
                        "is in .micerv/, the person must delete it by hand"]
        if problems:
            return stage, problems
    return None, []


def is_past(work: Work, stage_id: str) -> bool:
    current, _ = evaluate(work)
    order = [s.id for s in STAGES]
    return current is None or order.index(current.id) > order.index(stage_id)
