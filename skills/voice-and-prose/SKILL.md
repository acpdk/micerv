---
name: voice-and-prose
description: >
  Writes and repairs sentences in any language so they sound like one person and not like a
  model: concrete detail, uneven rhythm, no vetoed phrases, no stated feelings, no "not X but Y".
  Use for "it sounds like AI", "suena a IA", "polish the prose", or a warning of `micerv check
  prose`. Not for what sounds translated (use native-language), what characters say (use dialogue) or what happens (use story-structure).
---

# Voice and prose

Generated prose is recognised by its habits more than by its mistakes. This skill names them and
gives a way out of each. The outcome is text that keeps the voice rules of `docs/soul.json`
(in an article, `rules` and `language` of `docs/plan.json`).

## When to use

- While writing a scene, and in every revision that touches sentences.

**Not this skill:** speech (`dialogue`).

## Workflow

1. Read the `voice` and the `language` of `docs/soul.json` and the two scenes before this one.
2. Write what is there: the thing, its use, its damage, who left it so. One exact detail beats
   three good ones.
3. Cut what the reader already knows: the sentence that explains the image, the last sentence of
   the paragraph, the feeling after the gesture.
4. Break the rhythm on purpose: a long sentence that carries an action to its end, then a short
   one. No two paragraphs in a row with the same shape.
5. Write from inside the language: its own order, its past tenses, its way of leaving things out. If
   a sentence could be translated word for word into English, look at it again.
6. `micerv check prose`. A vetoed phrase is a problem. A warning is a habit to look at: decide,
   do not obey.

## The habits and the way out

| Habit | Way out |
|---|---|
| "It was not X, it was Y" / "No era X, era Y" | Say Y |
| Three things in a list, each more abstract | One, or four uneven ones |
| "As if" in every image | The bare metaphor, or the plain fact |
| Silences, breaths and shivers | What the hands do meanwhile |
| An aphorism closes each paragraph | End on an action or in the middle of one |
| Everybody perceives (saw, heard, felt) | The thing itself, without the watcher |

## Review gate

| Check | Command | Pass |
|---|---|---|
| Vetoed phrases | `micerv check prose` | exit 0; warnings read one by one |

## Gotchas

- **You replace a cliché with its cousin** → same idea, new words → change what is being said.
- **Every sentence is brilliant** → the reader cannot breathe → most sentences only carry.
