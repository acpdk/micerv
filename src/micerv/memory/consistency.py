"""Contradictions that a program finds in the notes of every scene, whatever a model thinks.

A flashback is read late and happens early, so facts and secrets follow the time of the story, as
far as the days of its scenes tell it.
"""

from __future__ import annotations

from itertools import combinations

from micerv.design import mapping, objects
from micerv.memory import moments
from micerv.memory.notes import AGE, BORN, DIED
from micerv.quotes import normalise

MIDNIGHT = "24:00"


def problems(notes: list[dict], outline: dict) -> list[str]:
    """`notes` come in the order of reading."""
    if mixed := _mixed_calendars(notes):
        return mixed
    told = story_order(notes)
    read = {note["scene"]: position for position, note in enumerate(notes)}
    return (_unplanned(notes, outline) + _changed_facts(told, read) + _ages(notes)
            + _weekdays(notes) + _two_places(notes) + _outside_life(notes)
            + _known_too_soon(told, outline))


def story_order(notes: list[dict]) -> list[dict]:
    """The order of reading, with each scene moved before those that certainly happen later.

    A scene without a day goes with the one read before it.
    """
    told: list[dict] = []
    for index, note in enumerate(notes):
        if note["when"]:
            later = (i for i, other in enumerate(told) if _is_before(note, other))
            told.insert(next(later, len(told)), note)
        else:
            told.insert(told.index(notes[index - 1]) + 1 if index else 0, note)
    return told


def _is_before(note: dict, other: dict) -> bool:
    if not other["when"]:
        return False
    a, b = note["when"], other["when"]
    if a["day"] == b["day"] and moments.is_exact(a["day"]) and "from" in a and "from" in b:
        return a["from"] < b["from"]
    return moments.is_before(a["day"], b["day"])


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
        opens, closes = planned_questions(rows.get(note["scene"], {}))
        found += [f"{note['scene']}: the text lacks the planned question '{item['id']}': "
                  f"{item['why']}" for item in note["missing"] if item["id"] in opens | closes]
        given = {i["id"] for name in ("opens", "closes", "missing") for i in note[name]}
        found += [f"{note['scene']}: the outline now plans '{i}' here; {read_again(note)}"
                  for i in sorted((opens | closes) - given)]
    return found


def read_again(note: dict) -> str:
    return f"have an archivist read it again (`micerv memory next --scene {note['scene']}`)"


def planned_questions(row: dict) -> tuple[set[str], set[str]]:
    closes = row.get("closes")
    return ({str(q.get("id")) for q in objects(row.get("opens"))},
            set(map(str, closes)) if isinstance(closes, list) else set())


def _side(fact: dict) -> str:
    return f"{fact['scene']} says {fact['value']}, \"{fact['quote']}\""


def _changed_facts(notes: list[dict], read: dict[str, int]) -> list[str]:
    """The same thing with another value, and no word of how it changed.

    `read` is the position of each scene in the order of reading: when the earlier side is read
    later, the change may be told on either side.
    """
    last: dict[tuple[str, str, str], dict] = {}
    found = []
    for fact in (f for f in facts(notes) if normalise(f["attribute"]) != BORN):  # see _ages
        before = last.get(key(fact))
        aged = normalise(fact["attribute"]) == AGE and moments_of(fact) and before \
            and moments_of(before)
        told = before and ("change" in fact or
                           ("change" in before and read[before["scene"]] > read[fact["scene"]]))
        if before and not aged and not told and \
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
    after: dict[str, tuple[tuple, dict]] = {}  # the latest "born after" of each person
    until: dict[str, tuple[tuple, dict]] = {}  # and the earliest "not after"
    found = []
    for fact in facts(notes):
        born = _births(fact)
        if not born:
            continue
        who = normalise(fact["subject"])
        latest = after.setdefault(who, (born[0], fact))
        earliest = until.setdefault(who, (born[1], fact))
        if born[1] <= latest[0] or born[0] >= earliest[0]:
            clash = latest[1] if born[1] <= latest[0] else earliest[1]
            found.append(f"{fact['subject']}: the years do not add up. {_side(clash)} "
                         f"({_about(clash)}); {_side(fact)} ({_about(fact)})")
            continue
        after[who] = max(latest, (born[0], fact), key=lambda limit: limit[0])
        until[who] = min(earliest, (born[1], fact), key=lambda limit: limit[0])
    return found


def _births(fact: dict) -> moments.Span | None:
    attribute, day = normalise(fact["attribute"]), moments_of(fact)
    if attribute == BORN:
        return moments.births_by_date(fact["value"])
    return moments.births_by_age(int(fact["value"]), day) if attribute == AGE and day else None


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
    timed = [n for n in notes if n["when"] and {"from", "to"} <= n["when"].keys()
             and moments.is_exact(n["when"]["day"])]
    found = []
    for a, b in combinations(timed, 2):
        one, other = a["when"], b["when"]
        together = one["day"] == other["day"] and one["from"] < _end(other) \
            and other["from"] < _end(one)
        if together and normalise(a["where"]) != normalise(b["where"]):
            both = {normalise(p) for p in a["present"]} & {normalise(p) for p in b["present"]}
            found += [f"{name} is in two places on {one['day']}: {a['scene']} ({a['where']}, "
                      f"{one['from']} to {one['to']}) and {b['scene']} ({b['where']}, "
                      f"{other['from']} to {other['to']})" for name in b["present"]
                      if normalise(name) in both]
    return found


def _end(when: dict) -> str:
    """A scene that ends after midnight fills the rest of its day."""
    return when["to"] if when["to"] > when["from"] else MIDNIGHT


def _outside_life(notes: list[dict]) -> list[str]:
    """Someone who is there after dying or before being born."""
    limits = {(normalise(f["subject"]), normalise(f["attribute"])): f for f in facts(notes)
              if normalise(f["attribute"]) in (BORN, DIED)}
    found = []
    for note in notes:
        for name in note["present"] if note["when"] else ():
            day = note["when"]["day"]
            born, died = (limits.get((normalise(name), limit)) for limit in (BORN, DIED))
            for limit, is_wrong in (
                    (born, born and moments.is_before(day, born["value"])),
                    (died, died and moments.is_before(died["value"], day))):
                if is_wrong:
                    found.append(f"{note['scene']}: {name} is there on {day} and {_side(limit)}")
    for (who, attribute), died in limits.items():
        born = limits.get((who, BORN))
        if attribute == DIED and born and moments.is_before(died["value"], born["value"]):
            found.append(f"{died['subject']} dies before being born: {_side(born)}; {_side(died)}")
    return found


def _known_too_soon(notes: list[dict], outline: dict) -> list[str]:
    """Nobody acts on what they have not learnt yet."""
    knows = secrets_known(outline)
    found = []
    for note in notes:
        if gone := {i["what"] for i in (*note["learns"], *note["acts_on"])} - set(knows):
            found.append(f"{note['scene']}: the outline no longer has the secret '{min(gone)}'; "
                         f"{read_again(note)}")
            continue
        for learnt in note["learns"]:
            knows[learnt["what"]].add(normalise(learnt["who"]))
        found += [f"{note['scene']}: {act['who']} acts on '{act['what']}' and no scene before "
                  f"says how they know it: \"{act['quote']}\"" for act in note["acts_on"]
                  if normalise(act["who"]) not in knows[act["what"]]]
    return found


def secrets_known(outline: dict) -> dict[str, set[str]]:
    """Who knows each secret before the first scene."""
    return {str(s.get("id")): {normalise(str(n)) for n in s.get("known_by") or ()}
            for s in objects(mapping(outline).get("secrets"))}
