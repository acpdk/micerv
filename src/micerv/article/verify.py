"""Every sentence of an article, checked by someone who did not write it.

The checker says what each sentence claims and quotes the source. The program refuses a note that
skips a sentence, quotes what no source says, or lets a number through that the quote does not hold.
"""

from __future__ import annotations

import re
from pathlib import Path

from micerv.article.sources import Library
from micerv.design import is_filled, list_problems, mapping, objects
from micerv.envelope import WRONG_SHAPE, BadInput
from micerv.quotes import MIN_QUOTE_CHARS, find_normalised, normalise
from micerv.work import STATE_DIR, read_object, text_hash, write_object

CHECKS = f"{STATE_DIR}/checks"
HEADLINE = "headline"
VERDICTS = ("supported", "beyond", "false", "unsupported")
MIN_COVERED = 0.6  # of the letters of a sentence: the rest is "however" or "he added"
MIN_SPEECH_WORDS = 4  # fewer between quotation marks may be a title or a nickname
LINK = re.compile(r"\[([^\]\n]{1,500})\]\((\S{1,2000}?)\)")
# A point inside a number or an address does not end a sentence.
SENTENCE_END = re.compile(r"[.!?…]+[\"»”’')\]]*(?=\s|$)|[。！？؟।۔።]+|\n+")
NUMBER = re.compile(r"(?<!\d)\d{1,3}(?:[.,'\u00a0\u202f ]\d{3})+(?!\d)(?:[.,]\d+)?|\d+(?:[.,]\d+)?")
SPEECH = re.compile(r"«([^»]{1,2000})»|“([^”]{1,2000})”|„([^“”]{1,2000})[“”]|\"([^\"\n]{1,2000})\"")
TASK = """\
Check this part of an article as if you wanted to catch its author in a mistake. You did not write
it. Answer with one JSON object with exactly these keys. Every 'quote' is copied word for word
(12 characters or more).

- "part": the id given here.
- "claims": [{"quote", "verdict", "evidence", "why", "how"}]. Everything the text states that could
  be true or false: facts, numbers, dates, names, titles, causes, comparisons ("the first", "most"),
  who said what. Split a sentence that states several things. "quote" is from the article.
  "verdict" is one of:
  - "supported": the source says that, as much as that, about the same time and place.
  - "beyond": the source says less: a possibility told as certain, some as all, an old figure as
    of today, two things together as cause and effect, or a context that changes the sense.
  - "false": a source says otherwise.
  - "unsupported": no saved source says it.
  "evidence" is [{"source", "quote"}], with the words of the source, for every verdict but
  "unsupported" ([]). Use the primary source when there is one. The source "author" is what the
  person says they saw or did. "why" says what is wrong, for every verdict but "supported".
  "how" is needed when a number of your quote is not in the evidence as written, or the words in
  quotation marks are not: show the sum, the conversion, the number in words, or say from which
  language you checked the translation.
- "rest": [{"quote", "why"}], the sentences that state nothing checkable: an opinion marked as the
  author's, a question, advice, a link between ideas. What "everybody knows" is a claim.

Every sentence goes in one of the two lists. Look in the sources with `micerv source find WORDS` and
`micerv source read ID`. If a claim is important and the sources saved are not enough, find
another one and save it (`micerv source fetch URL`). Do not judge from memory: what you know without
a source is "unsupported"."""


def plain(text: str) -> str:
    """The words of a text in Markdown: the address of a link is not part of a sentence."""
    text = LINK.sub(r"\1", text)
    return re.sub(r"^#{1,6}[ \t]+", "", text, flags=re.MULTILINE).replace("**", "")


def parts(brief: dict, sections: dict[str, str]) -> dict[str, str]:
    """The headline promises, so it is checked like the text."""
    standfirst = mapping(brief.get("article")).get("standfirst")
    head = "\n\n".join(t for t in (brief.get("title"), standfirst) if is_filled(t))
    return {HEADLINE: head} | {i: plain(t) for i, t in sections.items()}


def note_problems(note: dict, part: str, text: str, library: Library) -> list[str]:
    if note.get("part") != part:
        return [f"this note is for '{note.get('part')}'; the part to check is '{part}'"]
    if problems := list_problems(note, ("claims", "rest")):
        return problems
    normalised, spans, claimed = normalise(text), [], []
    problems = []
    for index, claim in enumerate(objects(note["claims"]), 1):
        span = find_normalised(claim.get("quote"), normalised)
        if span is None:
            problems.append(f"claim {index}: {_NOT_THERE}")
            continue
        claimed.append(span)
        problems += _claim_problems(claim, f"claim {index}", library)
    for index, item in enumerate(objects(note["rest"]), 1):
        span = find_normalised(item.get("quote"), normalised)
        if span is None or not is_filled(item.get("why")):
            problems.append(f"rest {index}: {_NOT_THERE}, or 'why' is empty")
            continue
        spans.append(span)
        if NUMBER.search(normalised[slice(*span)]):
            problems.append(f"rest {index}: it holds a number, so it is a claim")
    if problems:
        return problems
    return _skipped(text, normalised, claimed + spans) + _loose_numbers(normalised, claimed)


_NOT_THERE = f"the quote is not in the article word for word ({MIN_QUOTE_CHARS} characters or more)"


def _claim_problems(claim: dict, where: str, library: Library) -> list[str]:
    verdict = claim.get("verdict")
    if verdict not in VERDICTS:
        return [f"{where}: 'verdict' is one of {', '.join(VERDICTS)}"]
    problems = [] if verdict == "supported" or is_filled(claim.get("why")) \
        else [f"{where}: '{verdict}' needs 'why'"]
    if verdict == "unsupported":
        return problems
    problems += library.evidence_problems(claim.get("evidence"), where)
    if problems or verdict != "supported" or is_filled(claim.get("how")):
        return problems
    evidence = " ".join(normalise(e["quote"]) for e in claim["evidence"])
    if missing := sorted(_numbers(str(claim["quote"])) - _numbers(evidence)):
        problems.append(f"{where}: the evidence does not hold {', '.join(missing)}; quote where it "
                        "says so, or give the sum or the conversion in 'how'")
    for speech in _speeches(str(claim["quote"])):
        if normalise(speech).strip(" .,;:") not in evidence:
            problems.append(f"{where}: the words in quotation marks are not in the evidence like "
                            "that; say in 'how' which language they are translated from")
    return problems


def _numbers(text: str) -> set[str]:
    """Only the digits: 1.234,5 and 1,234.5 are one number written in two places."""
    return {re.sub(r"\D", "", hit.group()) for hit in NUMBER.finditer(text)}


def _speeches(text: str) -> list[str]:
    spoken = ("".join(filter(None, hit.groups())) for hit in SPEECH.finditer(text))
    return [s for s in spoken if len(s.split()) >= MIN_SPEECH_WORDS]


def _sentences(text: str, normalised: str) -> list[tuple[int, int]]:
    spans, position = [], 0
    for sentence in SENTENCE_END.split(text):
        wanted = normalise(sentence)
        start = normalised.find(wanted, position) if wanted else -1
        if start >= 0:
            position = start + len(wanted)
            spans.append((start, position))
    return spans


def _skipped(text: str, normalised: str, covered: list[tuple[int, int]]) -> list[str]:
    seen = bytearray(len(normalised))
    for start, end in covered:
        seen[start:end] = b"\x01" * (end - start)
    problems = []
    for start, end in _sentences(text, normalised):
        letters = [i for i in range(start, end) if normalised[i].isalnum()]
        if end - start >= MIN_QUOTE_CHARS and \
                sum(seen[i] for i in letters) < MIN_COVERED * len(letters):
            problems.append(f"not checked: \"{normalised[start:end][:200]}\"")
    return problems


def _loose_numbers(normalised: str, claimed: list[tuple[int, int]]) -> list[str]:
    problems = []
    for hit in NUMBER.finditer(normalised):
        if not any(start <= hit.start() and hit.end() <= end for start, end in claimed):
            around = normalised[max(hit.start() - 40, 0):hit.end() + 40]
            problems.append(f'the number {hit.group()} is in no claim: "{around}"')
    return problems


def load(root: Path, checked: dict[str, str], library: Library) -> dict[str, dict | None]:
    """The note of each part, or None when it is missing, old or damaged."""
    return {part: _read_note(root / CHECKS / f"{part}.json", part, text, library)
            for part, text in checked.items()}


def _read_note(path: Path, part: str, text: str, library: Library) -> dict | None:
    try:
        record = read_object(path)
        if record.get("text_hash") != text_hash({part: text}):
            return None
        note = mapping(record.get("note"))
        return None if note_problems(note, part, text, library) else note
    except (BadInput, *WRONG_SHAPE):
        return None


def add_note(root: Path, part: str, text: str, raw: dict, library: Library) -> list[str]:
    """Save the note of one part and return what is wrong in the article."""
    note = _tidy(raw)
    if problems := note_problems(note, part, text, library):
        raise BadInput("The note was not saved. Fix it and send it again.", problems)
    write_object(root / CHECKS / f"{part}.json",
                 {"format": 1, "text_hash": text_hash({part: text}), "note": note})
    return faults(note)


def _tidy(raw: dict) -> dict:
    def item(value: object, fields: tuple[str, ...]) -> object:
        return {f: value[f] for f in fields if f in value} if isinstance(value, dict) else value
    note = {"part": raw.get("part")}
    for name, fields in (("claims", ("quote", "verdict", "evidence", "why", "how")),
                         ("rest", ("quote", "why"))):
        value = raw.get(name)
        note[name] = [item(i, fields) for i in value] if isinstance(value, list) else value
    return note


def faults(note: dict) -> list[str]:
    return [f"{note['part']}: {c['verdict']}, \"{c['quote']}\" ({c['why']})" + "".join(
            f" Source {e['source']}: \"{e['quote']}\"." for e in c.get("evidence") or ())
            for c in note["claims"] if c["verdict"] != "supported"]


def problems(notes: dict[str, dict | None]) -> list[str]:
    unread = [f"{part}: nobody has checked it as it is now; a micerv-checker does it "
              "(`micerv verify next`)" for part, note in notes.items() if note is None]
    return unread + [fault for note in notes.values() if note for fault in faults(note)]


def warnings(notes: dict[str, dict | None], dossier: dict) -> list[str]:
    """What is supported only by somebody who tells it, not by who measured or said it."""
    primary = {str(s.get("id")) for s in objects(dossier.get("sources"))
               if s.get("primary") is True} | {"author"}
    return [f"{part}: only a secondary source supports \"{c['quote']}\""
            for part, note in notes.items() if note for c in note["claims"]
            if c["verdict"] == "supported"
            and not any(str(e["source"]) in primary for e in c["evidence"])]
