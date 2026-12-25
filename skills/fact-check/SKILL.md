---
name: fact-check
description: >
  Checks an article sentence by sentence against its saved sources, by someone who did not write it:
  what each sentence claims, the words of the source that support it, and what goes beyond, is false
  or has no source, headline included. A program refuses skipped sentences, quotes that are not there
  and figures that do not match. Use for the facts stage, after every change to an article, or for
  "is this true?". Not for finding sources first (use article-research) or for style (use
  article-editing).
---

# Fact check

What a magazine does before printing: someone else marks every fact and looks each one up. A
plausible sentence is the dangerous one. The outcome is a note for each part, tied to its exact words.

## When to use

- The `facts` stage, and after any change to a section, the headline or the standfirst.

**Not this skill:** you wrote or researched any of this article.

## Workflow

1. Send a **new** `micerv-checker` with only the folder of the work.
2. It loops over `micerv verify next` (one part, the sources and the task) and `micerv verify note <
   note.json` until the step is `done`.
3. `micerv check facts` lists what does not stand. For each one, in `revision`:
   - `beyond` → say less: give the sentence the date, the place or the doubt that the source has.
   - `false` → the source wins, and everything that followed from it is looked at again.
   - `unsupported` → find a source (`article-research`) or take it out.
4. A changed part is checked again, whole, by another new checker. Before publishing, have one more go
   over the parts that passed (`micerv verify next --part ID`): two checkers of the same text agreed
   on the plain mistakes and each saw subtle ones that the other missed. To dispute a finding, have a new
   one read that part (`micerv verify next --part ID`) without telling it why.
5. A **warning** says that a claim rests on somebody who tells it: look for who measured it. Or on the
   person's own word: read it to them, because an agent could have written it in `work.json`.

## What the program does and does not see

| It refuses | It cannot see |
|---|---|
| A sentence without its claims or the reason it has none | That a sentence has one more claim that nobody listed, or that the quote does not mean what the claim says |
| A quote that is not in the source | That the source is wrong or not worth trusting |
| A number that the evidence does not hold, without its sum | A sum that is wrong |
| Quotation marks around words that nobody said, without saying they are translated | A fair quote out of its context |

The right column is the checker's work, and then the person's.

## Review gate

| Check | Command | Pass |
|---|---|---|
| Every sentence stands | `micerv check facts` | exit 0 |

## Gotchas

- **Everything is supported at the first try** → the checker looked for words and not for sense → send
  another one to the part with the most figures.
- **"Everybody knows it"** → then it is easy to find who says so.
- **The headline fails** → the most common one → change the headline, not the evidence.
