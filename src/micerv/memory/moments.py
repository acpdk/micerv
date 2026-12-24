"""Days, hours and ages of a story, compared without asking a model."""

from __future__ import annotations

import re
from datetime import date

DAY = re.compile(r"([0-9]{4})(?:-([0-9]{2}))?(?:-([0-9]{2}))?")
NUMBERED_DAY = re.compile(r"-[0-9]{1,6}|[0-9]{1,3}|[0-9]{5,6}")  # four digits are a year
HOUR = re.compile(r"(?:[01][0-9]|2[0-3]):[0-5][0-9]")
WEEKDAYS = ("monday", "tuesday", "wednesday", "thursday", "friday", "saturday", "sunday")
LAST_DAY = 31
ONE_CALENDAR = 1927  # from this year on no country counts its days by the Julian calendar

Span = tuple[tuple[int, int, int], tuple[int, int, int]]


def is_dated(day: str) -> bool:
    """A calendar date, and not the number of a day of the story ("day 3")."""
    return bool(DAY.fullmatch(day)) and span(day) is not None


def is_day(day: object) -> bool:
    return isinstance(day, str) and (is_dated(day) or bool(NUMBERED_DAY.fullmatch(day)))


def is_exact(day: str) -> bool:
    """One day, and not a month or a year."""
    first, last = days(day)
    return first == last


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


def days(day: str) -> Span:
    """The span of a date, or of the number of a day."""
    return span(day) or ((int(day), 0, 0), (int(day), 0, 0))


def is_before(day: str, other: str) -> bool:
    """Certainly before: "1987" is not before "1987-03"."""
    return is_dated(day) == is_dated(other) and days(day)[1] < days(other)[0]


def weekday(day: str) -> str | None:
    """Only a whole date has one."""
    first = days(day)[0]
    known = is_dated(day) and is_exact(day) and first[0] >= ONE_CALENDAR
    return WEEKDAYS[date(*first).weekday()] if known else None


def births_by_age(age: int, day: str) -> Span:
    """Born after the first and not after the second to be that age on that day."""
    first, last = span(day)
    return (first[0] - age - 1, *first[1:]), (last[0] - age, *last[1:])


def births_by_date(born: str) -> Span:
    (year, month, number), last = span(born)
    return (year, month, number - 1), last
