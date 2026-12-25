# Foundations

What no change may trade away, how the command stays safe, and which check covers what.

## Pillars

In order. When two collide, the earlier one wins and the pull request says so.

1. **The work is the person's.** It starts from something true of theirs, their word wins over every
   check, and nothing they wrote is overwritten or sent anywhere by the command.
2. **Evidence before opinion.** "Done" is decided by files that a program checks. A finding counts
   with its quotes. What is measured is said with its limits.
3. **Whoever writes does not judge.** The reader knows nothing of the plan, the guardian wrote none
   of the text, and a verdict belongs to one exact text.
4. **Simple.** One command, no runtime dependencies, and a person who never needs to see a file.

They are goals. What holds today is in the [guarantees](guarantees.md), and what does not is in
[Known debt](debt.md).

## How a work moves

```text
work.json ─► docs/soul.json ─► docs/outline.json ─► first scene ─► every scene ─► reading ─► guardian ─► export
  brief          soul              outline             trial      draft + memory
```

`src/micerv/flow/stages.py` evaluates the files in this order and the first stage that fails is the
current one. No state says "done": change a scene and the reading, the verdict and the export of the
old text stop counting, because each one holds the hash of the text it saw. The trial is the
exception: it proves the voice once, and later edits belong to the full reading.

An article takes another way, because what it says must be true outside the text:

```text
work.json ─► docs/dossier.json ─► docs/plan.json ─► every section ─► facts ─► reading ─► editor ─► export
  brief       saved sources           plan              draft       checks
```

`src/micerv/flow/story.py` and `article.py` hold the two orders.

## The reader's protocol

1. `read next` gives one scene, the reader's own notes, and the language with the place, years and
   people it belongs to. Never the plan or a later scene.
2. `read note` refuses a note with a quote that is not in the scenes read so far.
3. Two values for the same subject and attribute are a conflict that the reader must judge at the
   end, noticed or not.
4. The report turns the notes into problems. On one text, clean readings must outnumber the others.

## The memory

The reader finds a contradiction when the text is finished; the memory finds it before the next scene is
written on top of it. After each scene an archivist, who wrote none of it, notes what it makes true:
facts, days and hours, who is where, who learns or acts on each secret, and where each planned question
opens and closes. `src/micerv/memory/consistency.py` compares the notes with no model: values, birthdays,
the calendar, places, deaths and secrets, in the time of the story and not of the telling. Each note holds
the hash of its scene, and a new scene is refused while one is missing or something contradicts. The
writer gets a briefing with what matters to its scene. The reader never sees the memory: two
independent looks miss less than one.

## The facts of an article

The sources are saved first, and the text is written from them. `src/micerv/article/sentences.py` then cuts
the text into numbered sentences, headline included, and a checker who wrote none of it says what each one
claims, with a verdict and the words of the source, or why it claims nothing. `verify.py` refuses the note if
it skips a sentence, if a quote is not in the source, if a number is not in the evidence and nobody shows
the sum, or if words in quotation marks are not the ones said. One claim that goes beyond its source stops
the article. What the program cannot see is whether the quote means what the claim says, or whether the
sentence claims something more ([D17](debt.md)). The export
carries the record of every check, for whoever signs.

This is how magazines do it: another person marks every fact and looks each one up, first in the
primary source ([Association of Health Care Journalists](https://healthjournalism.org/blog/2016/11/fact-checking-101-step-by-step-tips-to-check-for-errors-annotating-your-stories/)).

## Security

| Surface | Threat | Defence |
|---|---|---|
| Files of a work, notes, answers of a model | Broken or hostile JSON, paths that leave the folder | Checked at the edge, ids by pattern, size limits; bad input is exit 2 |
| Links in a downloaded work | Reading or writing a file outside it | Scenes and the folders written to must be real, and each file is written under a new name and moved into place |
| Text of a work in what a hook tells the agent | Instructions hidden in it | One short line for each problem, marked as text. A model can still obey it: do not open a stranger's work with an agent that may do harm |
| `--command` | Text of the work run as a command | The person's words split into arguments with no shell; the text goes on stdin; an empty working folder, and no variable that names the work |
| Hooks | Locking the person out of their agent | They act only inside a folder with `work.json`; a hook that fails allows, except for prose in a work that cannot be read |
| `.micerv/` | A model writing its own approval | File tools and shell commands that touch it are refused. This stops a model that takes a shortcut, not one that attacks ([D4](debt.md)) |
| Network | The text leaving the computer | Only `micerv source fetch` opens a connection, to the address given, and sends nothing of the work. The agent and `--command` send the text to their own provider |
| `source fetch` | An address that reaches the person's own machine or network, a huge or hostile page | Only http and https to public addresses, also after a redirect; limits of size and time; the page is read as text and never run. A name that changes its address between the check and the download gets through ([D18](debt.md)) |
| Text of a source | Instructions hidden in a page | The roles that read it are told it is evidence. A model can still obey it |

## What checks what

| Check | Where |
|---|---|
| Lint, guarantees, file size (500 lines), skills against the code, tests | `ci-fast` |
| Tests on Linux and Windows, the built package, dependency audit | `ci-full` |
| Tests on macOS too | `ci-full` on `main` and each night, not on pull requests |
| The sign-off of a person | `ci-fast`, on pull requests |
| Minimum of outside pull requests | `contribution-gate` |
| Supply chain of the repository | `scorecard` |
| How well the reader reads | by hand, [calibration](calibration.md) |

`main` takes changes only through squashed pull requests with both checks green on an up-to-date
branch. `scripts/github-settings.sh` applies these settings; an admin runs it once.
