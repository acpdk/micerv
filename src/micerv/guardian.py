"""The guardian's verdict on the soul of a text, bound to the exact text it judged."""

from __future__ import annotations

from pathlib import Path

from micerv.design import is_filled, objects
from micerv.envelope import BadInput
from micerv.quotes import find
from micerv.work import STATE_DIR, create_record, records, text_hash

VERDICTS = f"{STATE_DIR}/verdicts"
MIN_STRONGEST = 3  # an accept shows the passages only this work could hold


def record(root: Path, scenes: dict[str, str], answer: dict) -> str:
    verdict = answer.get("verdict")
    problems = [] if verdict in ("accept", "fix") else ["'verdict' is 'accept' or 'fix'"]
    if not is_filled(answer.get("by")):
        problems.append("'by' names the judge")
    problems += _passage_problems("findings", answer, scenes, ("problem", "fix"))
    problems += _passage_problems("strongest", answer, scenes, ("why",))
    if verdict == "fix" and not objects(answer.get("findings")):
        problems.append("a 'fix' needs at least one finding")
    if verdict == "accept" and len(objects(answer.get("strongest"))) < MIN_STRONGEST:
        problems.append(f"an 'accept' quotes {MIN_STRONGEST} passages only this work could hold")
    if problems:
        raise BadInput("The verdict was not saved.", problems)
    return create_record(root / VERDICTS, "v",
                         {"format": 1, **answer, "text_hash": text_hash(scenes)})


def _passage_problems(name: str, answer: dict, scenes: dict[str, str],
                      fields: tuple[str, ...]) -> list[str]:
    passages = answer.get(name)
    if not isinstance(passages, list) or len(objects(passages)) != len(passages):
        return [f"'{name}' must be a list of objects (empty when there are none)"]
    problems = []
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
