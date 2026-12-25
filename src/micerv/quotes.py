"""Find a quote in a text. A quote that is not there is how an invented finding is caught."""

from __future__ import annotations

import re
import unicodedata

from micerv.language import quote_length

MIN_QUOTE_CHARS = 12  # shorter quotes match almost any text
SAME_CHARACTER = str.maketrans({
    "“": '"', "”": '"', "«": '"', "»": '"', "„": '"', "‘": "'", "’": "'",
    "—": "-", "–": "-", "―": "-", "\u00a0": " ", "\u202f": " ",
})


def normalise(text: str) -> str:
    """The text without the differences a model adds when it copies: spaces, dashes, quotes."""
    text = unicodedata.normalize("NFC", text).translate(SAME_CHARACTER).replace("…", "...")
    return re.sub(r"\s+", " ", text).strip().casefold()


def find(quote: object, text: str) -> tuple[int, int] | None:
    """The span of the quote in the normalised text, or None."""
    return find_normalised(quote, normalise(text))


def find_normalised(quote: object, normalised: str,
                    shortest: int = MIN_QUOTE_CHARS) -> tuple[int, int] | None:
    """`find` for many quotes of one text, which is normalised only once."""
    if not isinstance(quote, str):
        return None
    wanted = normalise(quote)
    if quote_length(wanted) < shortest:
        return None
    start = normalised.find(wanted)
    return None if start < 0 else (start, start + len(wanted))


def overlap(quote_a: str, quote_b: str, text: str) -> bool:
    """Whether two quotes of the same text share at least one character."""
    a, b = find(quote_a, text), find(quote_b, text)
    return bool(a and b and a[0] < b[1] and b[0] < a[1])
