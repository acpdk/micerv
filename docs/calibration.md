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

## What this does not say

- One story, short, by one author, in one language, and seven readings by one model.
- The planted errors were chosen by whoever wrote the story. Subtler ones may pass.
- The published numbers are lower on harder sets: in
  [FlawedFictions](https://arxiv.org/html/2504.11900v3) the best models matched people (0.76) on
  stories of about 730 words and fell to 0.61 on stories of about 2,700.
- The readers were told not to open the files; nothing stopped them. `micerv read run`
  starts the reader in an empty folder without saying where the work is, and has only been tested
  with scripts in place of a model.
- It measures coherence. Tension, "would stop here" and the earned ending have not been compared
  with people ([D2](debt.md)).
