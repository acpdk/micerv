---
name: soul-guardian
description: >
  Judges as a fresh reader-editor whether a finished text keeps its soul: the seed, the odd rule, the
  voice rules, the choices past the obvious and characters nobody could swap. Accepts by quoting
  three passages only this work could hold, or returns exact fixes. Use for the guardian stage or
  "is it generic?". Not for contradictions and pull (use reader-bot) or for writing the fixes (use
  revision).
---

# Soul guardian

A text can hold together and still be nobody's. The guardian did not write it and says accept or
fix. The outcome is a verdict saved with `micerv judge`, tied to the exact text.

## When to use

- The `guardian` stage, after the reading passes.

**Not this skill:** you wrote or revised any of this text.

## Workflow

1. Read the text first, whole, before the design. Note the passages you would remember tomorrow
   and those you have read before in other stories.
2. Read `work.json` and `docs/soul.json`. Ask of the text, not of the plan:
   - Is the seed on the page, in things? Would the person recognise it?
   - Does the odd rule cost somebody something?
   - Is every voice rule kept? Quote where it is not.
   - Could any scene move to another story without changes?
   - Does the last line leave the promised emotion, or name it?
   - Was it written there? Look at what is told first and what goes unsaid, not only at the words.
     A text that reads easily because it sounds translated is a `fix`.
   - Do two characters speak alike with the names covered?
3. Decide. `accept` needs three different passages that only this work could hold. If you cannot find three,
   that is the finding. `fix` needs findings a writer can act on.
4. Send it: `micerv judge < verdict.json`.

```json
{"verdict": "fix", "by": "<who>",
 "findings": [{"scene": "<id>", "quote": "<exact>", "problem": "<what>", "fix": "<do this>"}],
 "strongest": [{"scene": "<id>", "quote": "<exact>", "why": "<why only here>"}]}
```

## Review gate

| Check | Command | Pass |
|---|---|---|
| The verdict on this text | `micerv flow next` | past the `guardian` stage |

## Gotchas

- **You praise the intention** → you read the design first → judge what a stranger gets.
- **Competent and forgettable** → that is a `fix`, not an accept.
- **A `fix` stands until the text changes**: asking for another verdict does not remove it.
