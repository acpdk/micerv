"""Check what a reader hands in: every finding must quote the text it read."""

from __future__ import annotations

from micerv.design import is_filled, is_whole, list_problems, mapping
from micerv.quotes import MIN_QUOTE_CHARS, find

MAX_TENSION = 100
MAX_ITEMS = 200  # in one list of a note
CONFLICT_VERDICTS = ("error", "change", "same")
QUESTION_VERDICTS = ("forgotten", "deliberate")
NOTE_LISTS = ("facts", "opens", "closes", "contradictions", "foreign")
PLAIN_KEYS = ("scene", "tension", "keep_reading")
OBJECT_FIELDS = {"weakest": ("quote", "why"), "ending": ("earned", "why", "quote")}
LIST_FIELDS = {
    "facts": ("subject", "attribute", "value", "quote"), "opens": ("id", "question", "quote"),
    "closes": ("id", "quote"), "conflicts": ("id", "verdict", "why"),
    "open_questions": ("id", "verdict", "why"),
    "foreign": ("quote", "why", "native"),
    "contradictions": ("what", "scene", "quote", "scene_before", "quote_before"),
}
NO_QUOTE = f"is not in the text word for word (at least {MIN_QUOTE_CHARS} characters)"


def _quote_problem(where: str, quote: object, scene: str, scenes: dict[str, str]) -> list[str]:
    if scene not in scenes:
        return [f"{where}: there is no scene '{scene}' among those you have read"]
    return [] if find(quote, scenes[scene]) else [f"{where}: the quote {NO_QUOTE} in {scene}"]


def _list_problems(note: dict, names: tuple[str, ...]) -> list[str]:
    return list_problems(note, names) or [
        f"'{name}' holds at most {MAX_ITEMS} items" for name in names
        if len(note[name]) > MAX_ITEMS]


def tidy(note: dict) -> dict:
    """Only the keys asked for, with a number written as text where text goes ("value": 12)."""
    def item(value: object, fields: tuple[str, ...]) -> object:
        return {f: str(value[f]) if is_whole(value[f]) else value[f] for f in fields
                if f in value} if isinstance(value, dict) else value
    clean = {name: note[name] for name in PLAIN_KEYS if name in note}
    clean |= {name: item(note[name], fields) for name, fields in OBJECT_FIELDS.items()
              if name in note}
    return clean | {name: [item(i, fields) for i in note[name]]
                    if isinstance(note[name], list) else note[name]
                    for name, fields in LIST_FIELDS.items() if name in note}


def contradiction_problems(found: list[dict], scenes: dict[str, str]) -> list[str]:
    problems = []
    for index, item in enumerate(found, 1):
        where = f"contradiction {index}"
        if not is_filled(item.get("what")):
            problems.append(f"{where}: 'what' is empty")
        problems += _quote_problem(where, item.get("quote"), str(item.get("scene")), scenes)
        problems += _quote_problem(f"{where}, the earlier side", item.get("quote_before"),
                                   str(item.get("scene_before")), scenes)
    return problems


def scene_note_problems(note: dict, scene: str, read: dict[str, str],
                        open_questions: set[str], used_questions: set[str]) -> list[str]:
    """`read` holds the scenes up to and including this one."""
    if note.get("scene") != scene:
        return [f"this note is for '{note.get('scene')}'; the scene to note is '{scene}'"]
    problems = _list_problems(note, NOTE_LISTS)
    if problems:
        return problems
    for index, fact in enumerate(note["facts"], 1):
        where = f"fact {index}"
        problems += [f"{where}: '{f}' is empty" for f in ("subject", "attribute", "value")
                     if not is_filled(fact.get(f))]
        problems += _quote_problem(where, fact.get("quote"), scene, read)
    new: set[str] = set()
    for question in note["opens"]:
        question_id = str(question.get("id"))
        if not is_filled(question.get("id")) or question_id in used_questions | new:
            problems.append(f"question '{question_id}': give it a new id, a text")
        if not is_filled(question.get("question")):
            problems.append(f"question '{question_id}': 'question' is empty")
        problems += _quote_problem(f"question '{question_id}'", question.get("quote"), scene, read)
        new.add(question_id)
    for closed in note["closes"]:
        if not is_filled(closed.get("id")) or closed["id"] not in open_questions | new:
            problems.append(f"closes '{closed.get('id')}', which is not an open question")
        problems += _quote_problem(f"closes '{closed.get('id')}'", closed.get("quote"), scene, read)
    for index, passage in enumerate(note["foreign"], 1):
        problems += [f"foreign {index}: '{f}' is empty" for f in ("why", "native")
                     if not is_filled(passage.get(f))]
        problems += _quote_problem(f"foreign {index}", passage.get("quote"), scene, read)
    problems += contradiction_problems(note["contradictions"], read)
    return problems + _reaction_problems(note, scene, read)


def _reaction_problems(note: dict, scene: str, read: dict[str, str]) -> list[str]:
    problems = []
    tension = note.get("tension")
    if not is_whole(tension) or not 0 <= tension <= MAX_TENSION:
        problems.append(f"'tension' must be a whole number, 0 to {MAX_TENSION}")
    if not isinstance(note.get("keep_reading"), bool):
        problems.append("'keep_reading' must be true or false")
    weakest = mapping(note.get("weakest"))
    if not is_filled(weakest.get("why")):
        problems.append("'weakest' needs 'quote' and 'why'")
    return problems + _quote_problem("weakest", weakest.get("quote"), scene, read)


def final_note_problems(note: dict, scenes: dict[str, str], conflicts: set[str],
                        open_questions: set[str], trial: bool) -> list[str]:
    problems = _list_problems(note, ("conflicts", "open_questions", "contradictions"))
    if problems:
        return problems
    problems = _verdict_problems("conflict", note["conflicts"], conflicts, CONFLICT_VERDICTS)
    problems += contradiction_problems(note["contradictions"], scenes)
    if trial:
        return problems
    problems += _verdict_problems("open question", note["open_questions"], open_questions,
                                  QUESTION_VERDICTS)
    ending = mapping(note.get("ending"))
    if not isinstance(ending.get("earned"), bool) or not is_filled(ending.get("why")):
        problems.append("'ending' needs 'earned' (true or false), 'why' and 'quote'")
    return problems + _quote_problem("ending", ending.get("quote"), list(scenes)[-1], scenes)


def _verdict_problems(what: str, answers: list[dict], expected: set[str],
                      verdicts: tuple[str, ...]) -> list[str]:
    given = [a["id"] for a in answers if is_filled(a.get("id"))]
    problems = [f"{what} '{i}' has no verdict" for i in sorted(expected - set(given))]
    problems += [f"{what} '{i}' does not exist" for i in sorted(set(given) - expected)]
    if len(answers) != len(set(given)):
        problems.append(f"{what}: one verdict each")
    wrong = [a for a in answers if a.get("verdict") not in verdicts or not is_filled(a.get("why"))]
    return problems + [f"{what} '{a.get('id')}': 'verdict' is one of {', '.join(verdicts)}, with "
                       "'why'" for a in wrong]
