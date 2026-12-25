# Roadmap

Each version closes when its exit criteria are met.

## 0.1: the reader bot and the enforced order (now)

Short stories in any language, decided by place and not only by language: the stages, the reader,
the duel, the guardian and the export.

## 0.2: a short story that people prefer

- The memory of the work, which must catch more planted contradictions than the first 6 of 10 (D16).
- A whole story made by a one-shot run with the hooks active (D1).
- **The test that matters:** people read it blind beside another one that the same model wrote from
  the same seed with a plain prompt, and prefer it. If they do not, the method changes before any
  new form is added.
- Three calibration stories, one of them by a person, and one of about 10,000 words (D9).

## 0.3: longer and other forms

- Articles, which are in the code since December 2026: a person who reads one and looks up its claims, and
  a harder set of planted mistakes ([D17](debt.md)).
- Novels: chapters, a search over the notes, and continuity across books (D11).
- Scripts, in the Fountain format.
- Other agents (D7).

## Languages, in every version

The goal is every language spoken today, written as its own people write. The code takes any BCP 47
tag already. A language is **supported** when it has a file in `src/micerv/data/languages/`, a
calibration story with planted foreign phrases, and a native speaker who has reviewed both. None is
yet: es, en, pt, fr, it and de have the first, es and fr the second.

Next, by number of speakers and by difference from what exists: Chinese, Hindi, Arabic (by country),
Bengali, Russian, Urdu, Indonesian, Japanese, Swahili and Turkish; and beside them the languages of
the same countries as the Spanish ones, which models know worst: Quechua, Guarani, Nahuatl,
Catalan, Basque and Galician. A native speaker who offers to help moves their language to the front.
