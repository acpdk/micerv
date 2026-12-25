"""The stages of a story."""

from __future__ import annotations

from micerv import design, export
from micerv.flow.checks import (
    check_brief,
    check_guardian,
    check_reading,
    export_problems,
    extra_scenes,
    scene_problems,
)
from micerv.flow.files import Stage, Work
from micerv.memory import store
from micerv.reader import report
from micerv.work import OUTLINE_FILE, SOUL_FILE, TEXT_DIR, text_hash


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


def check_trial(work: Work) -> list[str]:
    """The trial proves the voice and the pull once; later edits belong to the full reading."""
    first = next(iter(work.planned()))
    if first not in work.scenes:
        return [f"{TEXT_DIR}/{first}.md does not exist"]
    current = text_hash({first: work.scenes[first]})
    standing = report.verdict_problems(work.root, current, trial=True)
    return standing if not standing else scene_problems(work, [first]) + standing


def check_draft(work: Work) -> list[str]:
    return store.problems(work) + scene_problems(work, list(work.planned())) + extra_scenes(work)


def check_delivery(work: Work) -> list[str]:
    return export_problems(work, export.content_hash(work.brief, work.scenes))


STORY_STAGES = (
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
