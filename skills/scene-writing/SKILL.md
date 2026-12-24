---
name: scene-writing
description: >
  Writes one scene of a MiCerv work from its outline: reads what came before, keeps every fact, makes
  the turn happen on the page and ends before the explanation. Writes text/<scene id>.md. Use for the
  trial and draft stages, "write the next scene" or "rewrite scene 3". Not for planning (use
  story-structure) or for fixing what a reader found (use revision).
---

# Scene writing

One worker writes one scene at a time, in order, because each one depends on what the text before
it really says and not on the plan. The outcome is `text/<scene id>.md`: only the prose, no title.

## When to use

- The `trial` stage (first scene only) and the `draft` stage.

**Not this skill:** a scene that a reader has judged (`revision`).

## Workflow

1. Read `work.json`, `docs/soul.json`, the scene's row of `docs/outline.json`, and **all the text
   written so far**. When the text and the outline disagree, the text wins; correct the outline.
2. From the second scene on, run `micerv memory brief <scene id>`: the facts about who is in it, the
   questions still open and who knows each secret. `micerv memory about "<name>"` for anything else
   you mention. Do not contradict one: contradictions gather in the middle, about facts from the
   beginning. When the story changes a fact, let the reader see it change.
3. Discard the first way to stage it. Then write: enter late, let the turn happen in an action,
   leave early. Apply `voice-and-prose` and `dialogue`.
4. Open the scene's questions through something seen, never by announcing a mystery.
5. Keep to the planned `words`, give or take 30 %. Leave a blank line between paragraphs and
   between the lines of a dialogue.
6. `micerv check prose`, then `micerv flow next`. A new archivist records the scene before the next one
   is written (`work-memory`): not you.
7. **Trial:** after the first scene, a fresh `micerv-reader` reads it (`micerv read start --trial`).
   If it would stop there, rewrite the scene or go back to the outline. Do not write on: more
   scenes do not save a first one that does not pull.

## Review gate

| Check | Command | Pass |
|---|---|---|
| Length and phrases | `micerv flow next` | the scene is no longer listed |
| The trial | `micerv read report <id>` | exit 0 |

## Gotchas

- **The scene does what the outline says and nothing else** → a summary with adjectives → give
  someone in it an errand of their own.
- **`text/` is refused** → the design, the trial or the memory of an earlier scene is missing → do
  what it names.
