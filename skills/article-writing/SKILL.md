---
name: article-writing
description: >
  Writes the sections of a blog post or a press article from its plan: says what the sources say and
  no more, tells who says it, explains each figure with something to compare it with, and sounds like
  someone. Writes text/<section id>.md. Use for the draft stage of an article or "write the post". Not
  for planning (use article-structure), for checking facts (use fact-check) or for stories (use
  scene-writing).
---

# Article writing

One worker writes the whole article, because its sections talk to each other. Every sentence will be
checked against the sources by somebody who wants to catch you. The outcome is one file for each
section of the plan.

## When to use

- The `draft` stage of an article.

**Not this skill:** a text that somebody has already checked or read (`revision`).

## Workflow

1. Read `work.json`, `docs/plan.json` and `docs/dossier.json`. Before you use a fact, read its passage in
   the source: `micerv source find WORDS --source ID`. The dossier sums up; the source has the nuance.
2. Write the sections in order, `text/<id>.md`, without the headline. A subheading (`## ...`) opens a
   section only when it says something. Leave a blank line between paragraphs.
3. **Say as much as the source and no more.** "May" stays "may", "some" stays "some", a figure keeps its
   year, and two things that go together are not cause and effect. What you cannot support goes, or
   becomes an opinion that is plainly yours.
4. **Say who says it**, in the sentence, when it is disputed, surprising or somebody's interest. Link
   the words to the saved source: `[words](URL)`; only addresses of saved sources pass.
5. **Words in quotation marks** are the ones that person said. A translation is announced. Never write
   what somebody could have said, nor a scene, a neighbour or an expert nobody met.
6. **"I"** only for what is in `article.first_hand`. In the press, nobody says "I".
7. Each figure comes with something to compare it with, once. One good one beats five.
8. Apply `voice-and-prose` and `native-language`, and the rules of the plan. End with a fact, an image or
   what happens next, not by summing up.
9. `micerv check prose`, then `micerv flow next`.

## Review gate

| Check | Command | Pass |
|---|---|---|
| Length, phrases and links | `micerv flow next` | past the `draft` stage |

## Gotchas

- **"Experts say", "studies show"** → you do not know who → name them or leave it out.
- **Every paragraph opens with a statement and closes with a moral** → a template → cut the moral.
- **"It is important to note that"** → if it is important, it shows → delete it.
- **You need a fact that is not there** → do not write it from memory → `article-research` adds it.
