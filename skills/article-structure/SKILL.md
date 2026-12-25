---
name: article-structure
description: >
  Decides what an article says and in which order: one answer, an angle, a headline and an opening
  past the obvious ones, how it talks, and the sections with the facts each one stands on. Writes
  docs/plan.json. Use for the plan stage, "structure this post", "find me a headline", "it is all
  background". Not for finding facts (use article-research) or for writing (use article-writing).
---

# Article structure

A model given ten facts writes ten paragraphs that say them. An article says one thing, and the facts
hold it up. The outcome is `docs/plan.json`.

## When to use

- The `plan` stage, or a reader who stops early or asks what the article is about.

**Not this skill:** the sentences (`article-writing`).

## Workflow

1. Read `work.json` and `docs/dossier.json`. Write the **answer** in one sentence that somebody could
   deny. If nobody could, it is a topic. If the dossier denies it, change the answer, not the facts.
2. For `angle`, `headline` and `opening`, write the **five options that come first** and go past them,
   with the reason. The headline promises what the text gives and no more: it is checked as a claim.
   Put it in `title` of `work.json`. A `standfirst` under it goes in `article.standfirst`.
3. Order:
   - **Press**: the first section holds what happened, who, when, where and the source; each next one
     matters less, so that it can be cut from the end. Context after the news.
   - **Blog**: open with something seen, a figure that surprises or the mistake itself; give the answer
     in the first third; then why, the other side, and what the reader can do with it.
4. Give each section what it **says** (a sentence, not a topic), its words and the ids of the facts it
   stands on. One section at least tells something of `against`, where it weighs and not at the end.
5. A fact that does not serve the answer stays out, however good.
6. `language`: the place and people, how it addresses the reader, and the phrases that a translation
   or a press release would use there, which are then vetoed (`native-language`). `rules`: three or
   more of the voice that a reader could check.
7. `micerv check plan`.

## Format

```json
{
  "answer": "<one sentence somebody could deny>",
  "decisions": [{"id": "headline", "obvious": ["<five>"], "chosen": "<yours>", "reason": "<why>"}],
  "language": {"variety": "<place, years, readers>", "address": "<tú, usted, nobody>",
               "foreign": [{"say": "<nobody there writes it>", "instead": "<what they write>"}]},
  "rules": ["<checkable rule>"],
  "sections": [{"id": "01-<short-name>", "says": "<sentence>", "words": 200, "facts": ["<id>"]}],
  "sources_heading": "<the word for Sources in that language>"
}
```

## Review gate

| Check | Command | Pass |
|---|---|---|
| Choices, facts, both sides and length | `micerv check plan` | exit 0 |

## Gotchas

- **The first section is history** → the writer is warming up → start where it matters to the reader.
- **"Everything you need to know about X"** → no answer → say what you would tell them in the lift.
- **The other side is a paragraph near the end** → it reads as a formality → put it where it hurts.
