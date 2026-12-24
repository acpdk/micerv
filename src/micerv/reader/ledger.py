"""What a reader knows so far, rebuilt from its notes: facts, open questions and conflicts."""

from __future__ import annotations

from micerv.quotes import normalise


def facts(notes: list[dict]) -> list[dict]:
    return [{**fact, "scene": note["scene"]} for note in notes for fact in note["facts"]]


def open_questions(notes: list[dict]) -> dict[str, dict]:
    pending: dict[str, dict] = {}
    for note in notes:
        for question in note["opens"]:
            pending[question["id"]] = {**question, "scene": note["scene"]}
        for closed in note["closes"]:
            pending.pop(closed["id"], None)
    return pending


def used_questions(notes: list[dict]) -> set[str]:
    return {question["id"] for note in notes for question in note["opens"]}


def conflicts(notes: list[dict]) -> list[dict]:
    """The same subject and attribute with another value than the last one read.

    This finds what the reader wrote down and did not notice. Many are changes the story tells,
    so the reader judges each one at the end.
    """
    last: dict[tuple[str, str], dict] = {}
    found = []
    for fact in facts(notes):
        key = (normalise(fact["subject"]), normalise(fact["attribute"]))
        before = last.get(key)
        if before and normalise(before["value"]) != normalise(fact["value"]):
            found.append({"id": f"c{len(found) + 1}", "before": before, "now": fact})
        last[key] = fact
    return found
