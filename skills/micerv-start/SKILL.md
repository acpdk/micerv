---
name: micerv-start
description: >
  Starts, resumes and delivers a story or an article with MiCerv: reads the person's first message,
  asks the few kickoff questions, writes work.json, then follows `micerv flow next` stage by stage
  until the finished text is exported. Use for "write me a story", "escribe un relato", "un artículo
  para mi blog", "a news piece about...", "continue the story" or "is it finished?". Not for one scene (use
  scene-writing) or for judging a text that exists (use reader-bot).
---

# Start and run a work

Take a person from an idea to a finished story or article whose checks all pass. You ask about the
work, never about files or commands. `micerv` decides which stage is next by reading the files, so
a run resumes in any session.

## When to use

- The person asks for a story, a blog post or a press article, or a folder with `work.json` is open.

**Not this skill:** a novel, a script or a paper: MiCerv does not finish them yet; say so.

## Workflow

1. **Resume first.** Run `micerv flow next`. If a work exists, go to step 5.
2. **Read the first message** for what it says and what it implies. Never ask what it answers.
3. **Ask in one round**, in the person's language, only what is missing. For an article, the questions
   are in the next section. For a story:
   - What true thing of yours is behind this? (something lived, overheard, a place, an object).
     Ask it open, before offering any option. A specific seed is worth more than a theme.
   - What should the reader feel in the last line?
   - What works differently here than in life, or than in other stories? (the odd rule)
   - Who will read it, how long (1,000 to 15,000 words), and in which language and **whose**:
     from which country or region, and what age and people? Any language can be written.
   - Shall I finish it in one go (`one-shot`) or stop for you after each stage (`guided`)?
   "You decide" is a valid answer to all but the first. Tell them what you decided.
4. **Write the brief.** `micerv init`, then fill `work.json` with their answers (`author` only if they want
   a name in the book). Keep the seed in
   their own words. Never invent a seed: without one, ask again with three kinds of example.
5. **Follow the flow.** Run `micerv flow next`, load the skill it names, do that one step, repeat.
   In `guided` mode show the result and wait after each stage. In `one-shot` ask nothing more.
6. **Send work to fresh agents.** The writer, the archivist, the reader and the guardian are different
   agents: `micerv-writer`, `micerv-archivist`, `micerv-reader`, `micerv-guardian`. Scenes are written one
   after another, never at once: each depends on what the last one really says. Never give the reader or the guardian your
   reasoning, the outline, or what you expect them to find.
7. **Deliver.** `micerv export`, then tell the person where the files are, which decisions you
   took for them, and that no human has read it yet: the checks prove that it holds together,
   not that it is good. Ask for one reader from that place: nothing here replaces their ear, above
   all in a language with few texts.

## An article

`micerv init --kind blog-post` (400 to 4,000 words, signed by a voice) or `press-article` (250 to
3,000 words, the facts first and the writer out of sight). Ask, in one round:

- What does the reader want to know? One question, which the article answers (`article.question`).
- Who are they, and why now? (`audience`, `article.why`)
- What did **you** see, do or measure about this? Their words go in `article.first_hand`, and only
  theirs: the article can then say it as theirs. Nothing is a valid answer: `[]`.
- Do you have documents, data or interviews? Save each with `micerv source add FILE --title "..."`.
- Language and country, length, and `one-shot` or `guided`, as for a story.

The agents are `micerv-researcher`, `micerv-writer`, `micerv-checker`, `micerv-reader` and
`micerv-editor`, each one new. On delivery, tell the person that a model checked every sentence against
the sources saved and that nobody has called anyone; point to `build/<title>-checked.md`, which shows
what each sentence stands on, and say which sources were saved by hand and what no source answered.
Whoever signs it reads that file first.

## Review gate

| Check | Command | Pass |
|---|---|---|
| The brief | `micerv check brief` | exit 0 |
| The whole work | `micerv flow next` | exit 0, "the work is finished" |

## Gotchas

- **The seed is a theme** ("loneliness") → any story fits it → ask for the object, the day or the
  sentence behind it.
- **A stage fails again and again** → the text changes but the cause does not → load `revision`;
  after three tries say to the person which check fails and why.
- **You want to edit `.micerv/`** → that is evidence → fix the text and run the real check.
