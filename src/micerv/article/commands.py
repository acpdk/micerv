"""The commands `micerv source` and `micerv verify`."""

from __future__ import annotations

import argparse
from collections.abc import Callable
from pathlib import Path

from micerv.article import page, sources, verify
from micerv.console import stdin_object, work_root
from micerv.envelope import BadInput, Envelope
from micerv.flow import article, stages
from micerv.work import read_text


def _article() -> stages.Work:
    work = stages.load(work_root())
    if not work.is_article:
        raise BadInput("This is not an article: the 'kind' of work.json is another one.")
    if problems := article.check_brief(work):
        raise BadInput("The brief comes first.", problems)
    return work


def run_source_fetch(args: argparse.Namespace) -> Envelope:
    root = _article().root
    title, text = page.fetch(args.url)
    card = sources.save(root, args.url, title, text, sources.DOWNLOADED)
    return Envelope(True, f"Saved as {card['id']}.", card,
                    next=f"micerv source find WORDS --source {card['id']}")


def run_source_add(args: argparse.Namespace) -> Envelope:
    root = _article().root
    if args.url:
        page.check_form(args.url)
    card = sources.save(root, args.url or "", args.title, read_text(Path(args.file)),
                        sources.EXCERPT if args.excerpt else sources.BY_HAND)
    return Envelope(True, f"Saved as {card['id']}.", card, [
        "The text of this source did not come from MiCerv's own download; the record says so."])


def run_source_list(args: argparse.Namespace) -> Envelope:
    cards = sources.cards(_article().root)
    return Envelope(True, f"{len(cards)} source(s).", {"sources": cards})


def run_source_find(args: argparse.Namespace) -> Envelope:
    found = sources.search(_article().root, args.words, args.source)
    return Envelope(True, f"{len(found)} passage(s).", {"passages": found})


def run_source_read(args: argparse.Namespace) -> Envelope:
    data = sources.read(_article().root, args.id, args.start)
    return Envelope(True, f"Source {args.id}.", data)


def _written() -> tuple[stages.Work, dict[str, str]]:
    work = _article()
    if problems := article.check_draft(work):
        raise BadInput("Every section comes before checking.", problems)
    return work, verify.parts(work.brief, work.scenes)


def run_verify_next(args: argparse.Namespace) -> Envelope:
    work, parts = _written()
    if args.part and args.part not in parts:
        raise BadInput(f"There is no part {args.part!r}.")
    unread = [p for p, note in verify.load(work.root, parts, article.library(work)).items()
              if note is None]
    part = args.part or next(iter(unread), None)
    if part is None:
        return Envelope(True, "Step: done.", {"step": "done"}, next="micerv flow next")
    step = {"step": "part", "task": verify.TASK, "part": part,
            "sentences": verify.numbered(parts[part]),
            "sources": sources.cards(work.root),
            "author_says": work.brief["article"]["first_hand"]}
    return Envelope(True, f"Step: {part}.", step, next="micerv verify note")


def run_verify_note(args: argparse.Namespace) -> Envelope:
    work, parts = _written()
    note = stdin_object()
    part = note.get("part")
    if not isinstance(part, str) or part not in parts:
        raise BadInput(f"There is no part {part!r}.")
    faults = verify.add_note(work.root, part, parts[part], note, article.library(work))
    return Envelope(True, f"Saved. {len(faults)} claim(s) do not stand.", {"faults": faults},
                    next="micerv verify next")


def add_to(commands, add: Callable[..., argparse.ArgumentParser]) -> None:
    source = commands.add_parser("source", help="the sources of an article").add_subparsers(
        required=True)
    add(source, "fetch", run_source_fetch, "download a page or a PDF and save its text", "url")
    by_hand = add(source, "add", run_source_add, "save the text of a source you have in a file",
                  "file")
    by_hand.add_argument("--title", required=True)
    by_hand.add_argument("--url", help="where it is published, if it is")
    by_hand.add_argument("--excerpt", action="store_true", help="the file is only a part of it")
    add(source, "list", run_source_list, "the sources saved")
    find = add(source, "find", run_source_find, "the passages that hold all these words")
    find.add_argument("words", nargs="+")
    find.add_argument("--source", help="look only in this one")
    add(source, "read", run_source_read, "one source, in pieces", "id").add_argument(
        "--from", dest="start", type=int, default=0, help="character to start at")

    check = commands.add_parser("verify", help="every sentence against the sources").add_subparsers(
        required=True)
    add(check, "next", run_verify_next, "the part to check now").add_argument(
        "--part", help="check this one again, although it is up to date")
    add(check, "note", run_verify_note, "save the checker's note (JSON on stdin)")
