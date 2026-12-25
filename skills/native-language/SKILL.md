---
name: native-language
description: >
  Makes a text be born in its language and its place instead of being translated into it: how people
  there tell things, address each other, joke, swear and keep quiet, their slang, how speech is
  marked, and the phrases a translation would use. Fills `language` in docs/soul.json for any language
  and variety. Use for "it sounds translated", "suena a traducción", "write it in Chilean Spanish" or
  "make a version in French". Not for sentence habits of machines (use voice-and-prose).
---

# Native language

A model thinks towards the English of its training and dresses it in other words. Correct grammar
hides it: what gives it away is what is told first, what is left unsaid, who says "usted" to whom,
and an insult nobody there uses. The outcome is the `language` part of `docs/soul.json`,
or of `docs/plan.json` in an article, decided before any prose, which the writer obeys and the checks enforce.

## When to use

- The `soul` stage of a story and the `plan` stage of an article, in any language, English included.
- A finding that says "not said like this there", or a version of a finished work in another language.

**Not this skill:** clichés and rhythm (`voice-and-prose`).

## Workflow

1. **Fix the place, not only the language.** `work.json` has the tag (`es-CL`, `ar-EG`, `quz`). In
   `variety` say the town or region, the years, and the age and class of who tells it. "Neutral"
   is the speech of nobody.
2. **Think in that language.** Notes, plans and doubts too. Do not draft in English.
3. Fill the rest of `language`, from how people there talk and not from a dictionary:
   - `address`: who says which "you" to whom, and what a change means. Titles, kinship, politeness.
   - `telling`: what comes first in a story told there, what is never said aloud, where the humour
     is, how grief and affection sound, how long a sentence may run, which past tense tells.
   - `dialogue`: the marks that open speech in books from there: `—`, `«`, `“`, `‘`, `„`, `「`...
   - `slang`: at least three expressions with what they mean and **who** in this work says them.
     Slang has an age: a grandmother and her grandson do not share it.
   - `foreign`: what a translation would say and nobody there does, with what they do say. Five; ten
     when MiCerv has no list for that language. They become vetoed phrases.
4. **Doubt aloud.** For each expression ask: have I read it from people of that place, or does it only
   sound like them? Look it up if you can, leave the question for the person (a writer agent says it in its last line), or leave it out.
   A plain word is never wrong; false slang always is. The fewer texts a language has, the more often.
5. Use it sparingly: the place is in the order of the sentence and in what is taken for granted
   more than in the words. Slang in every line is a costume.
6. `micerv check soul`, and `micerv check prose` once there is text.

## The same work in another language

Never translate the text. Start another folder with the same seed and the same odd rule, and decide
the soul again there: other names, another joke, another silence, perhaps another ending. The reader of
each version must believe that it was the first. Then a new reader and a new guardian, as always.

## Format

```json
"language": {
  "variety": "<place, years, who tells it>", "address": "<who says which you to whom>",
  "telling": "<how a story is told there>", "dialogue": "<opening marks, or none>",
  "slang": [{"say": "<expression>", "means": "<meaning>", "who": "<who says it here>"}],
  "foreign": [{"say": "<what a translation says>", "instead": "<what they say>"}]
}
```

## Review gate

| Check | Command | Pass |
|---|---|---|
| The profile | `micerv check soul` | exit 0 |
| Phrases, words of another place, speech marks | `micerv check prose` | exit 0; warnings read one by one |
| What nobody there would say | a reading's `micerv read report` | none left |

## Gotchas

- **You explain the slang in the same sentence** → you write for a foreigner → let it be understood from
  what happens.
- **Every character talks like the region's stereotype** → you know it from films → give each one
  their age and trade.
- **The warning is a character from elsewhere** → then it is right → keep it, and only with them.
- **The person is from there and says otherwise** → they are right, not the list.
