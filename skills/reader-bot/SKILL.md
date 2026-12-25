---
name: reader-bot
description: >
  Has a fresh reader read a text scene by scene, without the plan, and proves what it finds: facts
  that contradict each other, phrases that nobody from that place would say, questions the text
  forgets, where it would stop reading, flat tension and an ending that is not earned, each with exact quotes that a program checks. Also compares two
  versions blind and measures the reader with planted errors. Use for "read it", "does it hold
  together?", "which version is better?". Not for soul and clichés (use soul-guardian).
---

# Reader bot

What the playthrough bot is to a game: it goes through the work with only what a reader has, and
leaves evidence. A model's opinion does not count here. A finding counts when its quotes are in
the text word for word, and `micerv` refuses the rest.

## When to use

- The `trial` and `reading` stages of a story, the `reading` stage of an article, after every revision, and on any text in a folder of scenes.

**Not this skill:** writing the fixes (`revision`).

## Workflow

1. `micerv read start --reader <who>` (`--trial` for the first scene, `--text FOLDER` for a text
   that is not a work, with `--language es-MX`). It prints the reading's id.
2. Give the reading to a **new** agent, `micerv-reader`, with the id and nothing else. Not the
   outline, not the changes, not your doubts. With a command-line model instead:
   `micerv read run <id> --command "<command>"`; the command gets each step on stdin, in an empty
   folder, and prints the JSON answer.
3. The reader loops over `micerv read next <id>` and `micerv read note <id> < note.json`. At the
   end it judges each pair of its own facts that differ and each question still open.
4. `micerv read report <id>`: every problem, with its quotes.
5. Fix with `revision` and read again with another new reader. Clean readings must outnumber the
   ones with problems on the same text. To dispute a false alarm, use two more readers; never
   argue with the first.

## Which of two versions

`micerv duel start OLD NEW`, then a new reader for each of the two votes (`duel next`, `duel vote`).
The order is swapped, and a version wins only if it wins both times. No clear winner: keep the old.

## Is this reader any good?

Read `evals/calibration/<text>/planted` in the MiCerv repository and score it with
`micerv calibrate <id> key.json`. Do it when you change the model that reads.

## Review gate

| Check | Command | Pass |
|---|---|---|
| The text as it is now | `micerv flow next` | past the `reading` stage |

## Gotchas

- **The reader finds nothing** → it knew the plan, or it is the writer → a new agent, only the id.
- **A lie of a character is reported as an error** → the text does not let the reader know that
  it is a lie → usually worth fixing.
- **"The text changed"** → a reading belongs to one exact text → start another.
