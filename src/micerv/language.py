"""What changes with the language: its tag and place, its lists of phrases, how to measure it.

Every language is accepted. A file in data/languages/ adds what a program can check for one of
them; without it, the work brings its own list (design.py).
"""

from __future__ import annotations

import json
import re
import unicodedata
from dataclasses import dataclass
from functools import cache
from importlib import resources

# BCP 47: language, then script, place and variety. "es-MX", "zh-Hant-TW", "quz", "ca-valencia".
TAG = re.compile(r"[a-z]{2,3}(?:-[A-Z][a-z]{3})?(?:-(?:[A-Z]{2}|[0-9]{3}))?(?:-[a-z0-9]{4,8})*")
PLACE = re.compile(r"-([A-Z]{2}|[0-9]{3})(?=-|$)")
SCRIPT = re.compile(r"-([A-Z][a-z]{3})(?=-|$)")
RIGHT_TO_LEFT_SCRIPTS = ("Arab", "Aran", "Hebr", "Syrc", "Thaa", "Nkoo", "Adlm", "Rohg")
DIRECTION_SAMPLE = 5000  # characters
LONG_CODES = {"spa": "es", "eng": "en", "por": "pt", "fra": "fr", "ita": "it", "deu": "de"}
WORD_BREAK = re.compile("[\\s—–…/\u0f0b\u0f0c]+")  # the last two part Tibetan syllables
# Scripts without spaces between words, and about how many characters make one word.
UNSPACED = ((2, re.compile(
                "[\u3005-\u3007\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\U00020000-\U000323af]")),
            (5, re.compile(
                "[\u0e00-\u0eff\u1000-\u109f\u1780-\u17ff\u1a20-\u1aaf\ua980-\ua9df]")))
DENSE = re.compile("[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff\uac00-\ud7a3\U00020000-\U000323af]")
SENTENCE_END = re.compile(r"[.!?…。！？؟।۔።]+|\n{2,}")


@dataclass(frozen=True)
class Phrase:
    id: str
    pattern: re.Pattern[str]
    instead: str
    native_in: tuple[str, ...] = ()


@dataclass(frozen=True)
class Variety:
    """Words that only some places use, or that all do except some."""
    words: re.Pattern[str]
    only: tuple[str, ...]
    never: tuple[str, ...]

    def is_foreign(self, place: str | None) -> bool:
        return place not in self.only if self.only else place in self.never


@dataclass(frozen=True)
class Pack:
    """What is known about one language."""
    cliches: tuple[Phrase, ...]
    calques: tuple[Phrase, ...]
    habits: tuple[tuple[str, re.Pattern[str], float], ...]
    varieties: tuple[Variety, ...]


def _data(name: str) -> dict:
    return json.loads(resources.files("micerv").joinpath(f"data/{name}").read_text("utf-8"))


def pattern(source: str) -> re.Pattern[str]:
    """A line break inside a phrase does not hide it."""
    return re.compile(source.replace(" ", r"\s+"), re.IGNORECASE)


@cache
def cliche_ids() -> frozenset[str]:
    return frozenset(_data("cliches.json")["instead"])


@cache
def known_languages() -> tuple[str, ...]:
    files = resources.files("micerv").joinpath("data/languages").iterdir()
    return tuple(sorted(f.name.removesuffix(".json") for f in files if f.name.endswith(".json")))


@cache
def pack(tag: str) -> Pack | None:
    base = tag.split("-")[0]
    if base not in known_languages():
        return None
    data, instead = _data(f"languages/{base}.json"), _data("cliches.json")["instead"]
    return Pack(
        tuple(Phrase(i, pattern(p), instead[i]) for i, p in data["cliches"].items()),
        tuple(Phrase("copied from another language", pattern(c["pattern"]), c["instead"],
                     tuple(c.get("except", ()))) for c in data["calques"]),
        tuple((h["name"], pattern(h["pattern"]), h["per_1000_words"]) for h in data["habits"]),
        tuple(Variety(pattern(v["words"]), tuple(v.get("only", ())), tuple(v.get("except", ())))
              for v in data["varieties"]))


def place(tag: str) -> str | None:
    found = PLACE.search(tag)
    return found[1] if found else None


def tag_problem(tag: object) -> str | None:
    if not isinstance(tag, str) or not TAG.fullmatch(tag):
        return "'language' is a BCP 47 tag with its place, like es-MX, pt-BR, quz or zh-Hant-TW"
    base = tag.split("-")[0]
    if base in LONG_CODES:
        return f"'language': the tag of '{base}' is '{LONG_CODES[base]}'"
    known = pack(tag)
    if known and known.varieties and not place(tag):
        places = sorted({p for v in known.varieties for p in v.only})
        return (f"'language': say whose '{tag}' it is, because it changes with the place: "
                f"{', '.join(f'{tag}-{p}' for p in places[:6])}...")
    return None


def is_right_to_left(tag: str, text: str) -> bool:
    """By the script the tag names; without one, by the letters of the text."""
    if script := SCRIPT.search(tag):
        return script[1] in RIGHT_TO_LEFT_SCRIPTS
    kinds = [unicodedata.bidirectional(c) for c in text[:DIRECTION_SAMPLE]]
    return kinds.count("R") + kinds.count("AL") > kinds.count("L")


def words(text: str) -> list[str]:
    """Split at spaces: \\w breaks words where vowels are marks, as in Hindi."""
    return [w for w in WORD_BREAK.split(text) if any(c.isalnum() for c in w)]


def count_words(text: str) -> int:
    count = 0
    for characters_per_word, script in UNSPACED:
        text, found = script.subn(" ", text)
        count += round(found / characters_per_word)
    return count + len(words(text))


def quote_length(text: str) -> int:
    """Characters, counting twice those that say as much as two or three letters."""
    return len(text) + len(DENSE.findall(text))


def comparable(text: str) -> str:
    """For matching phrases: accents in one character, straight apostrophes, the same lines."""
    return unicodedata.normalize("NFC", text).replace("’", "'")
