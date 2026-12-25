"""The `micerv` command. Every subcommand but `flow hook` prints one JSON envelope."""

from __future__ import annotations

import argparse
import sys
from collections.abc import Callable
from pathlib import Path

from micerv import design, export, guardian, prose
from micerv.article import commands as article_commands
from micerv.article import publish, verify
from micerv.console import state_root, stdin_object, work_root
from micerv.envelope import (
    EXIT_BAD_INPUT,
    EXIT_OK,
    EXIT_PROBLEMS,
    WRONG_SHAPE,
    BadInput,
    Envelope,
    checked,
)
from micerv.flow import article, checks, hooks, stages, story
from micerv.memory import store
from micerv.reader import calibrate, command, duel, report, session
from micerv.work import (
    TEXT_DIR,
    WORK_FILE,
    read_object,
    write_object,
)

BLANK_WORK = {
    "format": 1, "kind": "short-story", "mode": "one-shot",
    "language": "<tag with its place, like es-MX>",
    "title": "<working title>", "author": "", "audience": "<who reads it>", "target_words": 3000,
    "soul": {"seed": "<something true of the person, in their words>",
             "emotion": "<what the reader feels at the end>",
             "odd_rule": "<the one thing that works differently here>"},
}
BLANK_ARTICLE = {
    **{k: v for k, v in BLANK_WORK.items() if k != "soul"}, "target_words": 900,
    "article": {"question": "<what the reader wants to know>", "why": "<why this reader, why now>",
                "first_hand": ["<what the person saw, did or knows, in their words>"]},
}
COMMAND_HELP = ("reads the prompt on stdin and prints the answer; it runs in an empty folder, so "
                "give absolute paths")


def run_init(args: argparse.Namespace) -> Envelope:
    path = Path.cwd() / WORK_FILE
    if path.exists():
        raise BadInput(f"{WORK_FILE} already exists.")
    write_object(path, BLANK_WORK if args.kind == design.STORY else
                 {**BLANK_ARTICLE, "kind": args.kind})
    return Envelope(True, f"Wrote {WORK_FILE}. Fill it with the person's answers.",
                    next="micerv flow next")


CHECKS_OF_A_STORY = {"brief": checks.check_brief, "soul": story.check_soul,
                     "outline": story.check_outline, "memory": store.problems}
CHECKS_OF_AN_ARTICLE = {"brief": checks.check_brief, "dossier": article.check_dossier,
                        "plan": article.check_plan, "facts": article.check_facts}


def run_check(args: argparse.Namespace) -> Envelope:
    work = stages.load(work_root())
    if args.what in ("prose", "memory", "facts") and not work.scenes:
        raise BadInput(f"There are no scenes in {TEXT_DIR}/.")
    if args.what == "prose":
        return _check_prose(work)
    available = CHECKS_OF_AN_ARTICLE if work.is_article else CHECKS_OF_A_STORY
    if args.what not in available:
        raise BadInput(f"This kind of work has: {', '.join(available)}, prose.")
    problems = available[args.what](work)
    warnings = verify.warnings(article.verified(work), work.dossier) \
        if args.what == "facts" and not checks.check_brief(work) else []
    return checked(args.what.capitalize(), problems, warnings=warnings)


def _check_prose(work: stages.Work) -> Envelope:
    if problems := checks.check_brief(work):
        raise BadInput("The brief comes first: it says the language.", problems)
    return checked("Prose", prose.phrase_problems(work.scenes, work.brief["language"], work.style),
                   warnings=prose.warnings(work.scenes, work.brief["language"], work.style))


def _about_the_text(root: Path) -> dict:
    """The tag, the place and people of its language, and for an article who it is for."""
    if not (root / WORK_FILE).is_file():
        return {}
    work = stages.load(root)
    if checks.check_brief(work):
        return {}
    variety = design.mapping(work.style.get("language")).get("variety")
    return {"language": work.brief["language"],
            "variety": variety if design.is_filled(variety) else None,
            "article": {"for": work.brief["audience"], "headline": design.headline(work.brief)}
            if work.is_article else None}


def run_read_start(args: argparse.Namespace) -> Envelope:
    root = state_root()
    about = {"language": args.language} if args.language or args.text else _about_the_text(root)
    data = session.start(root, Path(args.text) if args.text else root / TEXT_DIR, args.reader,
                         args.trial, **about)
    return Envelope(True, f"Reading {data['id']} is open: {len(data['scenes'])} scene(s).", data,
                    next=f"micerv read next {data['id']}")


def run_read_next(args: argparse.Namespace) -> Envelope:
    step = session.next_step(state_root(), args.id)
    then = "report" if step["step"] == "done" else "note"
    return Envelope(True, f"Step: {step['step']}.", step, next=f"micerv read {then} {args.id}")


def run_read_note(args: argparse.Namespace) -> Envelope:
    step = session.add_note(state_root(), args.id, stdin_object())
    return Envelope(True, f"Saved. Next step: {step}.", {"step": step},
                    next=f"micerv read {'report' if step == 'done' else 'next'} {args.id}")


def run_read_run(args: argparse.Namespace) -> Envelope:
    root = state_root()
    while (step := session.next_step(root, args.id))["step"] != "done":
        command.answer_step(args.command, step, lambda note: session.add_note(root, args.id, note))
        print(f"{args.id}: {step.get('scene', step['step'])} read", file=sys.stderr)
    return run_read_report(args)


def run_read_report(args: argparse.Namespace) -> Envelope:
    root = state_root()
    reading = session.load(root, args.id)
    return checked(f"Reading {args.id}", report.problems(reading), report.summary(root, reading))


def run_duel_start(args: argparse.Namespace) -> Envelope:
    duel_id = duel.start(state_root(), Path(args.a), Path(args.b))
    return Envelope(True, f"Duel {duel_id} is open. Use a new reader for each vote.",
                    {"id": duel_id}, next=f"micerv duel next {duel_id}")


def run_duel_next(args: argparse.Namespace) -> Envelope:
    step = duel.next_step(state_root(), args.id)
    then = "result" if step["step"] == "done" else "vote"
    return Envelope(True, f"Step: {step['step']}.", step, next=f"micerv duel {then} {args.id}")


def run_duel_vote(args: argparse.Namespace) -> Envelope:
    step = duel.vote(state_root(), args.id, stdin_object())
    return Envelope(True, f"Saved. Next step: {step}.", {"step": step},
                    next=f"micerv duel {'result' if step == 'done' else 'next'} {args.id}")


def run_duel_run(args: argparse.Namespace) -> Envelope:
    root = state_root()
    while (step := duel.next_step(root, args.id))["step"] != "done":
        command.answer_step(args.command, step, lambda answer: duel.vote(root, args.id, answer))
    return run_duel_result(args)


def run_duel_result(args: argparse.Namespace) -> Envelope:
    data, warnings = duel.result(state_root(), args.id)
    winner = data["winner"]
    return Envelope(True, f"Winner: {winner}." if winner else
                    "No clear winner: the choice changed with the order. Keep the old version.",
                    data, warnings)


def _designed_work() -> stages.Work:
    """The memory is read against the outline, so the outline must be right first."""
    work = stages.load(work_root())
    if work.is_article:
        raise BadInput("The memory is for stories; an article has `micerv verify`.")
    for check in (story.check_soul, story.check_outline):
        if problems := check(work):
            raise BadInput("The design comes first.", problems)
    return work


def run_memory_next(args: argparse.Namespace) -> Envelope:
    work = _designed_work()
    step = store.next_step(work, args.scene)
    then = "flow next" if step["step"] == "done" else "memory note"
    return Envelope(True, f"Step: {step['step']}.", step, next=f"micerv {then}")


def run_memory_note(args: argparse.Namespace) -> Envelope:
    work = _designed_work()
    problems = store.add_note(work, stdin_object())
    return Envelope(True, f"Saved. The memory finds {len(problems)} contradiction(s).",
                    {"contradictions": problems}, next="micerv memory next")


def run_memory_about(args: argparse.Namespace) -> Envelope:
    work = _designed_work()
    facts = store.about(work, args.subject)
    return Envelope(True, f"{len(facts)} fact(s) about {args.subject}.", {"facts": facts})


def run_memory_brief(args: argparse.Namespace) -> Envelope:
    work = _designed_work()
    data = store.briefing(work, args.scene)
    return Envelope(True, f"What the text says before {args.scene}.", data)


def run_judge(args: argparse.Namespace) -> Envelope:
    root = work_root()
    verdict_id = guardian.record(root, stages.load(root).judged, stdin_object())
    return Envelope(True, f"Verdict {verdict_id} saved.", {"id": verdict_id},
                    next="micerv flow next")


def run_calibrate(args: argparse.Namespace) -> Envelope:
    root = state_root()
    reading = session.load(root, args.id)
    result = calibrate.score(reading, read_object(Path(args.key)),
                             session.unchanged_scenes(root, reading))
    return Envelope(True, f"Found {len(result['found'])} of {result['planted']} planted errors, "
                    f"{len(result['false_alarms'])} false alarm(s).", result)


def run_export(args: argparse.Namespace) -> Envelope:
    root = work_root()
    work = stages.load(root)
    finished = stages.is_past(work, "guardian")
    if not args.draft and not finished:
        stage, problems = stages.evaluate(work)
        return checked(f"Export refused, stage {stage.id} fails (--draft exports anyway)", problems)
    if checks.check_brief(work) or not work.scenes:
        raise BadInput("Export needs a valid work.json and at least one scene.")
    warnings = ["This is a draft: not every check passes."] if not finished else []
    if work.is_article:
        notes = article.verified(work)
        files = publish.build(work, notes)
        warnings += verify.warnings(notes, work.dossier)
    else:
        files = export.build(root, work.brief, work.scenes)
    return Envelope(True, "Exported.", {"files": files}, warnings)


def run_flow_next(args: argparse.Namespace) -> Envelope:
    stage, problems = stages.evaluate(stages.load(work_root()))
    if stage is None:
        return Envelope(True, "Every stage passes: the work is finished.")
    return Envelope(False, f"Stage {stage.id}: {stage.title}.",
                    {"stage": stage.id, "skill": stage.skill, "do": stage.do,
                     "problems": problems})


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="micerv", description="Write stories and articles with "
                                     "AI: enforced steps and a reader bot that quotes its "
                                     "findings.")
    commands = parser.add_subparsers(required=True)

    def add(group, name: str, run: Callable[[argparse.Namespace], Envelope], text: str,
            *arguments: str) -> argparse.ArgumentParser:
        sub = group.add_parser(name, help=text, description=text)
        for argument in arguments:
            sub.add_argument(argument)
        sub.set_defaults(run=run)
        return sub

    add(commands, "init", run_init, "write a blank work.json here").add_argument(
        "--kind", choices=tuple(design.KIND_WORDS), default=design.STORY)
    add(commands, "check", run_check, "check one part of the work").add_argument(
        "what", choices=(*dict.fromkeys((*CHECKS_OF_A_STORY, *CHECKS_OF_AN_ARTICLE)), "prose"))
    add(commands, "judge", run_judge, "save the guardian's verdict (JSON on stdin)")
    add(commands, "calibrate", run_calibrate,
        "score a reading against errors planted on purpose", "id", "key")
    add(commands, "export", run_export, "build the finished files in build/").add_argument(
        "--draft", action="store_true", help="export although a check fails")

    memory = commands.add_parser("memory", help="what the text has made true").add_subparsers(
        required=True)
    add(memory, "next", run_memory_next, "the scene the archivist reads now").add_argument(
        "--scene", help="read this one again, although its note is up to date")
    add(memory, "note", run_memory_note, "save the archivist's note (JSON on stdin)")
    add(memory, "about", run_memory_about, "all the text says of a person or thing", "subject")
    add(memory, "brief", run_memory_brief, "what the writer of a scene must respect", "scene")

    article_commands.add_to(commands, add)

    read = commands.add_parser("read", help="the reader bot").add_subparsers(required=True)
    start = add(read, "start", run_read_start, "open a reading of the text as it is now")
    start.add_argument("--reader", default="reader", help="who reads, for the record")
    start.add_argument("--text", help="folder of scenes, default the work's text/")
    start.add_argument("--language", help="its tag, like es-MX; default the work's")
    start.add_argument("--trial", action="store_true", help="read only the first scene")
    add(read, "next", run_read_next, "what the reader reads now", "id")
    add(read, "note", run_read_note, "save the reader's note (JSON on stdin)", "id")
    add(read, "report", run_read_report, "the problems of a finished reading", "id")
    add(read, "run", run_read_run, "do the whole reading with an outside command",
        "id").add_argument("--command", required=True,
                           help=COMMAND_HELP)

    duels = commands.add_parser("duel", help="two versions, judged blind").add_subparsers(
        required=True)
    add(duels, "start", run_duel_start, "open a duel between two files or folders", "a", "b")
    add(duels, "next", run_duel_next, "what the judge reads now", "id")
    add(duels, "vote", run_duel_vote, "save the vote (JSON on stdin)", "id")
    add(duels, "result", run_duel_result, "who won in both orders", "id")
    add(duels, "run", run_duel_run, "do both votes with an outside command", "id").add_argument(
        "--command", required=True, help=COMMAND_HELP)

    flow = commands.add_parser("flow", help="the enforced steps").add_subparsers(required=True)
    add(flow, "next", run_flow_next, "the one stage to do now")
    flow.add_parser("hook", help="answer an agent hook (its JSON on stdin)").add_argument(
        "--event", required=True, choices=hooks.EVENTS)
    return parser


def main(argv: list[str] | None = None) -> int:
    for stream in (sys.stdin, sys.stdout, sys.stderr):
        if hasattr(stream, "reconfigure"):
            # Windows consoles default to a legacy code page, and a file name may not be UTF-8.
            stream.reconfigure(encoding="utf-8", errors="backslashreplace")
    args = build_parser().parse_args(argv)
    if hasattr(args, "event"):
        print(hooks.run(args.event, sys.stdin.buffer.read().decode("utf-8-sig", "replace")), end="")
        return EXIT_OK
    try:
        envelope = args.run(args)
    except BadInput as error:
        print(Envelope(False, error.summary, {"problems": error.problems}).to_json())
        return EXIT_BAD_INPUT
    except OSError as error:
        print(Envelope(False, f"File error: {error}").to_json())
        return EXIT_BAD_INPUT
    except WRONG_SHAPE as error:
        print(Envelope(False, "A file or an answer does not have the shape it should: "
                       f"{type(error).__name__}, {error}").to_json())
        return EXIT_BAD_INPUT
    print(envelope.to_json())
    return EXIT_OK if envelope.ok else EXIT_PROBLEMS


if __name__ == "__main__":
    sys.exit(main())
