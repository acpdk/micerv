"""An article cut into the sentences, numbers and quoted words that a checker answers for."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass

from micerv.language import count_words

MIN_SPEECH_WORDS = 4  # fewer between quotation marks may be a title or a nickname
# One level of parentheses inside the address, as in Wikipedia's.
LINK = re.compile(r"\[([^\[\]\n]{1,500}+)\]\(((?:[^\s()]|\([^\s()]{0,500}\)){1,2000})\)")
MARKS = re.compile(r"^[ \t]*(?:#{1,6}[ \t]+|[-*+][ \t]+|\d{1,3}[.)][ \t]+)", re.MULTILINE)
# A point inside a number or an address does not end a sentence. The lookbehind keeps it linear.
SENTENCE_END = re.compile(r"(?<![.!?…])[.!?…]+[\"»”’')\]]*(?=\s|$)|[。！？؟।۔።]+[」』”’]*|\n+")
SHORT_WORD = re.compile(r"(?<!\w)[^\W\d_]{1,3}$")
SEPARATOR = r"[.,'\u2019\u066c\u00a0\u202f ]"
# Not the digits of a name, like COVID-19 or G7.
DATE = re.compile(r"(?<!\d)(\d{1,2})([./])(\d{1,2})\2(\d{4})(?!\d)")
NUMBER = re.compile(
    rf"(?<!\w)(?<![^\W\d_]-)(?:\d{{1,3}}(?:{SEPARATOR}\d{{2,3}})*{SEPARATOR}\d{{3}}(?!\d)"
    r"(?:[.,\u066b]\d+)?|\d+(?:[.,\u066b]\d+)?)")
# The + after a limit gives nothing back: about 15 times faster on text full of opening marks.
SPEECH = re.compile(r"«([^»]{1,2000}+)»|“([^”]{1,2000}+)”|„([^“”]{1,2000}+)[“”]"
                    r"|\"([^\"\n]{1,2000}+)\"|(?<!\w)‘([^’]{1,2000}+)’|「([^」]{1,2000}+)」|『([^』]{1,2000}+)』")


@dataclass(frozen=True)
class Sentence:
    start: int
    end: int
    text: str


def plain(text: str) -> str:
    """The words of a text in Markdown, without the address of a link or the number of an item."""
    return MARKS.sub("", LINK.sub(r"\1", text)).replace("**", "")


def split(text: str) -> list[Sentence]:
    """Joining two is harmless and cutting one is not, so a doubtful point does not cut."""
    found, start = [], 0
    ends = [hit.span() for hit in SENTENCE_END.finditer(text)
            if not _is_abbreviation(text, hit)] + [(len(text), len(text))]
    for _, end in ends:
        piece = text[start:end]
        if any(c.isalnum() for c in piece):
            found.append(Sentence(start, end, " ".join(piece.split())))
        start = end
    return found


def _is_abbreviation(text: str, point: re.Match[str]) -> bool:
    """"Sr. Pérez", "J. Smith", "art. 5", or a point followed by a small letter."""
    if point.group() != ".":
        return False
    after = text[point.end():point.end() + 3].lstrip(" ")
    if after[:1].islower():
        return True
    before = text[max(point.start() - 6, 0):point.start()]
    word = SHORT_WORD.search(before)
    if not word or "\n" in after or not after:
        return False
    starts = not before[:word.start()].strip() or before[:word.start()].rstrip()[-1] in ".!?…\n"
    return len(word.group()) == 1 or after[:1].isdigit() or \
        (word.group()[:1].isupper() and not starts)


def numbers(text: str) -> set[str]:
    """Each value once: 1.234,5 and 1,234.5 are one number written in two places."""
    return {_value(hit.group()) for hit in NUMBER.finditer(DATE.sub(r"\1 / \3 / \4", text))}


def _value(number: str) -> str:
    digits = "".join(str(unicodedata.digit(c)) if c.isdigit() else c for c in number)
    whole, decimals = digits, ""
    tail = re.search(r"[.,\u066b](\d+)$", digits)
    if tail and (len(tail[1]) != 3 or tail.group().startswith("\u066b")):
        whole, decimals = digits[:tail.start()], tail[1].rstrip("0")
    whole = re.sub(r"\D", "", whole).lstrip("0") or "0"
    return f"{whole}.{decimals}" if decimals else whole


def speeches(text: str) -> list[tuple[int, int]]:
    """Where somebody's words are, without the marks."""
    spans = []
    for hit in SPEECH.finditer(text):
        group = next(i for i, words in enumerate(hit.groups(), 1) if words is not None)
        if count_words(hit[group]) >= MIN_SPEECH_WORDS:
            spans.append(hit.span(group))
    return spans
