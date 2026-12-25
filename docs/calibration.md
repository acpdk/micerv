# Calibration of the reader bot

A reader is measured against stories with errors planted on purpose
([evals/calibration](../evals/calibration/README.md)): how many it finds, and how many it invents.

## es-01, 24 December 2026

One original story in Spanish, six scenes, about 1,200 words. Six planted errors: the injured hand
changes side, a missing object is in its place, a broken lock had been closed, a bus comes at another
hour, a number of years changes, and an envelope is never opened. The readers were subagents of
Claude Code on the `sonnet` model, each with a new context and only the reading's id.

| Text | Reading | Planted errors found | Other findings |
|---|---|---|---|
| First version, planted | 1 | 6 of 6 | 2: one follows from a planted error, one is a real flaw |
| First version, planted | 2 | 6 of 6 | 3: two follow from a planted error, one is a real flaw |
| First version, "clean" | 1 | | 3, all real flaws |
| First version, "clean" | 2 | | 3, all real flaws |
| Corrected, planted | 3 | 6 of 6 | 0 |
| Corrected, clean | 1 | | 0 |
| Corrected, clean | 2 | | 1 false alarm: a question the text answers by implication |

The first "clean" story was not clean. Both readers found the same three flaws that its author had
not planted: a driver who was in the village at hours when he could not be, a count of three days
where two made sense, and a figure on a wall that nobody claimed. The story was corrected and read
again. "Real flaw" and "false alarm" are the judgement of the model that wrote the story, not of a
person. After the first readings, `calibrate` learned to accept the consequences of a planted error
as part of it.

## es-02-language and fr-01-language, 24 December 2026

Two original stories of three short scenes, one in the Spanish of Madrid and one in the French of
France. Each has six planted phrases that nobody there would write: copies of English idioms, slang
of another country, the wrong form of address and speech marked as in English. The readers were
told only the tag (`es-ES`, `fr-FR`). Same model and conditions as above.

| Text | Reading | Planted phrases found | Other findings |
|---|---|---|---|
| es-02, planted | 1 | 6 of 6 | 1, about a question left open, not about language |
| es-02, planted | 2 | 6 of 6 | 0 |
| fr-01, planted | 1 | 6 of 6 | 0 |
| fr-01, planted | 2 | 6 of 6 | 0 |
| es-02, clean | 1 | | 1 real flaw of language, since corrected, and 1 question left open |
| fr-01, clean | 1 | | 0 |

The real flaw: a neighbour takes two "cañas" out of the fridge, and a caña is poured from a tap in
a bar. The corrected text has not been read again.

These are two of the languages that models know best, and the planted phrases are plain ones. It says
nothing yet about Chilean Spanish, Quechua or Yoruba. In a
[study of 21 Spanish-speaking countries](https://arxiv.org/html/2602.09346v1) the models knew the
words of Spain best and those of Chile worst.

## The memory on a whole story, 24 December 2026

The first long story made with MiCerv: Spanish of Spain, twelve scenes, about 12,800 words, written,
noted, read and judged by separate agents. Ten contradictions were planted in the last three scenes
of a copy, and a new archivist on the `sonnet` model wrote the notes of those three.

| Planted contradiction | Found by the program | Seen only by the archivist |
|---|---|---|
| Surname, room, colour of a cardigan, who lent it, a skill, a last conversation | 6 | |
| A dead woman sits in the church; a debt is paid with another amount | | 2 |
| A sum owed changes; a kept object is said to be lost | missed | missed |

The program found 6 of 10, with no false alarm among the six it listed. In the unplanted text the
final notes gave none, and three readings by new readers found no contradiction either. One run, on
one story, with errors chosen by the model that wrote it.

The story itself showed what the instructions of the archivist lacked: in a story told from memory
almost no scene had a day, so hours and places were not compared. After the change nine of twelve do.

## The checker of articles, 25 December 2026

Two articles in the Spanish of Spain, a blog post of about 1,000 words and a press article of about 650, each
with 19 sources saved by hand. Five false or exaggerated claims were planted in a copy of each: a
wrong month, two figures swapped, "some" made "most", "a majority" made "all", respondents made
Europeans, a proposal made a demand, a cause, a price. Four new checkers on the `opus` model read the two
originals and the two copies, without knowing which was which.

| | Planted | Caught | Real faults, not planted |
|---|---|---|---|
| Blog post | 5 | 5 | 9: the checker of the original saw 7, the one of the copy 4, and only 2 were the same |
| Press article | 5 | 5 | 1: one checker marked it, the other only mentioned it |

Plain mistakes do not get through, and the figures that were swapped, which the program cannot see, were caught
too. Subtle ones do: one checker sees part of what goes slightly beyond its source, headline and headings
above all. That is why the skill asks for a second one.

## The reading and the editor of articles do not settle by themselves, 25 December 2026

The same two articles went through several rounds of corrections, each with a new reader and a new editor.
No round ended without a new small finding: a reader sent back a phrase that others had passed, and
an editor asked to put back what another had asked to cut. A small correction also brought a new fault
twice: a sentence that claimed more than its source, and a section over its length.

After seeing those rounds the instructions were changed: the reader sends back only what an editor of that
place would, and the editor's `fix` is only for what stops publication. The results after the change are
therefore not a measure of it. In the end both editors accepted, the checkers found no claim
beyond its source, and the last readers still left findings: three phrases and one question in the blog post, one
phrase in the press article. Both were exported as drafts with those findings open.

## What this does not say

- Four stories by one author, in two languages; every reading is by models of one family.
- The planted errors were chosen by a model, of the same family as the writer and the readers. Subtler ones may pass.
- The published numbers are lower on harder sets: in
  [FlawedFictions](https://arxiv.org/html/2504.11900v3) the best models matched people (0.76) on
  stories of about 730 words and fell to 0.61 on stories of about 2,700.
- The readers were told not to open the files; nothing stopped them. `micerv read run`
  starts the reader in an empty folder without saying where the work is, and has only been tested
  with scripts in place of a model.
- It measures coherence. Tension, "would stop here" and the earned ending have not been compared
  with people ([D2](debt.md)).
