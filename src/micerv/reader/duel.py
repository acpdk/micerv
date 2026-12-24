"""Two versions face to face, judged blind in both orders."""

from __future__ import annotations

from pathlib import Path

from micerv.design import is_filled
from micerv.envelope import BadInput
from micerv.language import count_words
from micerv.quotes import find
from micerv.work import (
    STATE_DIR,
    create_record,
    read_object,
    read_scenes,
    read_text,
    record_path,
    write_object,
)

DUELS = f"{STATE_DIR}/duels"
ORDERS = (("a", "b"), ("b", "a"))
LONGER_WARNING = 1.2  # judges tend to prefer the longer text
TASK = (
    "Two versions of the same piece. Read both as a demanding reader and choose the one you "
    "would rather keep reading. Longer is not better. Answer with one JSON object: {better, "
    "quote, why}; better is 'one' or 'two', and quote is copied word for word from the version "
    "you chose, 12 characters or more (6 in Chinese, Japanese or Korean)."
)


def _version(path: Path) -> str:
    return "\n\n".join(read_scenes(path).values()) if path.is_dir() else read_text(path)


def start(root: Path, path_a: Path, path_b: Path) -> str:
    versions = {"a": _version(path_a), "b": _version(path_b)}
    if not all(v.strip() for v in versions.values()):
        raise BadInput("Both versions need text.")
    if versions["a"] == versions["b"]:
        raise BadInput("Both versions are the same text.")
    return create_record(root / DUELS, "d", {
        "format": 1, "names": {"a": str(path_a), "b": str(path_b)}, "versions": versions,
        "votes": []})


def load(root: Path, duel_id: str) -> dict:
    return read_object(record_path(root / DUELS, duel_id))


def next_step(root: Path, duel_id: str) -> dict:
    duel = load(root, duel_id)
    if len(duel["votes"]) == len(ORDERS):
        return {"step": "done"}
    first, second = ORDERS[len(duel["votes"])]
    return {"step": "vote", "task": TASK, "one": duel["versions"][first],
            "two": duel["versions"][second]}


def vote(root: Path, duel_id: str, answer: dict) -> str:
    duel = load(root, duel_id)
    if len(duel["votes"]) == len(ORDERS):
        raise BadInput(f"Duel {duel_id} is finished.")
    if answer.get("better") not in ("one", "two") or not is_filled(answer.get("why")):
        raise BadInput("The vote needs 'better' ('one' or 'two'), 'quote' and 'why'.")
    chosen = ORDERS[len(duel["votes"])][("one", "two").index(answer["better"])]
    if not find(answer.get("quote"), duel["versions"][chosen]):
        raise BadInput("The quote is not in the version you chose, word for word.")
    duel["votes"].append({"chosen": chosen, "quote": answer["quote"], "why": answer["why"]})
    write_object(record_path(root / DUELS, duel_id), duel)
    return next_step(root, duel_id)["step"]


def result(root: Path, duel_id: str) -> tuple[dict, list[str]]:
    """The winner (None when the order decided) and the warnings."""
    duel = load(root, duel_id)
    if len(duel["votes"]) < len(ORDERS):
        raise BadInput(f"Duel {duel_id} needs {len(ORDERS)} votes.")
    chosen = {v["chosen"] for v in duel["votes"]}
    winner = chosen.pop() if len(chosen) == 1 else None
    data = {"winner": duel["names"][winner] if winner else None, "votes": duel["votes"]}
    if winner:
        loser = "b" if winner == "a" else "a"
        words = {name: count_words(text) for name, text in duel["versions"].items()}
        if words[winner] > LONGER_WARNING * words[loser]:
            return data, [f"the winner is longer ({words[winner]} words against {words[loser]}), "
                          "which judges tend to favour; compare versions of similar length"]
    return data, []
