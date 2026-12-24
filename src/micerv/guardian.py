"""The guardian's verdict on the soul of a text, bound to the exact text it judged."""

from __future__ import annotations

from pathlib import Path

from micerv.design import is_filled, list_problems, objects
from micerv.envelope import BadInput
from micerv.quotes import find, overlap
from micerv.work import STATE_DIR, create_record, records, text_hash

VERDICTS = f"{STATE_DIR}/verdicts"
PASSAGE_FIELDS = ("scene", "quote", "problem", "fix", "why")
MAX_PASSAGES = 100
MIN_STRONGEST = 3  # an accept shows the passages only this work could hold


def record(root: Path, scenes: dict[str, str], answer: dict) -> str:
    verdict = answer.get("verdict")
    problems = [] if verdict in ("accept", "fix") else ["'verdict' is 'accept' or 'fix'"]
    if not is_filled(answer.get("by")):
        problems.append("'by' names the judge")
    problems += _passage_problems("findings", answer, scenes, ("problem", "fix"))
    problems += _passage_problems("strongest", answer, scenes, ("why",))
    if problems:
        raise BadInput("The verdict was not saved.", problems)
    if verdict == "fix" and not answer["findings"]:
        problems.append("a 'fix' needs at least one finding")
    if verdict == "accept" and _different(answer["strongest"], scenes) < MIN_STRONGEST:
        problems.append(f"an 'accept' quotes {MIN_STRONGEST} different passages that only this "
                        "work could hold")
    if problems:
        raise BadInput("The verdict was not saved.", problems)
    return create_record(root / VERDICTS, "v", {
        "format": 1, "verdict": verdict, "by": answer["by"],
        "findings": _known(answer["findings"]), "strongest": _known(answer["strongest"]),
        "text_hash": text_hash(scenes)})


def _known(passages: list[dict]) -> list[dict]:
    return [{name: p[name] for name in PASSAGE_FIELDS if name in p} for p in passages]


def _different(passages: list[dict], scenes: dict[str, str]) -> int:
    """How many passages share no text with the ones before."""
    kept: list[dict] = []
    for passage in passages:
        if not any(passage["scene"] == other["scene"] and
                   overlap(passage["quote"], other["quote"], scenes[passage["scene"]])
                   for other in kept):
            kept.append(passage)
    return len(kept)


def _passage_problems(name: str, answer: dict, scenes: dict[str, str],
                      fields: tuple[str, ...]) -> list[str]:
    problems = list_problems(answer, (name,))
    passages = objects(answer.get(name))
    if len(passages) > MAX_PASSAGES:
        problems.append(f"'{name}' holds at most {MAX_PASSAGES} passages")
    if problems:
        return problems
    for index, passage in enumerate(passages, 1):
        problems += [f"{name} {index}: '{f}' is empty" for f in fields
                     if not is_filled(passage.get(f))]
        if not find(passage.get("quote"), scenes.get(str(passage.get("scene")), "")):
            problems.append(f"{name} {index}: the quote is not in that scene word for word")
    return problems


def standing_problems(root: Path, scenes: dict[str, str]) -> list[str]:
    """A 'fix' stands until the text changes: asking again does not remove it."""
    current = [v for v in records(root / VERDICTS) if v["text_hash"] == text_hash(scenes)]
    if not current:
        return ["the guardian has not judged the text as it is now"]
    return [f"{v['id']}, {f['scene']}: {f['problem']} Fix: {f['fix']} (\"{f['quote']}\")"
            for v in current if v["verdict"] == "fix" for f in v["findings"]]
