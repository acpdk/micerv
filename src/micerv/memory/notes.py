"""Check what the archivist hands in for one scene: every line quotes the scene."""

from __future__ import annotations

from micerv.design import is_filled, is_whole, list_problems, mapping
from micerv.memory import moments
from micerv.quotes import MIN_QUOTE_CHARS, find_normalised, normalise

MAX_ITEMS = 200  # in one list of a note
MAX_SUMMARY_CHARS = 500
MAX_AGE = 5_000
QUOTED_LISTS = {"facts": ("subject", "attribute", "value"), "learns": ("who", "what"),
                "acts_on": ("who", "what"), "opens": ("id",), "closes": ("id",)}
OPTIONAL = {"facts": ("on", "change")}
TIME_FIELDS = ("day", "from", "to", "weekday", "quote")
AGE, BORN, DIED = "age", "born", "died"  # attributes that the program calculates with


def tidy(note: dict) -> dict:
    """Only the keys asked for, with a number written as text where text goes ("value": 12)."""
    def text(value: object) -> object:
        return str(value) if is_whole(value) else value

    def item(value: object, fields: tuple[str, ...]) -> object:
        return {f: text(value[f]) for f in fields if value.get(f) is not None} \
            if isinstance(value, dict) else value

    clean = {name: note.get(name) for name in ("scene", "summary", "where", "present",
                                               "new_subjects")}
    clean["when"] = item(note.get("when"), TIME_FIELDS)
    fields = {name: (*required, *OPTIONAL.get(name, ()), "quote")
              for name, required in QUOTED_LISTS.items()} | {"missing": ("id", "why")}
    return clean | {name: [item(i, wanted) for i in note[name]]
                    if isinstance(note.get(name), list) else note.get(name)
                    for name, wanted in fields.items()}


def note_problems(note: dict, scene: str, text: str, known: dict[str, set[str]]) -> list[str]:
    """`known` holds the names the note may use: 'subjects', 'secrets', 'opens' and 'closes'."""
    if note["scene"] != scene:
        return [f"this note is for '{note['scene']}'; the scene to note is '{scene}'"]
    if problems := _shape_problems(note):
        return problems
    return (evidence_problems(note, text) + _name_problems(note, known)
            + _planned_problems(note, known))


def evidence_problems(note: dict, text: str) -> list[str]:
    """What must hold on its own, also in a note that is read back from a file."""
    problems, text = _shape_problems(note), normalise(text)
    if problems:
        return problems
    for name, fields in QUOTED_LISTS.items():
        for index, item in enumerate(note[name], 1):
            where = f"{name} {index}"
            problems += [f"{where}: '{f}' is empty" for f in fields if not is_filled(item.get(f))]
            if not find_normalised(item.get("quote"), text):
                problems.append(f"{where}: the quote is not in the scene word for word (at least "
                                f"{MIN_QUOTE_CHARS} characters)")
    problems += _time_problems(note["when"], text)
    return problems + [p for index, fact in enumerate(note["facts"], 1)
                       for p in _fact_problems(f"facts {index}", fact)]


def _shape_problems(note: dict) -> list[str]:
    problems = list_problems(note, (*QUOTED_LISTS, "missing"))
    for name in ("present", "new_subjects"):
        if not isinstance(note[name], list) or not all(map(is_filled, note[name])):
            problems.append(f"'{name}' must be a list of names (empty when there are none)")
    if problems:
        return problems
    problems = [f"'{name}' holds at most {MAX_ITEMS} items"
                for name in (*QUOTED_LISTS, "missing", "present", "new_subjects")
                if len(note[name]) > MAX_ITEMS]
    if not is_filled(note["summary"]) or len(note["summary"]) > MAX_SUMMARY_CHARS:
        problems.append(f"'summary' says what happens, in at most {MAX_SUMMARY_CHARS} characters")
    if not is_filled(note["where"]):
        problems.append("'where' says the place of the scene")
    return problems


def _name_problems(note: dict, known: dict[str, set[str]]) -> list[str]:
    """A misspelt or second name would hide a contradiction, so a new one is said on purpose."""
    subjects = known["subjects"] | {normalise(name) for name in note["new_subjects"]}
    used = [*note["present"], *(i.get("subject") for i in note["facts"]),
            *(i.get("who") for i in (*note["learns"], *note["acts_on"]))]
    strange = {name for name in used if is_filled(name) and normalise(name) not in subjects}
    problems = [f"'{name}' is not a known subject: use the name it already has, or add it to "
                "'new_subjects'" for name in sorted(strange)]
    secrets = {i.get("what") for i in (*note["learns"], *note["acts_on"])
               if is_filled(i.get("what"))}
    return problems + [f"'{what}' is not one of the secrets of the outline"
                       for what in sorted(secrets - known["secrets"])]


def _planned_problems(note: dict, known: dict[str, set[str]]) -> list[str]:
    """Each planned question is quoted where the text opens or closes it, or said to be missing."""
    missing = {str(i.get("id")) for i in note["missing"]}
    problems = [f"missing '{i.get('id')}': 'why' is empty" for i in note["missing"]
                if not is_filled(i.get("why"))]
    for name in ("opens", "closes"):
        given = {str(i.get("id")) for i in note[name]}
        problems += [f"{name}: the outline does not plan '{i}' here"
                     for i in sorted(given - known[name])]
        problems += [f"{name}: the outline plans '{i}' here: quote it, or put it in 'missing'"
                     for i in sorted(known[name] - given - missing)]
    return problems + [f"missing: the outline does not plan '{i}' here"
                       for i in sorted(missing - known["opens"] - known["closes"])]


def _time_problems(when: object, text: str) -> list[str]:
    if when is None:
        return []
    when, problems = mapping(when), []
    if not moments.is_day(when.get("day")):
        problems.append("when: 'day' is a date (1987, 1987-03 or 1987-03-14) or the number of the "
                        "day in the story (3); when the text does not say it, 'when' is null")
    for name in ("from", "to"):
        if name in when and not moments.HOUR.fullmatch(str(when[name])):
            problems.append(f"when: '{name}' is an hour like 09:30")
    if "weekday" in when and when["weekday"] not in moments.WEEKDAYS:
        problems.append(f"when: 'weekday' is one of {', '.join(moments.WEEKDAYS)}")
    if not find_normalised(when.get("quote"), text):
        problems.append("when: the quote is not in the scene word for word")
    return problems


def _fact_problems(where: str, fact: dict) -> list[str]:
    problems, value = [], str(fact.get("value"))
    attribute = normalise(str(fact.get("attribute")))
    if attribute == AGE and not (value.isdecimal() and value.isascii() and
                                 len(value) <= len(str(MAX_AGE)) and int(value) <= MAX_AGE):
        problems.append(f"{where}: an 'age' is a whole number of years")
    if (attribute == BORN and not moments.is_dated(value)) or \
            (attribute == DIED and not moments.is_day(value)):
        problems.append(f"{where}: '{attribute}' is a date like 1931 or 1931-05-02")
    if "on" in fact and not moments.is_day(fact["on"]):
        problems.append(f"{where}: 'on' is the day the fact is about, like 1960 or 1960-07-01")
    if "change" in fact and not is_filled(fact["change"]):
        problems.append(f"{where}: 'change' says how the story tells the change")
    return problems
