# Known debt

Shortcuts, missing tests and incomplete guarantees, each with the version that removes it.

| ID | What | Why it matters | Severity | Removed in |
|---|---|---|---|---|
| D1 | No story has gone from the first question to the export with models doing every step | The stages are tested with invented notes; how a real run feels, costs or stalls is unknown | high | 0.2 |
| D2 | Tension, "would stop here", the earned ending, duels and the guardian have not been compared with human readers | They may measure what a model likes. A text that passes may bore people | high | 0.2 |
| D3 | The limits of `check prose` (rates, rhythm) and of the flat stretch are starting points, not measured | They only warn, except for the flat stretch, which can hold a good quiet story | medium | 0.2 |
| D4 | The guard reads shell commands as text, and whoever runs the command can send invented notes with true quotes | A model that wants to cheat can. Seeing which agent sent a note needs the host's help | medium | 0.3 |
| D5 | Clichés and habits are known in Spanish and English only | Another language is refused in `work.json` | medium | 0.3 |
| D6 | Conflicts between facts need the same subject and attribute words | A reader that renames a fact hides its conflict; then only its own attention finds it | medium | 0.2 |
| D7 | Only Claude Code has the hooks and the three agents | In other agents the order is advice | medium | 0.3 |
| D8 | `read run` and `duel run` have been tested with scripts, never with a model | A model's command may need other limits or a cleaner prompt | medium | 0.2 |
| D9 | One calibration story, written by a model | See [calibration](calibration.md) | high | 0.2 |
| D10 | No merge queue on `main` | GitHub gives it to repositories of an organization; the branch must be up to date instead | low | when the repository moves |
| D11 | The reader's notes grow with the text and each step carries all of them | Fine for a short story; a novel needs a search over them | medium | 0.3, before novels |
| D12 | The settings of `scripts/github-settings.sh` are not applied yet: `main` has no ruleset and accepts direct pushes | The required checks are only advice until an admin runs the script | medium | before the first outside pull request |
