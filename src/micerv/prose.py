"""Measure prose: vetoed phrases are problems, habits of generated text are warnings."""

from __future__ import annotations

import json
import re
import statistics
import unicodedata
from collections import Counter
from functools import cache
from importlib import resources
from itertools import islice

from micerv.work import count_words

MIN_WORDS_FOR_RATES = 300
MIN_SENTENCES_FOR_RHYTHM = 20
MIN_RHYTHM = 0.45  # standard deviation of the sentence length over its mean
PHRASE_WORDS = 5
MAX_PHRASE_REPEATS = 2
MAX_HITS = 20  # of one phrase in one scene
# (name, pattern, uses allowed per 1,000 words). Starting points, not measured: docs/debt.md D3.
HABITS = (
    ("not X but Y", r"\b(?:no (?:era|es|fue)|(?:was|is)n't|(?:was|is) not)\b[^.;:?!\n]{1,60}"
                    r"[,;.] ?(?:sino|era|es|fue|it was|it is|but)\b", 1.5),
    ("as if", r"\bcomo si\b|\bas if\b|\bas though\b", 4),
    ("lists of three", r"\b\w+, \w+ (?:y|e|and) \w+\b", 5),
    ("adverbs in -mente or -ly", r"\b\w{3,}(?:mente|ly)\b", 12),
)


@cache
def cliches() -> tuple[tuple[str, re.Pattern[str], str], ...]:
    raw = resources.files("micerv").joinpath("data/cliches.json").read_text(encoding="utf-8")
    return tuple((c["id"], re.compile(c["pattern"].replace(" ", r"\s+"), re.IGNORECASE),
                  c["instead"]) for c in json.loads(raw)["cliches"])


def cliche_ids() -> set[str]:
    return {cliche_id for cliche_id, _, _ in cliches()}


def cliche_problems(scenes: dict[str, str], allowed: set[str]) -> list[str]:
    """Line breaks, accents in two characters and curly apostrophes do not hide a phrase."""
    problems = []
    for scene, written in scenes.items():
        text = unicodedata.normalize("NFC", written).replace("’", "'")
        for cliche_id, pattern, instead in cliches():
            if cliche_id in allowed:
                continue
            problems += [f"{scene}, line {text.count(chr(10), 0, hit.start()) + 1}: "
                         f"'{' '.join(hit.group(0).split())}' ({cliche_id}). Instead: {instead}"
                         for hit in islice(pattern.finditer(text), MAX_HITS)]
    return problems


def habit_warnings(text: str) -> list[str]:
    words = count_words(text)
    if words < MIN_WORDS_FOR_RATES:
        return []
    warnings = []
    for name, pattern, limit in HABITS:
        rate = len(re.findall(pattern, text, re.IGNORECASE)) * 1000 / words
        if rate > limit:
            warnings.append(f"'{name}': {rate:.1f} per 1,000 words (at most {limit})")
    return warnings + _rhythm_warnings(text) + _repeated_phrases(text)


def _rhythm_warnings(text: str) -> list[str]:
    lengths = [n for n in map(count_words, re.split(r"[.!?…]+|\n{2,}", text)) if n]
    if len(lengths) < MIN_SENTENCES_FOR_RHYTHM:
        return []
    rhythm = statistics.pstdev(lengths) / statistics.mean(lengths)
    return [f"flat rhythm: sentence length varies {rhythm:.2f} (at least {MIN_RHYTHM})"] \
        if rhythm < MIN_RHYTHM else []


def _repeated_phrases(text: str) -> list[str]:
    words = re.findall(r"\w+", text.casefold())
    phrases = Counter(" ".join(words[i:i + PHRASE_WORDS])
                      for i in range(len(words) - PHRASE_WORDS + 1))
    return [f"'{phrase}' appears {times} times" for phrase, times in phrases.most_common(5)
            if times > MAX_PHRASE_REPEATS]
