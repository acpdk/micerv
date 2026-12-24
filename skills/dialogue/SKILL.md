---
name: dialogue
description: >
  Writes and repairs what characters say: each one recognisable with the names covered, wanting
  something and not saying it, with no facts told to someone who knows them. Use for "the dialogue
  is flat", "they all sound the same", "suena a teatro" or a scene carried by talk. Not for the
  narrator's sentences (use voice-and-prose).
---

# Dialogue

People talk to get something and hide what. The outcome is speech in which a reader with the names
covered knows who is speaking.

## When to use

- Any scene with two or more people, and any note that says that voices blur.

**Not this skill:** narration (`voice-and-prose`).

## Workflow

1. From `docs/soul.json` take each speaker's `voice` and `avoids`, and from `language` how people there
   address each other, the slang of each age and the marks that open speech. Write what each wants from this
   conversation, and what they would never say aloud.
2. Write the exchange so that answers miss: someone answers another question, changes the subject
   when it comes near what they avoid, or does something instead.
3. Cut greetings, names said to each other, agreement, and every line that repeats the last.
4. A fact enters only when someone needs it to win the conversation.
5. "Said" is enough. An action replaces the tag when it says something the words deny.
6. Cover the names and read. If two voices could be swapped, change what they notice, not their
   catchphrases.

## Review gate

| Check | Evidence | Pass |
|---|---|---|
| Vetoed phrases ("as you know") | `micerv check prose` | exit 0 |
| Voices apart | the guardian's findings | none about voices |

## Gotchas

- **Everyone is witty** → they share the author's mouth → let one be slow, literal or tired.
- **They explain their feelings well** → therapy, not talk → make them wrong about themselves.
