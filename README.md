# MiCerv

[![ci-fast](https://github.com/acpdk/micerv/actions/workflows/ci-fast.yml/badge.svg)](https://github.com/acpdk/micerv/actions/workflows/ci-fast.yml)
[![ci-full](https://github.com/acpdk/micerv/actions/workflows/ci-full.yml/badge.svg)](https://github.com/acpdk/micerv/actions/workflows/ci-full.yml)

Write literature and articles with AI, from something true of yours to a finished text, with a reader bot
that checks it the way a playthrough bot checks a game.

> **Almost all of MiCerv was written by large language models.** It is young: read
> [the state](#state) before relying on it.

A model writes correct prose with ease. It is bad at being someone, at remembering on page thirty
what it said on page two, and at judging its own work. MiCerv takes the approach of
[ForjIA](https://github.com/acpdk/forjia), which does this for games:

- **Soul first.** It starts from a true thing of yours, discards the five obvious options of every
  key choice and fixes the voice before the first sentence.
- **Born in its language, not translated.** Each work fixes its place before the first sentence: who
  says which "you" to whom, how a story is told there, whose slang it is, and the phrases a
  translation would use, which are then vetoed. The reader bot reports what nobody there would say.
- **Enforced order.** Prose is refused until its design passes, and every scene but the first until
  that first scene makes a stranger want the next. The files decide the stage, not the model.
- **A memory of the work.** After each scene an archivist writes down what became true, and a program
  compares it: facts, ages, days of the week, who is where and who knows each secret. The next scene waits
  until nothing contradicts.
- **An article says what its sources say.** The sources are saved before the plan, and a checker who wrote
  nothing of it sorts every sentence against them, headline included. A program refuses skipped
  sentences, quotes that nobody said, figures that do not match and links nobody read.
- **Whoever writes does not judge.** The researcher, the writer, the archivist, the checker, the reader, the
  guardian and the editor are different agents.
- **Evidence, not opinions.** Every finding carries exact quotes, and a program refuses the ones
  that are not in the text.

## The reader bot

It reads scene by scene without seeing the plan. It writes down the facts, the questions that open
and close, how much it wants to go on and where it would stop. `micerv` compares its facts with each
other, so a contradiction that the reader wrote down without noticing also comes out.

First measure, by a mid-tier model on short stories with faults planted on purpose: all six errors of
fact in each of three readings, and all six phrases that sound foreign in each of four (Spanish and
French). Those are three short stories, not proof for a novel or for a language with few texts. The
numbers and their limits: [docs/calibration.md](docs/calibration.md).

## Install

It needs [uv](https://docs.astral.sh/uv/), and [Claude Code](https://code.claude.com/docs) for the
enforced order.

```sh
uv tool install git+https://github.com/acpdk/micerv
claude plugin marketplace add acpdk/micerv
claude plugin install micerv@micerv
```

Then open Claude Code in an empty folder and say what you want to tell:

> Quiero escribir un relato sobre la báscula que mi abuelo ajustaba cada enero.

Another agent can use the folders in `skills/` and the `micerv` command, without the hooks that
refuse steps.

## Commands

| Command | What it does |
|---|---|
| `micerv init [--kind blog-post\|press-article]` | Writes a blank `work.json` |
| `micerv flow next` | Says which stage is next and what it lacks |
| `micerv check brief\|soul\|outline\|memory\|prose` | Checks one part of a story |
| `micerv check brief\|dossier\|plan\|facts\|prose` | Checks one part of an article |
| `micerv source fetch URL`, `add FILE` | Saves a source; `list`, `find WORDS` and `read ID` look in them |
| `micerv verify next\|note` | The checker, part by part |
| `micerv memory next\|note` | The archivist, scene by scene |
| `micerv memory brief SCENE`, `about NAME` | What the text has said, for whoever writes on |
| `micerv read start\|next\|note\|report` | The reader bot, step by step |
| `micerv read run ID --command "..."` | The same with any command that runs a model |
| `micerv duel start OLD NEW` | Two versions, judged blind in both orders |
| `micerv judge` | Saves the guardian's verdict |
| `micerv calibrate ID KEY` | Scores a reading against planted errors |
| `micerv export` | Markdown and EPUB; for an article, Markdown, HTML and the record of what was checked |

Every command answers with one JSON object and exits with 0 (passes), 1 (problems) or 2 (bad input);
a command that does not exist gets the usual help text.

## State

Version 0.1. It finishes **short stories** (1,000 to 15,000 words), **blog posts** (400 to
4,000) and **press articles** (250 to 3,000) in **any
language and variety** (`es-MX`, `pt-BR`, `ar-EG`, `quz`...). Spanish, English, Portuguese, French, Italian
and German also have lists that the program checks. No native speaker has reviewed them yet.
Novels, scripts and papers are in the [roadmap](docs/roadmap.md), not in the code. One
story of about 12,800 words has been made with it, and no person has read it yet. A text whose checks all pass holds
together; that it is good is for its readers to say. Every known gap is in
[Known debt](docs/debt.md).

## Structure

| Path | What |
|---|---|
| `skills/`, `agents/`, `hooks/` | What the agent reads, the roles, and the enforced steps |
| `src/micerv/` | The command: `reader/`, `memory/`, `article/`, `flow/` and the checks |
| `evals/calibration/` | Stories with planted errors |
| `docs/` | [Foundations](docs/FOUNDATIONS.md), [guarantees](docs/guarantees.md), debt, roadmap, dependencies |

## Develop

```sh
uv sync
uv run python scripts/ci.py fast   # what the ci-fast check runs
```

See [CONTRIBUTING.md](CONTRIBUTING.md).

## License

[Apache License 2.0](LICENSE). Keep the [NOTICE](NOTICE) file in what you distribute. The texts you
write with MiCerv are not part of it.
