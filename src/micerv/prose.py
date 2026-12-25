"""Measure prose: vetoed phrases are problems, habits of generated text are warnings."""

from __future__ import annotations

import re
import statistics
import unicodedata
from collections import Counter
from collections.abc import Iterable
from itertools import islice

from micerv import language
from micerv.language import DENSE, UNSPACED, Phrase, comparable, count_words

MIN_WORDS_FOR_RATES = 300
MIN_SENTENCES_FOR_RHYTHM = 20
MIN_RHYTHM = 0.45  # standard deviation of the sentence length over its mean
PHRASE_WORDS = 5
MAX_PHRASE_REPEATS = 2
MAX_HITS = 20  # of one phrase in one scene
NO_MARKS = "none"  # dialogue without marks is a choice of some authors
MAX_OWN_PHRASES, MAX_OWN_PHRASE_CHARS = 50, 100
DIALOGUE_MARKS = "—–―\"“”„‚«»‹›「『〝‘'"
# Not the apostrophe of "'Twas" or "'s Avonds".
DIALOGUE_LINE = re.compile(rf"^[ \t]*(?!'\w{{1,4}}\s)([{DIALOGUE_MARKS}])(?=\s*\S)", re.MULTILINE)


def phrase_problems(scenes: dict[str, str], tag: str, soul: dict) -> list[str]:
    """The vetoed phrases of the language and the ones this work calls foreign."""
    allowed, known = soul.get("allowed_cliches"), language.pack(tag)
    phrases = [p for p in (known.cliches if known else ())
               if not isinstance(allowed, dict) or p.id not in allowed]
    return _hits(scenes, [*phrases, *_own_phrases(soul)])


def _own_phrases(soul: dict) -> Iterable[Phrase]:
    profile = soul.get("language")
    foreign = profile.get("foreign") if isinstance(profile, dict) else None
    for item in foreign[:MAX_OWN_PHRASES] if isinstance(foreign, list) else []:
        say = item.get("say") if isinstance(item, dict) else None
        if isinstance(say, str) and say.strip() and len(say) <= MAX_OWN_PHRASE_CHARS:
            yield Phrase("not said here", _literal(comparable(say)), str(item.get("instead")))


def _literal(text: str) -> re.Pattern[str]:
    source = r"\s+".join(map(re.escape, text.split()))
    if not DENSE.search(text) and not any(script.search(text) for _, script in UNSPACED):
        source = rf"(?<!\w){source}(?!\w)"
    return re.compile(source, re.IGNORECASE)


def _hits(scenes: dict[str, str], phrases: Iterable[Phrase]) -> list[str]:
    phrases, problems = list(phrases), []
    for scene, written in scenes.items():
        text = comparable(written)
        for phrase in phrases:
            problems += [f"{scene}, line {text.count(chr(10), 0, hit.start()) + 1}: "
                         f"'{' '.join(hit.group(0).split())}' ({phrase.id}). "
                         f"Instead: {phrase.instead}"
                         for hit in islice(phrase.pattern.finditer(text), MAX_HITS)
                         if not _is_cut(text, hit.end())]
    return problems


def _is_cut(text: str, end: int) -> bool:
    """A vowel sign follows, as in Hindi or Tamil: the word goes on, and it is another one."""
    return end < len(text) and unicodedata.category(text[end]).startswith("M")


def warnings(scenes: dict[str, str], tag: str, soul: dict) -> list[str]:
    known = language.pack(tag)
    text = comparable("\n\n".join(scenes.values()))
    found = [] if known else [
        f"MiCerv has no list of phrases for '{tag}': only the ones "
        "that the work itself calls foreign are checked"]
    if known:
        calques = [c for c in known.calques if language.place(tag) not in c.native_in]
        found += _hits(scenes, calques) + _other_places(text, tag, known)
    found += _dialogue_warnings(scenes, soul)
    if count_words(text) < MIN_WORDS_FOR_RATES:
        return found
    return found + _habits(text, known) + _rhythm_warnings(text) + _repeated_phrases(text)


def _other_places(text: str, tag: str, known: language.Pack) -> list[str]:
    here = language.place(tag)
    found = []
    for variety in known.varieties:
        if not variety.is_foreign(here):
            continue
        if used := Counter(hit.group(0).lower() for hit in variety.words.finditer(text)):
            sample = ", ".join(w for w, _ in used.most_common(5))
            found.append(f"of another place, not of {tag}: {sample}")
    return found


def _dialogue_warnings(scenes: dict[str, str], soul: dict) -> list[str]:
    profile = soul.get("language")
    chosen = profile.get("dialogue") if isinstance(profile, dict) else None
    if not isinstance(chosen, str):
        return []
    return [f"{scene}: {count} line(s) open with {mark}, and the dialogue of this work uses "
            f"{chosen}" for scene, text in scenes.items()
            for mark, count in Counter(DIALOGUE_LINE.findall(text)).items() if mark not in chosen]


def _habits(text: str, known: language.Pack | None) -> list[str]:
    total, found = count_words(text), []
    for name, pattern, limit in known.habits if known else ():
        rate = sum(1 for _ in pattern.finditer(text)) * 1000 / total
        if rate > limit:
            found.append(f"'{name}': {rate:.1f} per 1,000 words (at most {limit})")
    return found


def _rhythm_warnings(text: str) -> list[str]:
    lengths = [n for n in map(count_words, language.SENTENCE_END.split(text)) if n]
    if len(lengths) < MIN_SENTENCES_FOR_RHYTHM:
        return []
    rhythm = statistics.pstdev(lengths) / statistics.mean(lengths)
    return [f"flat rhythm: sentence length varies {rhythm:.2f} (at least {MIN_RHYTHM})"] \
        if rhythm < MIN_RHYTHM else []


def _repeated_phrases(text: str) -> list[str]:
    words = [w.strip(".,;:!?¡¿\"'«»“”()") for w in language.words(text.casefold())]
    phrases = Counter(" ".join(words[i:i + PHRASE_WORDS])
                      for i in range(len(words) - PHRASE_WORDS + 1))
    return [f"'{phrase}' appears {times} times" for phrase, times in phrases.most_common(5)
            if times > MAX_PHRASE_REPEATS]
