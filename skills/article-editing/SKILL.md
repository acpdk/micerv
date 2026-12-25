---
name: article-editing
description: >
  Judges as a fresh editor whether an article deserves to be published: it answers its question, is
  fair to who comes out badly, gives the reader something nobody else gives and sounds like someone.
  Accepts by quoting three passages, or returns exact fixes. Use for the guardian stage of an article
  or "would you publish this?". Not for facts (use fact-check) or for stories (use soul-guardian).
---

# Article editing

An article can be true, clear and useless. The editor did not write it and says accept or fix. The
outcome is a verdict saved with `micerv judge`, tied to the exact text.

## When to use

- The `guardian` stage of an article, after the facts and the reading pass.

**Not this skill:** you wrote, researched or checked any of it.

## Workflow

1. Read the headline and the text first, whole. Write down what you would tell somebody about it in one
   sentence, and where you skipped.
2. Read `work.json`, `docs/plan.json` and `docs/dossier.json`. Ask of the text:
   - Does your sentence match the `answer`? Does the headline promise the same?
   - What does the dossier hold against it that the text hides or softens?
   - Who comes out badly, and would they call it fair? Is there an accusation against a person without a
     primary source? That is a `fix`, always.
   - Could the same text be on any other site? What is only here?
   - Is there a sentence that only sounds good? A paragraph the reader could skip?
   - Does it sound written there, by someone, or like a translated press release?
   - Is it clear what is known, what is somebody's opinion and what nobody knows?
3. `accept` needs three different passages worth the visit. `fix` needs findings a writer can act on.
4. Send it: `micerv judge < verdict.json`, outside the work.

```json
{"verdict": "fix", "by": "<who>",
 "findings": [{"scene": "<section id>", "quote": "<exact>", "problem": "<what>", "fix": "<do this>"}],
 "strongest": [{"scene": "<section id>", "quote": "<exact>", "why": "<why worth it>"}]}
```

## Review gate

| Check | Command | Pass |
|---|---|---|
| The verdict on this text | `micerv flow next` | past the `guardian` stage |

## Gotchas

- **Correct and forgettable** → that is a `fix`.
- **You want to add a fact** → you know it from memory → ask for it to be researched.
- **A `fix` stands until the text changes**: asking for another verdict does not remove it.
