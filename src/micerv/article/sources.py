"""The sources of an article, saved as they were read, so that every quote can be looked up."""

from __future__ import annotations

import unicodedata
from datetime import UTC, datetime
from pathlib import Path

from micerv.design import is_filled, objects
from micerv.envelope import BadInput
from micerv.quotes import MIN_QUOTE_CHARS, find_normalised, normalise
from micerv.work import STATE_DIR, create_record, read_object, record_path, records

SOURCES = f"{STATE_DIR}/sources"
MAX_SOURCES = 100
MAX_SOURCE_CHARS = 1_000_000
DATE_DIGITS, MIN_DATE_CHARS = 5, 8
MAX_PASSAGES, PASSAGE_CHARS, READ_CHARS = 8, 600, 8_000
DOWNLOADED, BY_HAND, EXCERPT = "downloaded", "by hand", "by hand, only a part"
AUTHOR = "author"  # what the person saw or did, from work.json


def save(root: Path, url: str, title: str, text: str, got: str) -> dict:
    """Each source keeps its id for good: the same address read twice is two sources."""
    text = text.strip()
    if not text:
        raise BadInput("This source has no text.")
    if len(text) > MAX_SOURCE_CHARS:
        raise BadInput(f"This source is longer than {MAX_SOURCE_CHARS} characters. Save the part "
                       "you use with `micerv source add`.")
    if len(list((root / SOURCES).glob("s*.json"))) >= MAX_SOURCES:
        raise BadInput(f"An article holds at most {MAX_SOURCES} sources.")
    source = {"format": 1, "url": url, "title": title, "got": got,
              "read_on": datetime.now(UTC).date().isoformat(), "text": text}
    return _card({**source, "id": create_record(root / SOURCES, "s", source)})


def _card(source: dict) -> dict:
    return {k: source[k] for k in ("id", "title", "url", "got", "read_on")} \
        | {"characters": len(source["text"])}


def cards(root: Path) -> list[dict]:
    return [_card(s) for s in records(root / SOURCES)]


class Library:
    """The saved texts, each one read and normalised only once."""

    def __init__(self, root: Path, first_hand: object = None):
        self._folder, self._ready = root / SOURCES, {}
        said = [s for s in first_hand if is_filled(s)] if isinstance(first_hand, list) else []
        if said:
            self._ready[AUTHOR] = _quotable("\n".join(said))

    def text(self, source_id: str) -> str | None:
        """Normalised, or None when there is no such source."""
        if source_id not in self._ready:
            try:
                self._ready[source_id] = _quotable(
                    str(read_object(record_path(self._folder, source_id))["text"]))
            except BadInput:
                self._ready[source_id] = None
        return self._ready[source_id]

    def evidence_problems(self, evidence: object, where: str) -> list[str]:
        if not isinstance(evidence, list) or not evidence or \
                len(objects(evidence)) != len(evidence):
            return [f"{where}: 'evidence' is a list of {{source, quote}} with at least one"]
        problems = []
        for item in evidence:
            source_id = str(item.get("source"))
            if (text := self.text(source_id)) is None:
                problems.append(f"{where}: there is no source '{source_id}'")
            elif not _holds(text, quote := str(item.get("quote"))):
                problems.append(f"{where}: the quote is not in {source_id} word for word, or "
                                f"has fewer than {MIN_QUOTE_CHARS} characters and is not a date: "
                                f"\"{quote[:100]}\"")
        return problems


def _quotable(text: str) -> str:
    """A page saved as Markdown has marks of bold that nobody copies."""
    return normalise(text.replace("**", ""))


def _holds(text: str, quote: str) -> bool:
    """A date is short and still says something; two loose words are in almost any text."""
    is_date = sum(c.isdigit() for c in quote) >= DATE_DIGITS
    shortest = MIN_DATE_CHARS if is_date else MIN_QUOTE_CHARS
    return find_normalised(_quotable(quote), text, shortest) is not None


def _plain(text: str) -> str:
    """Without accents: a search should find a word however it was typed."""
    split = unicodedata.normalize("NFD", text.casefold())
    return "".join(c for c in split if not unicodedata.combining(c))


def search(root: Path, words: list[str], only: str | None = None) -> list[dict]:
    """The passages that hold every word, best to read instead of a whole source."""
    wanted = [_plain(w) for w in " ".join(words).split()]
    if not wanted:
        raise BadInput("Say which words to look for.")
    found = []
    saved = [read_object(record_path(root / SOURCES, only))] if only else records(root / SOURCES)
    for source in saved:
        shown_to = 0
        for start, passage in _passages(source["text"]):
            plain = _plain(passage)
            if start >= shown_to and all(w in plain for w in wanted):
                shown_to = start + PASSAGE_CHARS
                found.append({"source": source["id"], "at": start, "text": passage})
                if len(found) == MAX_PASSAGES:
                    return found
    return found


def _passages(text: str) -> list[tuple[int, str]]:
    """Windows that overlap by half, so that no sentence is cut in all of them."""
    half = PASSAGE_CHARS // 2
    return [(start, text[start:start + PASSAGE_CHARS])
            for start in range(0, max(len(text) - half, 1), half)]


def read(root: Path, source_id: str, start: int) -> dict:
    source = read_object(record_path(root / SOURCES, source_id))
    end = max(start, 0) + READ_CHARS
    return {**_card(source), "text": source["text"][max(start, 0):end],
            "next_at": end if end < len(source["text"]) else None}
