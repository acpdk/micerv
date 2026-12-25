"""Every sentence of an article, checked by someone who did not write it.

The program cuts the text into numbered sentences. The checker says what each one claims and quotes
the source. A note is refused if it skips a sentence, quotes what no source says, or lets through a
number or somebody's words that the quotes do not hold.
"""

from __future__ import annotations

from pathlib import Path

from micerv.article import sentences
from micerv.article.sources import AUTHOR, Library
from micerv.design import HEADLINE, headline, is_filled, list_problems, mapping, objects
from micerv.envelope import WRONG_SHAPE, BadInput
from micerv.quotes import normalise
from micerv.work import STATE_DIR, read_object, text_hash, write_object

CHECKS = f"{STATE_DIR}/checks"
VERDICTS = ("supported", "beyond", "false", "unsupported")
CLAIM_FIELDS = ("says", "verdict", "evidence", "why", "sum", "translated")
MAX_CLAIMS = 50  # in one sentence
TASK = """\
Check this part of an article as if you wanted to catch its author in a mistake. You did not write
it. `sentences` holds it cut and numbered. Answer with one JSON object with exactly these keys:

{"part": "<the id given here>", "sentences": [{"n": 1, "claims": [...], "not_a_claim": ""}]}

Every sentence is there once, in order, headings too. "claims" holds everything in it that could be
true or false: facts, numbers, dates, names, titles, causes, comparisons ("the first", "most"), who
said what. A sentence that states three things has three claims: the one at the end, after
"although" or "because", is where mistakes hide. Each claim has:

- "says": the claim in a few words, complete by itself: who, where and when, also when the text
  leaves them to the sentence before.
- "verdict":
  - "supported": the source says that, as much as that, about the same time and place.
  - "beyond": the source says less: a possibility told as certain, some as all, an old figure as
    of today, two things together as cause and effect, or a context that changes the sense.
  - "false": a source says otherwise.
  - "unsupported": no saved source says it.
- "evidence": [{"source", "quote"}], the words of the source, copied exactly (12 characters or
  more, unless it is a date), for every verdict but "unsupported" ([]). Use the primary source when
  there is one. The source "author" is what the person says they saw or did.
- "why": what is wrong, for every verdict but "supported".
- "sum": only when a number of the sentence is not in the evidence as written: the sum, the
  conversion, or the words in which the source gives it.
- "translated": only when words in quotation marks are not in the evidence as written: the language
  they were said in, after checking the translation.

"not_a_claim" says why the sentence states nothing checkable, only when "claims" is []: an opinion
marked as the author's, a question, advice, a link between ideas, what the article says of its own
search. What "everybody knows" is a claim.

Look in the sources with `micerv source find WORDS` and `micerv source read ID`. If a claim is
important and the sources saved are not enough, find another one and save it (`micerv source fetch
URL`). Do not judge from memory: what you know without a source is "unsupported"."""


def parts(brief: dict, sections: dict[str, str]) -> dict[str, str]:
    """The headline promises, so it is checked like the text."""
    return {HEADLINE: headline(brief)} | {i: sentences.plain(t) for i, t in sections.items()}


def numbered(text: str) -> list[dict]:
    return [{"n": n, "text": s.text} for n, s in enumerate(sentences.split(text), 1)]


def note_problems(note: dict, part: str, text: str, library: Library) -> list[str]:
    if note.get("part") != part:
        return [f"this note is for '{note.get('part')}'; the part to check is '{part}'"]
    if problems := list_problems(note, ("sentences",)):
        return problems
    cut, answers = sentences.split(text), note["sentences"]
    if [a.get("n") for a in answers] != list(range(1, len(cut) + 1)):
        return [f"'sentences' holds the {len(cut)} sentences, each one once and in order, by 'n'"]
    problems = []
    for sentence, answer in zip(cut, answers, strict=True):
        problems += _answer_problems(sentence.text, answer, library)
    return problems or _speech_problems(text, cut, answers)


def _answer_problems(text: str, answer: dict, library: Library) -> list[str]:
    where = f"sentence {answer['n']}"
    if problems := list_problems(answer, ("claims",), f"{where}: "):
        return problems
    claims = answer["claims"]
    if len(claims) > MAX_CLAIMS:
        return [f"{where}: at most {MAX_CLAIMS} claims"]
    if not claims:
        return _opinion_problems(text, answer, where)
    problems = [p for index, claim in enumerate(claims, 1)
                for p in _claim_problems(claim, f"{where}, claim {index}", library)]
    if problems or any(c["verdict"] != "supported" or is_filled(c.get("sum")) for c in claims):
        return problems
    held = {n for quote in _quotes(claims) for n in sentences.numbers(quote)}
    missing = sorted(sentences.numbers(text) - held)
    return [f"{where}: the evidence does not hold {', '.join(missing)}; quote where it says so, or "
            "give the sum or the conversion in 'sum'"] if missing else []


def _opinion_problems(text: str, answer: dict, where: str) -> list[str]:
    if not is_filled(answer.get("not_a_claim")):
        return [f"{where}: it has no claims, and 'not_a_claim' does not say why"]
    if sentences.numbers(text) and not text.rstrip("\"»”’')]」』").endswith(("?", "？", "؟")):
        return [f"{where}: it holds a number, so it claims something"]
    return []


def _claim_problems(claim: dict, where: str, library: Library) -> list[str]:
    problems = [] if is_filled(claim.get("says")) else [f"{where}: 'says' is empty"]
    verdict = claim.get("verdict")
    if verdict not in VERDICTS:
        return [*problems, f"{where}: 'verdict' is one of {', '.join(VERDICTS)}"]
    if verdict != "supported" and not is_filled(claim.get("why")):
        problems.append(f"{where}: '{verdict}' needs 'why'")
    return problems if verdict == "unsupported" else \
        problems + library.evidence_problems(claim.get("evidence"), where)


def _quotes(claims: list[dict]) -> list[str]:
    return [e["quote"] for c in claims if c["verdict"] == "supported" for e in c["evidence"]]


def _speech_problems(text: str, cut: list[sentences.Sentence], answers: list[dict]) -> list[str]:
    """Words in quotation marks may go over several sentences: each piece is in one quote."""
    problems = []
    for start, end in sentences.speeches(text):
        for sentence, answer in zip(cut, answers, strict=True):
            piece = normalise(text[max(start, sentence.start):min(end, sentence.end)]).strip(
                " .,;:!?¡¿…\"'")
            claims = answer["claims"]
            if not piece or any(c["verdict"] != "supported" or is_filled(c.get("translated"))
                                for c in claims):
                continue
            if not any(piece in normalise(quote) for quote in _quotes(claims)):
                problems.append(f"sentence {answer['n']}: no quote of its evidence holds the words "
                                f"in quotation marks, \"{piece[:200]}\"; quote them where they "
                                "were said, or say in 'translated' from which language they come")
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
        if note_problems(note, part, text, library):
            return None
    except (BadInput, *WRONG_SHAPE):
        return None
    return _with_text(note, text)


def _with_text(note: dict, text: str) -> dict:
    """The words of each sentence come from the text, not from the record."""
    return {**note, "sentences": [{**answer, "text": sentence.text} for answer, sentence in
                                  zip(note["sentences"], sentences.split(text), strict=True)]}


def add_note(root: Path, part: str, text: str, raw: dict, library: Library) -> list[str]:
    """Save the note of one part and return what is wrong in the article."""
    note = _tidy(raw)
    if problems := note_problems(note, part, text, library):
        raise BadInput("The note was not saved. Fix it and send it again.", problems)
    write_object(root / CHECKS / f"{part}.json",
                 {"format": 1, "text_hash": text_hash({part: text}), "note": note})
    return faults(_with_text(note, text))


def _tidy(raw: dict) -> dict:
    def kept(value: object, fields: tuple[str, ...]) -> object:
        return {f: value[f] for f in fields if f in value} if isinstance(value, dict) else value

    def answer(value: object) -> object:
        clean = kept(value, ("n", "claims", "not_a_claim"))
        if isinstance(clean, dict) and isinstance(clean.get("claims"), list):
            clean["claims"] = [kept(c, CLAIM_FIELDS) for c in clean["claims"]]
        return clean
    given = raw.get("sentences")
    return {"part": raw.get("part"),
            "sentences": [answer(a) for a in given] if isinstance(given, list) else given}


def claims(notes: dict[str, dict | None]) -> list[tuple[str, dict, dict]]:
    """Part, sentence and claim, in the order of the text."""
    return [(part, answer, claim) for part, note in notes.items() if note
            for answer in note["sentences"] for claim in answer["claims"]]


def faults(note: dict) -> list[str]:
    return [f"{part}: {c['verdict']}, \"{answer['text']}\" ({c['why']})" + "".join(
            f" Source {e['source']}: \"{e['quote']}\"." for e in c.get("evidence") or ())
            for part, answer, c in claims({note["part"]: note}) if c["verdict"] != "supported"]


def problems(notes: dict[str, dict | None]) -> list[str]:
    unread = [f"{part}: nobody has checked it as it is now; a micerv-checker does it "
              "(`micerv verify next`)" for part, note in notes.items() if note is None]
    return unread + [fault for note in notes.values() if note for fault in faults(note)]


def warnings(notes: dict[str, dict | None], dossier: dict) -> list[str]:
    """What rests only on somebody who tells it, or on what the brief says the person lived."""
    primary = {str(s.get("id")) for s in objects(dossier.get("sources"))
               if s.get("primary") is True}
    found = []
    for part, _, claim in claims(notes):
        used = {str(e["source"]) for e in claim["evidence"] or ()}
        if claim["verdict"] != "supported" or used & primary:
            continue
        found.append(f"{part}: only the person's own word supports \"{claim['says']}\"; ask them"
                     if AUTHOR in used else
                     f"{part}: only a secondary source supports \"{claim['says']}\"")
    return found
