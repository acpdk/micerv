"""Turn a finished reading into problems the writer can fix, and readings into one verdict."""

from __future__ import annotations

from pathlib import Path

from micerv.envelope import BadInput
from micerv.quotes import normalise
from micerv.reader import ledger, session
from micerv.work import TEXT_DIR, records, text_hash

FLAT_SCENES = 3  # scenes in a row
FLAT_SPREAD = 10  # a smaller gap between two tension scores is noise (arXiv 2611.00469)
FLAT_BELOW = 50  # a stretch that stays tense is not flat


def contradictions(reading: dict) -> list[dict]:
    """The reader's own, plus the conflicts between its notes that it judged errors."""
    found = [c for note in reading["notes"] for c in note["contradictions"]]
    final = reading["final"] or {"contradictions": [], "conflicts": []}
    found += final["contradictions"]
    errors = {c["id"]: c["why"] for c in final["conflicts"] if c["verdict"] == "error"}
    found += [{"what": errors[c["id"]], "scene": c["now"]["scene"], "quote": c["now"]["quote"],
               "scene_before": c["before"]["scene"], "quote_before": c["before"]["quote"]}
              for c in ledger.conflicts(reading["notes"]) if c["id"] in errors]
    unique: list[dict] = []
    for item in found:
        if not any(_is_same(item, other) for other in unique):
            unique.append(item)
    return unique


def _is_same(a: dict, b: dict) -> bool:
    """Same two scenes, and on each side one quote holds the other."""
    def holds(name: str) -> bool:
        first, second = normalise(a[name]), normalise(b[name])
        return first in second or second in first
    return (a["scene"], a["scene_before"]) == (b["scene"], b["scene_before"]) \
        and holds("quote") and holds("quote_before")


def forgotten_questions(reading: dict) -> list[dict]:
    pending = ledger.open_questions(reading["notes"])
    return [{**pending[q["id"]], "why": q["why"]}
            for q in (reading["final"] or {}).get("open_questions", [])
            if q["verdict"] == "forgotten" and q["id"] in pending]


def foreign_passages(reading: dict) -> list[dict]:
    """What nobody from there would write."""
    return [{**passage, "scene": note["scene"]} for note in reading["notes"]
            for passage in note.get("foreign", [])]


def flat_stretches(notes: list[dict]) -> list[str]:
    """The scene where each flat stretch ends."""
    ends = []
    for index in range(FLAT_SCENES, len(notes) + 1):
        window = [n["tension"] for n in notes[index - FLAT_SCENES:index]]
        if max(window) - min(window) < FLAT_SPREAD and max(window) < FLAT_BELOW:
            ends.append(notes[index - 1]["scene"])
    return ends


def problems(reading: dict) -> list[str]:
    if reading["final"] is None:
        raise BadInput(f"Reading {reading['id']} is not finished.")
    notes = reading["notes"]
    found = [f"{c['scene']}: contradiction, {c['what']} Here: \"{c['quote']}\". Before, in "
             f"{c['scene_before']}: \"{c['quote_before']}\"." for c in contradictions(reading)]
    found += [f"{p['scene']}: not said like this there, \"{p['quote']}\" ({p['why']}). There: "
              f"{p['native']}" for p in foreign_passages(reading)]
    # After the last scene of the whole text there is nothing left to go on to.
    found += [f"{n['scene']}: the reader would stop here. Weakest: \"{n['weakest']['quote']}\" "
              f"({n['weakest']['why']})" for n in (notes if reading["trial"] else notes[:-1])
              if not n["keep_reading"]]
    if not notes[0]["opens"]:
        found.append(f"{notes[0]['scene']}: the first scene made the reader ask nothing")
    if reading["trial"]:
        return found
    found += [f"{q['scene']}: the text forgets the question '{q['question']}' ({q['why']})"
              for q in forgotten_questions(reading)]
    found += [f"{scene}: tension is flat for {FLAT_SCENES} scenes" for scene in
              flat_stretches(notes)]
    ending = reading["final"]["ending"]
    return found if ending["earned"] else [*found, f"the ending is not earned: {ending['why']}"]


def summary(root: Path, reading: dict) -> dict:
    current = text_hash(session.current_scenes(root, reading)) == reading["text_hash"]
    return {"reading": reading["id"], "reader": reading["reader"], "trial": reading["trial"],
            "current_text": current,
            "tension": {n["scene"]: n["tension"] for n in reading["notes"]},
            "weakest": [{"scene": n["scene"], **n["weakest"]} for n in reading["notes"]]}


def verdict_problems(root: Path, current_hash: str, trial: bool) -> list[str]:
    """Problems that stand after every finished reading of the work's own text.

    Clean readings must outnumber the ones with problems, so neither one false alarm nor one
    lucky reading decides. A trial that passed once, with any version of the scene, stays passed.
    """
    readings = [r for r in records(root / session.READINGS)
                if r["trial"] is trial and r["final"] is not None and r["text"] == TEXT_DIR]
    versions: dict[str, list[dict]] = {}
    for reading in readings:
        versions.setdefault(reading["text_hash"], []).append(reading)
    if trial and any(not _majority(same_text) for same_text in versions.values()):
        return []
    if current_hash not in versions:
        return ["no fresh reader has finished " + ("the trial scene" if trial else "the text")
                + " as it is now"]
    return _majority(versions[current_hash])


def _majority(readings: list[dict]) -> list[str]:
    """Empty when the clean readings are more than the others."""
    failed = [(r["id"], p) for r in readings if (p := problems(r))]
    if len(readings) - len(failed) > len(failed):
        return []
    return [f"{reading_id}, {problem}" for reading_id, found in failed for problem in found]
