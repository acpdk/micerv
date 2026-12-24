---
name: literary-soul
description: >
  Makes a story one that nobody else would write: writes down the five obvious options for the
  premise, the narrator, the ending and the title and goes past them, fixes the voice in rules, and
  gives each character a want, a habit and something they avoid. Writes docs/soul.json. Use for
  "it feels generic", "give it soul", "find the ending" or the soul stage. Not for the order of the
  scenes (use story-structure) or judging a finished text (use soul-guardian).
---

# Literary soul

A model reaches for the likeliest idea, and the likeliest idea is what every other story has. This
skill turns the person's seed into choices that could only be this work's. The outcome is
`docs/soul.json`, which every later step obeys.

## When to use

- The `soul` stage, or a story that reads like any other.

**Not this skill:** scenes and questions (`story-structure`); sentences (`voice-and-prose`);
the speech of a place (`native-language`).

## Workflow

1. Read `soul` in `work.json`: seed, emotion, odd rule. Everything below must be explained by them.
2. For each decision (`premise`, `narrator`, `ending`, `title`, and any other that matters) write
   the **five options that come first**, honestly. Then choose one that is not another wording of
   them, and say in one sentence how the seed leads to it.
3. Find the **ending before the outline**. It answers the first question the story opens, in a way
   that changes what the beginning meant. It is an action or an object, not a thought.
4. Write the **voice**: who tells it and how close they stand, the tense, at least three rules a
   reader could check ("never names the illness", "distances in walking time"), and what it avoids.
5. Give each **character** a want they would admit, a habit of the hands, a thing they avoid
   talking about, and how they speak that nobody else does. Names come from the seed's real place
   and generation.
6. Fill **`language`** with `native-language`: how that place and those people tell and talk.
7. A cliché kept on purpose goes in `allowed_cliches` with its id from the check and its reason.
8. `micerv check soul`.

## Format

```json
{
  "decisions": [{"id": "ending", "obvious": ["<five of them>"], "chosen": "<yours>",
                 "reason": "<from the seed>"}],
  "voice": {"narrator": "<who, how close>", "tense": "<past or present>",
            "rules": ["<checkable rule>"], "avoid": ["<word or move>"]},
  "language": {"variety": "<place, years, people; every key is in the skill native-language>"},
  "characters": [{"name": "<name>", "want": "<want>", "habit": "<of the hands>",
                  "avoids": "<topic>", "voice": "<how they speak>"}],
  "allowed_cliches": {"<id>": "<reason>"}
}
```

## Review gate

| Check | Command | Pass |
|---|---|---|
| The choices, the voice, the cast | `micerv check soul` | exit 0 |

## Gotchas

- **The chosen option is an obvious one in other words** → the script only sees equal texts →
  ask: would the reader tell them apart from the first page?
- **Quirks everywhere** → oddness is not soul → one odd rule; the rest is precise and plain.
- **The ending explains itself** → fear of not being understood → stop one sentence earlier.
