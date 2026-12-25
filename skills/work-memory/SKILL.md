---
name: work-memory
description: >
  Keeps the memory of a MiCerv work: after each scene, a fresh archivist writes down what the text made
  true (facts, days and hours, ages, who is where, who knows which secret, which questions opened and
  closed), each with its quote, and a program finds the contradictions. Also gives the writer of the
  next scene what must be respected. Use in the draft stage, after changing any scene, or for "does
  this contradict something?", "what have we said about her?". Not for judging whether the text is good
  (use reader-bot) or for fixing it (use revision).
---

# Work memory

A long text contradicts itself about things that were said far away. The memory holds them outside
the head of whoever writes, and a program, not an opinion, compares them. The outcome is one note for
each scene, tied to its exact words: change the scene and its note no longer counts.

## When to use

- In the `draft` stage, after each scene and before the next one.
- After a revision, for the scenes that changed.
- To ask what the text says of a person, a place or a thing.

**Not this skill:** how the text feels to someone who does not know it (`reader-bot`).

## Workflow

1. Send a **new** `micerv-archivist` with only the folder of the work. The writer never records its own
   scene: it writes down what it meant and not what it wrote.
2. The archivist loops over `micerv memory next` (one scene, what is known and the task) and
   `micerv memory note < note.json` until the step is `done`.
3. Read what `micerv check memory` lists. Each contradiction has both sides with their quotes:
   - The text is wrong → `revision`, then the archivist reads the changed scene again.
   - The story tells the change, and the note did not say so → a new archivist reads that scene again:
     `micerv memory next --scene <id>`.
   - The outline planned a question the text does not hold → the text or the outline changes.
4. Before the next scene the writer runs `micerv memory brief <scene id>`, and
   `micerv memory about "<name>"` for anything else it wants to mention.

## What the program compares

| What | How |
|---|---|
| The same thing with two values | Same subject, attribute and time, with no word of the change |
| Ages and births | There must be a birthday that fits all of them |
| Days of the week | Against the calendar, from 1927 on |
| Someone in two places | Same day, hours that overlap, another place |
| Someone before birth or after death | Not there alive on that day |
| Secrets | Nobody acts on one before learning it, in the time of the story |
| Planned questions | Each one is quoted where it opens and closes |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Every scene is in the memory, and nothing contradicts | `micerv check memory` | exit 0 |

## Gotchas

- **The writer wants to save time and writes the note** → it records the plan → a new agent.
- **The same person has two names in the notes** → a contradiction hides → use the known one.
- **A `change` that only repeats the new value** → an error dressed as a change → point to the words
  that tell it, or fix the text.
- **The memory is clean and the story feels wrong** → it only compares what was written down →
  the reader bot still reads everything, without seeing the memory.
