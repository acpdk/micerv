---
name: story-structure
description: >
  Turns the soul of a story into scenes that pull: what each scene wants, what turns in it, which
  question it opens in the reader and which one it closes, and how long it is. Writes
  docs/outline.json. Use for "plan the scenes", "it drags in the middle", "outline this" or the
  outline stage. Not for the premise or the ending (use literary-soul) or for writing prose (use
  scene-writing).
---

# Story structure

People read on because a question is open. This skill places the questions. The outcome is
`docs/outline.json`, where every question a scene opens is closed later or left open on purpose.

## When to use

- The `outline` stage, or a reading that reports flat tension or a forgotten question.

**Not this skill:** what the story is about (`literary-soul`).

## Workflow

1. Read `work.json` and `docs/soul.json`. Write the last scene first, from the chosen ending.
2. Write the first scene next: someone already doing something, and one concrete question the
   reader cannot help asking. No waking up, weather or biography.
3. Fill the way between them. Each scene has a **goal** (what someone tries) and a **turn** (what
   is no longer true when it ends). A scene with no turn joins its neighbour or goes.
4. For each question: open it, let the reader believe a wrong answer, close it later than they
   want. Close one before the end, so that the reader trusts you. Keep at least one open until
   the last scene.
5. Give each scene its `words`; the total stays within 20 % of `target_words`. Vary them.
6. A question left open for good goes in `left_open` with the reason.
7. In each scene, `who` lists the people and things that matter in it, spelt as in `docs/soul.json`:
   the writer gets what the text already said about them.
8. If someone does not know something the reader or another person does, put it in `secrets`, with who
   knows it when the story starts, named as in the soul. The memory then checks that nobody acts on it too soon.
9. `micerv check outline`.

## Format

```json
{
  "scenes": [{"id": "01-<short-name>", "goal": "<who tries what>", "turn": "<what changes>",
              "words": 500, "who": ["<name>"], "opens": [{"id": "<short-id>", "question": "<the reader's>"}],
              "closes": ["<short-id>"]}],
  "secrets": [{"id": "<short-id>", "truth": "<what is so>", "known_by": ["<name>"]}],
  "left_open": {"<short-id>": "<reason>"}
}
```

Ids are lowercase ASCII and appear in the scene's file name: never put a secret in them.

## Review gate

| Check | Command | Pass |
|---|---|---|
| Questions, order and length | `micerv check outline` | exit 0 |

## Gotchas

- **Every scene opens and closes its own question** → episodes, not a story → let questions cross.
- **The middle repeats the beginning, louder** → no turn → make the goal succeed and be wrong.
- **A twist nobody could have guessed** → nothing planted → plant it in plain sight, twice.
