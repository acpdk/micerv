"""One reading: scene by scene, in order, with no access to the plan, bound to the exact text."""

from __future__ import annotations

from datetime import UTC, datetime
from pathlib import Path

from micerv.design import HEADLINE, headline
from micerv.envelope import BadInput
from micerv.language import tag_problem
from micerv.reader import ledger
from micerv.reader.notes import final_note_problems, scene_note_problems, tidy
from micerv.work import (
    STATE_DIR,
    WORK_FILE,
    create_record,
    read_object,
    read_scenes,
    record_path,
    text_hash,
    write_object,
)

READINGS = f"{STATE_DIR}/readings"
MAX_SCENES = 200
UNKNOWN_LANGUAGE = "the one of the text"

SCENE_TASK = (
    "You are a demanding reader, not the author. You know nothing but this scene and your own "
    "notes. Read it and answer with one JSON object with these keys. "
    "scene: the scene id. "
    "facts: every checkable fact the scene states (names, ages, dates, hours, places, objects "
    "and who has them, injuries, weather, what each person knows, family ties), as {subject, "
    "attribute, value, quote}; when a fact is about something in your notes, reuse exactly the "
    "same subject and attribute words. "
    "opens: questions the scene makes you want answered, as {id, question, quote}, with a short "
    "new id. closes: questions of your notes it answers, as {id, quote}. "
    "contradictions: places where the scene cannot be true together with something you read "
    "before, as {what, scene, quote, scene_before, quote_before}; a lie, a change the story "
    "tells or a mystery is not one. "
    "foreign: passages that a native writer of `language`, from that place, would not write: an "
    "expression copied from another language, an idiom nobody says, slang of another place, age or "
    "class, the wrong form of address, speech marked as in another language; as {quote, why, "
    "native}, where native is how it is said there. The slang and dialect of that place are "
    "right, and so is a character who comes from elsewhere. "
    "tension: 0 to 100, how much you need to know what comes next. keep_reading: true or false, "
    "honestly. weakest: {quote, why}, the weakest passage. "
    "Copy every quote word for word from the text, 12 characters or more (6 in Chinese, "
    "Japanese or Korean). Use [] for none."
)
ARTICLE_TASK = (
    "You read this article because its headline caught you, and you owe it nothing. `reader` says "
    "who you are. You know nothing but this section and your own notes. Read it and answer with "
    "one JSON object with these keys. "
    "scene: the section id. "
    "facts: every checkable fact the section states (numbers, dates, names, posts, places, who "
    "said or did what), as {subject, attribute, value, quote}; when a fact is about something in "
    "your notes, reuse exactly the same subject and attribute words. "
    "opens: what you now want to know or did not understand, as {id, question, quote}, with a "
    "short new id: also a word nobody has explained to you, a number with nothing to compare it "
    "with, a person who appears without saying who they are, a claim that asks for a 'who says "
    "so'. closes: questions of your notes it answers, as {id, quote}. "
    "contradictions: places where the section cannot be true together with something you read "
    "before, as {what, scene, quote, scene_before, quote_before}. "
    "foreign: passages that an editor from the place of `language` would send back: an expression "
    "copied from another language, a phrase that nobody there would write or that fits any "
    "article, a sentence that has to be read twice; as {quote, why, native}, where native is how "
    "it would be said there. That you would have put it another way is not enough. "
    "tension: 0 to 100, how much you want to go on. keep_reading: true or false, honestly. "
    "weakest: {quote, why}, the weakest passage. "
    "Copy every quote word for word from the text, 12 characters or more (6 in Chinese, "
    "Japanese or Korean). Use [] for none."
)
FINAL_TASK = (
    "You have finished reading. Answer with one JSON object with these keys. "
    "conflicts: one {id, verdict, why} for each conflict listed: 'error' when both cannot be "
    "true, 'change' when the story tells the change, 'same' when both say the same thing. "
    "open_questions: one {id, verdict, why} for each question listed: 'forgotten' when the "
    "text drops it, 'deliberate' when it is left open with intent. "
    "contradictions: any others you see now with the whole text in mind, as {what, scene, "
    "quote, scene_before, quote_before}. "
    "ending: {earned, why, quote}: earned is true when the ending follows from what came "
    "before and you did not see it coming word for word; quote the last scene. "
    "Copy every quote word for word. Use [] for none."
)
ARTICLE_ENDING = (
    " This is an article: 'forgotten' is a question that its headline or its text promised to "
    "answer, or something without which its reader cannot follow it. One that only goes further is "
    "'deliberate', and so is one that the article says nobody can answer yet. earned is "
    "true when the article gave what its headline and first lines promised, no less and no more."
)


def start(root: Path, text_dir: Path, reader: str, trial: bool,
          language: str | None = None, variety: str | None = None,
          article: dict | None = None) -> dict:
    """`variety` says the place, the years and the people of the text, which slang depends on.

    `article` is {"for": its audience, "headline": the words that brought the reader}.
    """
    if language and (problem := tag_problem(language)):
        raise BadInput(problem)
    scenes = read_scenes(text_dir)
    if trial:
        scenes = dict(list(scenes.items())[:1])
    if not scenes:
        raise BadInput(f"There are no scenes in {text_dir}.")
    if len(scenes) > MAX_SCENES:
        raise BadInput(f"A reading holds at most {MAX_SCENES} scenes; this text has {len(scenes)}.")
    resolved = text_dir.resolve()
    inside = resolved.is_relative_to(root.resolve())
    session = {"format": 1, "reader": reader, "trial": trial,
               "language": f"{language}: {variety}" if language and variety
               else language or UNKNOWN_LANGUAGE,
               "article": article,
               "started": datetime.now(UTC).isoformat(timespec="seconds"),
               "text": resolved.relative_to(root.resolve()).as_posix() if inside
               else str(resolved),
               "scenes": list(scenes), "notes": [], "final": None,
               "text_hash": _text_hash(article["headline"] if article else None, scenes)}
    return {"id": create_record(root / READINGS, "r", session), "scenes": list(scenes)}


def _text_hash(headline: str | None, scenes: dict[str, str]) -> str:
    return text_hash(scenes if headline is None else {HEADLINE: headline} | scenes)


def is_current(root: Path, session: dict) -> bool:
    now = headline(read_object(root / WORK_FILE)) if session.get("article") else None
    return _text_hash(now, current_scenes(root, session)) == session["text_hash"]


def load(root: Path, session_id: str) -> dict:
    return read_object(record_path(root / READINGS, session_id))


def current_scenes(root: Path, session: dict) -> dict[str, str]:
    """The text of the session's scenes as it is now."""
    scenes = read_scenes(root / session["text"])
    return {i: text for i, text in scenes.items() if i in session["scenes"]} \
        if session["trial"] else scenes


def unchanged_scenes(root: Path, session: dict) -> dict[str, str]:
    scenes = current_scenes(root, session)
    if not is_current(root, session):
        raise BadInput(f"The text changed after reading {session['id']} started. Start a new one.")
    return scenes


def next_step(root: Path, session_id: str) -> dict:
    session = load(root, session_id)
    scenes, notes = unchanged_scenes(root, session), session["notes"]
    if session["final"] is not None:
        return {"step": "done"}
    if len(notes) < len(session["scenes"]):
        scene = session["scenes"][len(notes)]
        article = session.get("article")
        return {"step": "scene", "task": ARTICLE_TASK if article else SCENE_TASK,
                **({"reader": article["for"], "headline": article["headline"]} if article else {}),
                "language": session.get("language", UNKNOWN_LANGUAGE),
                "scene": scene,
                "notes_so_far": {"facts": ledger.facts(notes),
                                 "open_questions": list(ledger.open_questions(notes).values())},
                "text": scenes[scene]}
    questions = [] if session["trial"] else list(ledger.open_questions(notes).values())
    return {"step": "final",
            "task": FINAL_TASK + (ARTICLE_ENDING if session.get("article") else ""),
            "conflicts": ledger.conflicts(notes),
            "open_questions": questions, "facts": ledger.facts(notes),
            "last_scene": scenes[session["scenes"][-1]]}


def add_note(root: Path, session_id: str, note: dict) -> str:
    """Save the note of the current step and return the step that follows."""
    session, note = load(root, session_id), tidy(note)
    scenes, notes = unchanged_scenes(root, session), session["notes"]
    if session["final"] is not None:
        raise BadInput(f"Reading {session_id} is finished.")
    pending = ledger.open_questions(notes)
    if len(notes) < len(session["scenes"]):
        scene = session["scenes"][len(notes)]
        read = {i: scenes[i] for i in session["scenes"][:len(notes) + 1]}
        problems = scene_note_problems(note, scene, read, set(pending),
                                       ledger.used_questions(notes))
        notes.append(note)
    else:
        conflicts = {c["id"] for c in ledger.conflicts(notes)}
        problems = final_note_problems(note, scenes, conflicts, set(pending), session["trial"])
        session["final"] = note
    if problems:
        raise BadInput("The note was not saved. Fix it and send it again.", problems)
    write_object(record_path(root / READINGS, session_id), session)
    return next_step(root, session_id)["step"]
