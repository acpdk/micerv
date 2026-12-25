---
name: revision
description: >
  Fixes what the reader bot, the guardian or the person found without breaking the rest: finds the
  cause and not only the line, changes the least, checks every place the fact appears, and keeps the
  old version unless the new one wins a blind duel. Use for "fix what the reader found", "rewrite
  this", "it does not work". Not for first drafts (use scene-writing).
---

# Revision

A revision that nobody compares can make a text worse with every pass. The outcome is a changed
`text/` whose problems are gone and whose good passages are still there.

## When to use

- A report, a verdict or a comment of the person asks for a change.

**Not this skill:** judging whether the result is good (`reader-bot`, `soul-guardian`).

## Workflow

1. Commit the current text, or copy `text/` aside, so that there is an old version.
2. Read the finding and both quotes. Decide which side is wrong: usually the one that costs the
   story less, not the later one.
3. Search the whole text for that fact (`micerv memory about "<name>"` lists where it is told, except in an
   article). Fix every place, the consequences too (a total, a gesture with the other hand).
4. Boredom and an unearned ending are rarely where they are felt. Look one or two scenes before:
   a turn that does not turn, a question closed too soon, a thing never planted.
5. "Not said like this there": say the whole sentence again as someone of that place would, not
   only the word (`native-language`). If you doubt the finding, look it up. If it is wrong, leave
   the text and say so in your last line: two more readers decide.
6. Change the least that removes the cause. Read the earlier reports and verdicts too: what you put back
   or cut now must not undo what one of them asked for. Do not touch the passages that the guardian called
   strongest or that the person likes.
7. When you rewrote a scene for its quality, ask for a duel between the versions (`reader-bot`).
   Without a clear winner, restore the old one and fix only the finding.
8. In an article, look the fact up in its source before touching the sentence, and change the claim to
   what the source says; a new checker reads the changed part (`fact-check`).
9. `micerv check prose`, a new archivist for the scenes that changed (`work-memory`; an article has a
   checker instead), `micerv flow next`, and a new reader.

## Review gate

| Check | Command | Pass |
|---|---|---|
| The finding is gone | a new reading's `micerv read report` | not listed |
| Nothing else broke | `micerv flow next` | past `reading` |

## Gotchas

- **You add a sentence that explains the contradiction** → patched, and now it is louder → change
  the fact instead.
- **Every pass makes it smoother** → the edges were the voice → compare with the first version.
- **The person's comment and the bot disagree** → the person wins.
