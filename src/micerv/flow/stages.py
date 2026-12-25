"""Which stage a work is in. The files on disk say it, not the model."""

from __future__ import annotations

from micerv.envelope import WRONG_SHAPE, BadInput
from micerv.flow.article import ARTICLE_STAGES
from micerv.flow.files import Stage, Work, load
from micerv.flow.story import STORY_STAGES

__all__ = ("ARTICLE_STAGES", "STORY_STAGES", "Stage", "Work", "evaluate", "is_past", "load",
           "stages_of")


def stages_of(work: Work) -> tuple[Stage, ...]:
    return ARTICLE_STAGES if work.is_article else STORY_STAGES


def evaluate(work: Work) -> tuple[Stage | None, list[str]]:
    """The first stage that fails and why; (None, []) when the work is finished."""
    for stage in stages_of(work):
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
    order = [s.id for s in stages_of(work)]
    return current is None or order.index(current.id) > order.index(stage_id)
