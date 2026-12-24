"""The memory of a work on disk: a note for each scene, tied to the exact text it read."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from typing import TYPE_CHECKING

from micerv.design import mapping, objects
from micerv.envelope import BadInput
from micerv.memory import consistency
from micerv.memory.notes import evidence_problems, note_problems, tidy
from micerv.quotes import normalise
from micerv.work import STATE_DIR, read_object, text_hash, write_object

if TYPE_CHECKING:
    from micerv.flow.stages import Work

MEMORY = f"{STATE_DIR}/memory"
TASK = """\
Write down what this scene makes true, as one JSON object with exactly these keys. Record what
the text says, never what you suppose. Every 'quote' is copied word for word from the scene (12
characters or more). Names, values and summaries go in the language of the work.

- "scene": the id given here.
- "summary": what happens and what changes, in one or two sentences.
- "where": the building, vehicle or open place where most of it happens, not the room, written
  the same way every time.
- "present": the people and animals who are there and alive. Not who is remembered, seen in a
  photograph or on the telephone, nor a body.
- "when": {"day", "from", "to", "weekday", "quote"}, or null when the text does not let you know
  the day. "day" is a date ("1987", "1987-03", "1987-03-14") or, in a story without dates, the
  number of the day counted from the first scene ("1", "2"). Date what is told, not the moment it
  is told from: a scene of memories has the day remembered. Work it out from what the text says
  ("the next morning") and from "days", the days of the other scenes: one that goes on from a
  dated scene has its day too, and the quote is what shows it goes on. Leave out "from", "to"
  (hours like "09:30") and "weekday" ("monday") unless the text says them.
- "facts": [{"subject", "attribute", "value", "quote"}]. Everything a later scene could
  contradict: ages, dates, kinship, names, jobs, bodies (which hand, which leg), objects and who
  has them, amounts, distances, where a place is, habits, what someone has never done. Not what
  passes by itself: the weather, a mood, where someone is standing. "subject" is a known one,
  spelt as given. Use the "attribute" that the subject already has for that matter, and the same
  "value" when it has not changed. An attribute holds one value: with two brothers, write
  "brother Luis" and "brother Pedro". For an object that somebody carries, also write where it
  comes from the first time it is seen, if the text says it. Three attributes are calculated
  with, so write them like this: "age" (a whole number, only when the text gives it exactly, not
  "about forty"), "born" and "died" (a date). Add "on" (a date) when the fact is about another time than the scene ("in
  1960 she was 12"). Add "change" (how the story tells it) only when a value is different from
  the one known because time or something in the story changed it, also when this scene happens
  earlier and it was different then. If the text just contradicts itself, write both values and
  no "change": finding that is your job. What a character lies about or gets wrong is not a
  fact.
- "new_subjects": people, places and things of this scene that are not known yet and matter
  later.
- "learns": [{"who", "what", "quote"}], for each person who finds out here one of the secrets
  given, or of whom the text tells here that they had found it out off the page. "what" is its id.
- "acts_on": [{"who", "what", "quote"}], for each person who says or does here something that
  only someone who knows that secret would.
- "opens" and "closes": [{"id", "quote"}]: where the text makes the reader ask, and where it
  answers, each planned question given here.
- "missing": [{"id", "why"}] for a planned question that the text does not open or close."""


@dataclass(frozen=True)
class Memory:
    """`notes` are the ones that match the text, in the order of reading."""
    notes: list[dict]
    unread: list[str]


def load(root: Path, scenes: dict[str, str]) -> Memory:
    notes, unread = [], []
    for scene_id, text in scenes.items():
        note = _read_note(root / MEMORY / f"{scene_id}.json", scene_id, text)
        if note:
            notes.append(note)
        else:
            unread.append(scene_id)
    return Memory(notes, unread)


def _read_note(path: Path, scene_id: str, text: str) -> dict | None:
    """None when it is missing, old or damaged: the archivist then writes it again."""
    try:
        record = read_object(path)
    except BadInput:
        return None
    if record.get("text_hash") != text_hash({scene_id: text}):
        return None
    note = tidy(mapping(record.get("note")))
    return None if note["scene"] != scene_id or evidence_problems(note, text) else note


def problems(work: Work) -> list[str]:
    memory = load(work.root, work.scenes)
    return [f"{scene_id}: not in the memory of the work as it is now; a micerv-archivist reads it "
            "(`micerv memory next`)" for scene_id in memory.unread] \
        + consistency.problems(memory.notes, work.outline)


def _subjects(notes: list[dict], soul: dict) -> list[str]:
    names = [str(c.get("name")) for c in objects(soul.get("characters"))]
    names += [name for note in notes for name in note["new_subjects"]]
    return list({normalise(name): name for name in reversed(names)}.values())[::-1]


def _row(outline: dict, scene_id: str) -> dict:
    return next((r for r in objects(outline.get("scenes")) if str(r.get("id")) == scene_id), {})


def _known_now(notes: list[dict]) -> list[dict]:
    """The last value read of each fact, with the scene that says it."""
    last = {consistency.key(fact): fact for fact in consistency.facts(notes)}
    return [{k: fact[k] for k in ("subject", "attribute", "value", "on", "scene") if k in fact}
            for fact in last.values()]


def next_step(work: Work, again: str | None = None) -> dict:
    """The scene to read, `again` or the first whose note is missing or old, with what is known."""
    memory, outline = load(work.root, work.scenes), work.outline
    if again and again not in work.scenes:
        raise BadInput(f"There is no scene {again!r} in the text.")
    if not again and not memory.unread:
        return {"step": "done"}
    scene_id = again or memory.unread[0]
    others = [n for n in memory.notes if n["scene"] != scene_id]
    row = _row(outline, scene_id)
    opens, closes = consistency.planned_questions(row)
    asked = {str(q.get("id")): q.get("question") for r in objects(outline.get("scenes"))
             for q in objects(r.get("opens"))}
    return {"step": "scene", "task": TASK, "scene": scene_id,
            "known_subjects": _subjects(others, work.soul),
            "known_facts": _known_now(others),
            "days": {n["scene"]: n["when"]["day"] for n in others if n["when"]},
            "secrets": [{"id": s.get("id"), "truth": s.get("truth")}
                        for s in objects(outline.get("secrets"))],
            "planned_opens": {i: asked.get(i) for i in sorted(opens)},
            "planned_closes": {i: asked.get(i) for i in sorted(closes)},
            "text": work.scenes[scene_id]}


def add_note(work: Work, raw: dict) -> list[str]:
    """Save the note of the first scene that lacks one and return the contradictions that stand."""
    memory, outline, note = load(work.root, work.scenes), work.outline, tidy(raw)
    scene_id = note["scene"]
    if not isinstance(scene_id, str) or scene_id not in work.scenes:
        raise BadInput(f"There is no scene {scene_id!r} in the text.")
    others = [n for n in memory.notes if n["scene"] != scene_id]
    opens, closes = consistency.planned_questions(_row(outline, scene_id))
    known = {"subjects": {normalise(name) for name in _subjects(others, work.soul)},
             "secrets": {str(s.get("id")) for s in objects(outline.get("secrets"))},
             "opens": opens, "closes": closes}
    expected = memory.unread[0] if scene_id in memory.unread else scene_id
    text = work.scenes[scene_id]
    if found := note_problems(note, expected, text, known):
        raise BadInput("The note was not saved. Fix it and send it again.", found)
    write_object(work.root / MEMORY / f"{scene_id}.json",
                 {"format": 1, "text_hash": text_hash({scene_id: text}), "note": note})
    return consistency.problems(load(work.root, work.scenes).notes, outline)


def about(work: Work, name: str) -> list[dict]:
    """Everything the text says of one subject, in the order of reading."""
    wanted = normalise(name)
    return [fact for fact in consistency.facts(load(work.root, work.scenes).notes)
            if normalise(fact["subject"]) == wanted]


def briefing(work: Work, scene_id: str) -> dict:
    """What the writer of a scene must not contradict, without reading the whole text again."""
    memory, outline = load(work.root, work.scenes), work.outline
    row = _row(outline, scene_id)
    if not row:
        raise BadInput(f"The outline has no scene {scene_id!r}.")
    planned = [str(r.get("id")) for r in objects(outline.get("scenes"))]
    before = set(planned[:planned.index(scene_id)])
    if late := [i for i in memory.unread if i in before]:
        raise BadInput(f"The memory does not hold {late[0]} as it is now: a micerv-archivist reads "
                       "it first (`micerv memory next`).")
    notes = [n for n in memory.notes if n["scene"] in before]
    who = {normalise(name) for name in row.get("who") or ()}
    questions = {str(q.get("id")): q.get("question") for r in objects(outline.get("scenes"))
                 if str(r.get("id")) in before for q in objects(r.get("opens"))}
    closed = {item["id"] for note in notes for item in note["closes"]}
    subjects = _subjects(notes, work.soul)
    return {"scene": row,
            "story_so_far": [{k: n[k] for k in ("scene", "when", "where", "present", "summary")}
                             for n in notes],
            "facts": [f for f in _known_now(notes) if normalise(f["subject"]) in who],
            "nothing_known_about": [name for name in row.get("who") or ()
                                    if normalise(name) not in set(map(normalise, subjects))],
            "other_subjects": [s for s in subjects if normalise(s) not in who],
            "open_questions": {i: q for i, q in questions.items() if i not in closed},
            "secrets": _secrets(notes, outline)}


def _secrets(notes: list[dict], outline: dict) -> list[dict]:
    learnt = [item for note in notes for item in note["learns"]]
    return [{"id": s.get("id"), "truth": s.get("truth"), "known_by":
             [*(s.get("known_by") or ()), *(i["who"] for i in learnt if i["what"] == s.get("id"))]}
            for s in objects(mapping(outline).get("secrets"))]
