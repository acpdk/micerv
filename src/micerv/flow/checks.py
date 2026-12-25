"""Checks that every kind of work shares."""

from __future__ import annotations

from micerv import design, export, guardian, prose
from micerv.article.sentences import plain
from micerv.flow.files import Work
from micerv.language import count_words
from micerv.reader import report
from micerv.work import TEXT_DIR, read_object, text_hash

SCENE_WORDS_TOLERANCE = 0.3
MAX_TIMES_PLANNED = 3  # a longer scene is not searched for phrases: it could stall a hook


def check_brief(work: Work) -> list[str]:
    return design.check_brief(work.brief)


def scene_problems(work: Work, scene_ids: list[str]) -> list[str]:
    counted = {i: plain(t) for i, t in work.scenes.items()} if work.is_article else work.scenes
    problems, searched = [], {}
    for scene_id in scene_ids:
        if scene_id not in work.scenes:
            problems.append(f"{TEXT_DIR}/{scene_id}.md does not exist")
            continue
        planned, words = work.planned()[scene_id], count_words(counted[scene_id])
        if abs(words - planned) > SCENE_WORDS_TOLERANCE * planned:
            problems.append(f"{scene_id}: {words} words; the plan says {planned}, give or take "
                            f"{SCENE_WORDS_TOLERANCE:.0%}")
        if words <= MAX_TIMES_PLANNED * planned:
            searched[scene_id] = work.scenes[scene_id]
    return problems + prose.phrase_problems(searched, work.brief["language"], work.style)


def extra_scenes(work: Work) -> list[str]:
    planned = work.planned()
    return [f"{TEXT_DIR}/{i}.md is not in the plan" for i in work.scenes if i not in planned]


def check_reading(work: Work) -> list[str]:
    return report.verdict_problems(work.root, text_hash(work.judged), trial=False)


def check_guardian(work: Work) -> list[str]:
    return guardian.standing_problems(work.root, work.judged)


def export_problems(work: Work, content: str) -> list[str]:
    """`content` is the hash of what the files should hold now."""
    path = work.root / export.EXPORT_RECORD
    if not path.is_file():
        return ["the finished text has not been exported"]
    saved = read_object(path)
    if saved["content"] != content:
        return ["the text, its title or its author changed after the export"]
    return [f"{name} does not exist" for name in saved["files"] if not (work.root / name).is_file()]
