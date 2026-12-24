"""Days, hours and ages of a story, compared without asking a model."""

from __future__ import annotations

import re
from datetime import date

DAY = re.compile(r"([0-9]{4})(?:-([0-9]{2}))?(?:-([0-9]{2}))?")
NUMBERED_DAY = re.compile(r"-?[0-9]{1,6}")
HOUR = re.compile(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]")
WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
LAST_DAY = 31

Span = tuple[tuple[int, int, int], tuple[int, int, int]]


def is_dated(day: str) -> bool:
    """A calendar date, and not the number of a day of the story ("day 3")."""
    return bool(DAY.fullmatch(day)) and span(day) is not None


def is_day(day: object) -> bool:
    return isinstance(day, str) and (is_dated(day) or
                                     (bool(NUMBERED_DAY.fullmatch(day)) and len(day) != 4))


def span(day: str) -> Span | None:
    """The first and the last day that "1987", "1987-03" or "1987-03-14" can be."""
    found = DAY.fullmatch(day)
    if not found:
        return None
    year, month, number = (int(part) if part else None for part in found.groups())
    try:
        date(year, month or 1, number or 1)
    except ValueError:
        return None
    return (year, month or 1, number or 1), (year, month or 12, number or LAST_DAY)


def weekday(day: str) -> str | None:
    """Only a whole date has one."""
    first, last = span(day) or (None, None)
    return WEEKDAYS[date(*first).weekday()] if first and first == last else None


def order(day: str) -> tuple[int, int, int]:
    dated = span(day)
    return dated[0] if dated else (int(day), 0, 0)


def births_by_age(age: int, day: str) -> Span:
    """Born after the first and not after the second to be that age on that day."""
    first, last = span(day)
    return (first[0] - age - 1, *first[1:]), (last[0] - age, *last[1:])


def births_by_date(born: str) -> Span:
    (year, month, number), last = span(born)
    return (year, month, number - 1), last


def can_be_both(a: Span, b: Span) -> bool:
    return max(a[0], b[0]) < min(a[1], b[1])
