"""Contradictions that a program finds in the notes of every scene, whatever a model thinks.

A flashback is read late and happens early, so facts and secrets follow the time of the story when
every scene has a day, and the order of reading when one does not.
"""

from __future__ import annotations

from itertools import combinations

from micerv.design import mapping, objects
from micerv.memory import moments
from micerv.memory.notes import AGE, BORN, DIED
from micerv.quotes import normalise


def problems(notes: list[dict], outline: dict) -> list[str]:
    """`notes` come in the order of reading."""
    mixed = _mixed_calendars(notes)
    if mixed:
        return mixed
    told = story_order(notes)
    return (_unplanned(notes, outline) + _changed_facts(told) + _ages(notes) + _weekdays(notes)
            + _two_places(notes) + _after_death(notes) + _known_too_soon(told, outline))


def story_order(notes: list[dict]) -> list[dict]:
    """By day, and by hour within a day whose scenes all have one."""
    if not all(note["when"] for note in notes):
        return notes
    timed = {day: all("from" in n["when"] for n in notes if n["when"]["day"] == day)
             for day in {n["when"]["day"] for n in notes}}
    return sorted(notes, key=lambda n: (moments.order(n["when"]["day"]), n["when"]["from"]
                                        if timed[n["when"]["day"]] else ""))


def facts(notes: list[dict]) -> list[dict]:
    return [{**fact, "scene": note["scene"], "day": (note["when"] or {}).get("day")}
            for note in notes for fact in note["facts"]]


def key(fact: dict) -> tuple[str, str, str]:
    return normalise(fact["subject"]), normalise(fact["attribute"]), fact.get("on", "")


def _mixed_calendars(notes: list[dict]) -> list[str]:
    days = {n["scene"]: n["when"]["day"] for n in notes if n["when"]}
    dated = [s for s, day in days.items() if moments.is_dated(day)]
    numbered = [s for s in days if s not in dated]
    return [f"{numbered[0]}: its day is a number and the one of {dated[0]} is a date; have the "
            "archivist use the same for all"] if dated and numbered else []


def _unplanned(notes: list[dict], outline: dict) -> list[str]:
    rows = {str(row.get("id")): row for row in objects(outline.get("scenes"))}
    found = []
    for note in notes:
        found += [f"{note['scene']}: the text lacks the planned question '{item['id']}': "
                  f"{item['why']}" for item in note["missing"]]
        opens, closes = planned_questions(rows.get(note["scene"], {}))
        given = {i["id"] for name in ("opens", "closes", "missing") for i in note[name]}
        found += [f"{note['scene']}: the outline now plans '{i}' here; have the archivist read it "
                  "again" for i in sorted((opens | closes) - given)]
    return found


def planned_questions(row: dict) -> tuple[set[str], set[str]]:
    closes = row.get("closes")
    return ({str(q.get("id")) for q in objects(row.get("opens"))},
            set(map(str, closes)) if isinstance(closes, list) else set())


def _side(fact: dict) -> str:
    return f"{fact['scene']} says {fact['value']}, \"{fact['quote']}\""


def _changed_facts(notes: list[dict]) -> list[str]:
    """The same thing with another value, and no word of how it changed."""
    last: dict[tuple[str, str, str], dict] = {}
    found = []
    for fact in facts(notes):
        before = last.get(key(fact))
        aged = normalise(fact["attribute"]) == AGE and moments_of(fact) and before \
            and moments_of(before)
        if before and not aged and "change" not in fact and \
                normalise(before["value"]) != normalise(fact["value"]):
            found.append(f"{fact['subject']}, {fact['attribute']}: {_side(before)}; "
                         f"{_side(fact)}. Fix the text, or note how the story tells the change")
        last[key(fact)] = fact
    return found


def moments_of(fact: dict) -> str | None:
    """The date a fact is about, when the calendar is known."""
    day = fact.get("on") or fact["day"]
    return day if day and moments.is_dated(day) else None


def _ages(notes: list[dict]) -> list[str]:
    """Ages and births must leave at least one possible birthday."""
    births: dict[str, list[tuple[dict, moments.Span]]] = {}
    for fact in facts(notes):
        attribute, day = normalise(fact["attribute"]), moments_of(fact)
        if attribute == BORN:
            born = moments.births_by_date(fact["value"])
        elif attribute == AGE and day:
            born = moments.births_by_age(int(fact["value"]), day)
        else:
            continue
        births.setdefault(normalise(fact["subject"]), []).append((fact, born))
    return [f"{a['subject']}: the years do not add up. {_side(a)} ({_about(a)}); {_side(b)} "
            f"({_about(b)})" for known in births.values()
            for (a, one), (b, other) in combinations(known, 2)
            if not moments.can_be_both(one, other)
            and not normalise(a["attribute"]) == normalise(b["attribute"]) == BORN]


def _about(fact: dict) -> str:
    attribute = normalise(fact["attribute"])
    return attribute if attribute == BORN else f"{attribute} on {moments_of(fact)}"


def _weekdays(notes: list[dict]) -> list[str]:
    found = []
    for note in notes:
        when = note["when"] or {}
        real = moments.weekday(when["day"]) if "weekday" in when else None
        if real and real != when["weekday"]:
            found.append(f"{note['scene']}: {when['day']} was a {real}, not a {when['weekday']}: "
                         f"\"{when['quote']}\"")
    return found


def _two_places(notes: list[dict]) -> list[str]:
    timed = [n for n in notes if n["when"] and {"from", "to"} <= n["when"].keys()]
    found = []
    for a, b in combinations(timed, 2):
        one, other = a["when"], b["when"]
        together = one["day"] == other["day"] and one["from"] < other["to"] \
            and other["from"] < one["to"]
        if together and normalise(a["where"]) != normalise(b["where"]):
            both = {normalise(p) for p in a["present"]} & {normalise(p) for p in b["present"]}
            found += [f"{name} is in two places on {one['day']}: {a['scene']} ({a['where']}, "
                      f"{one['from']} to {one['to']}) and {b['scene']} ({b['where']}, "
                      f"{other['from']} to {other['to']})" for name in b["present"]
                      if normalise(name) in both]
    return found


def _after_death(notes: list[dict]) -> list[str]:
    deaths = {normalise(f["subject"]): f for f in facts(notes)
              if normalise(f["attribute"]) == DIED}
    found = []
    for note in notes:
        for name in note["present"] if note["when"] else ():
            death = deaths.get(normalise(name))
            if death and _is_after(note["when"]["day"], death["value"]):
                found.append(f"{note['scene']}: {name} is there on {note['when']['day']} and "
                             f"{_side(death)}")
    return found


def _is_after(day: str, death: str) -> bool:
    if moments.is_dated(day) != moments.is_dated(death):
        return False
    last = moments.span(death)
    return moments.order(day) > (last[1] if last else moments.order(death))


def _known_too_soon(notes: list[dict], outline: dict) -> list[str]:
    """Nobody acts on what they have not learnt yet."""
    knows = secrets_known(outline)
    found = []
    for note in notes:
        for learnt in note["learns"]:
            knows.setdefault(learnt["what"], set()).add(normalise(learnt["who"]))
        found += [f"{note['scene']}: {act['who']} acts on '{act['what']}' and no scene before "
                  f"says how they know it: \"{act['quote']}\"" for act in note["acts_on"]
                  if normalise(act["who"]) not in knows.get(act["what"], set())]
    return found


def secrets_known(outline: dict) -> dict[str, set[str]]:
    """Who knows each secret before the first scene."""
    return {str(s.get("id")): {normalise(str(n)) for n in s.get("known_by") or ()}
            for s in objects(mapping(outline).get("secrets"))}
