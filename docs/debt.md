# Known debt

Shortcuts, missing tests and incomplete guarantees, each with the version that removes it.

| ID | What | Why it matters | Severity | Removed in |
|---|---|---|---|---|
| D1 | One long story has gone from the plan to the export with an agent for each step, but its hooks were not active and the coordinating model followed the order by hand | Whether the guard helps or stalls a real run is unknown | medium | 0.2 |
| D2 | Tension, "would stop here", the earned ending, duels and the guardian have not been compared with human readers | They may measure what a model likes. A text that passes may bore people | high | 0.2 |
| D3 | The limits of `check prose` (rates, rhythm) and of the flat stretch are starting points, not measured | They only warn, except for the flat stretch, which can hold a good quiet story | medium | 0.2 |
| D4 | The guard reads shell commands as text, and whoever runs the command can send invented notes with true quotes | A model that wants to cheat can. Seeing which agent sent a note needs the host's help | medium | 0.3 |
| D5 | Any language is accepted, and only es, en, pt, fr, it and de have a list of clichés, copied phrases and words by place | In the rest the program checks only the phrases that the work itself vetoes | medium | one language at a time, see the roadmap |
| D6 | Conflicts between facts need the same subject and attribute words | A reader that renames a fact hides its conflict; then only its own attention finds it | medium | 0.2 |
| D7 | Only Claude Code has the hooks and the agents | In other agents the order is advice | medium | 0.3 |
| D8 | `read run` and `duel run` have been tested with scripts, never with a model | A model's command may need other limits or a cleaner prompt | medium | 0.2 |
| D9 | Three calibration stories, written by a model | See [calibration](calibration.md) | high | 0.2 |
| D10 | No merge queue on `main` | GitHub gives it to repositories of an organization; the branch must be up to date instead | low | when the repository moves |
| D11 | The notes of the reader, and the facts the archivist is given, grow with the text and each step carries all of them; the writer still reads all the text | Fine for a short story; a novel needs only what matters to each scene | medium | 0.3, before novels |
| D12 | The settings of `scripts/github-settings.sh` are not applied yet: `main` has no ruleset and accepts direct pushes | The required checks are only advice until an admin runs the script | medium | before the first outside pull request |
| D13 | No native speaker has reviewed the lists by language or a text made with them | A model wrote the lists, and it knows some places much better than others | high | 0.2 for es, then with each language |
| D14 | Models that judge tend to prefer text that sounds translated ([study](https://arxiv.org/pdf/2603.10351)) | A duel or the guardian may favour it; the reader answers with quotes, which helps and does not cure | medium | 0.3 |
| D15 | Pull requests are not tested on macOS, only `main` after the merge and each night | A fault of macOS alone is seen after merging. GitHub often had no machine and failed the run | low | when the machines are reliable |
| D16 | The memory compares what a model wrote down, by equal words for each subject and attribute | A fact it leaves out, or files under another attribute, hides its contradiction, and so does a scene without a day (a dead person present). It found 6 of 10 planted ones in its only [measure](calibration.md) | high | 0.2 |
| D17 | Whether a quote supports a claim, and whether a sentence claims one more thing that nobody listed, is the judgement of one model. The text of a source saved by hand may not be what the page says, and an agent could write in `first_hand` what the person never told it | A wrong claim with a true quote passes. The export marks what was saved by hand and shows each quote to whoever signs; `micerv export` lists what rests on the person's word. One checker caught the 10 planted mistakes and missed part of the subtle ones ([measure](calibration.md)) | high | 0.3 |
| D18 | `source fetch` checks the address of a name before downloading, not the one the download uses | A hostile name server could point it at the person's network. The page would be saved as text in the work, not sent | low | when somebody needs it |
| D19 | One finding of phrase by one reader stops an article, and each new reader finds another | The reading does not settle by itself, so a sound article can only leave as a draft ([rounds](calibration.md)). Proposal: a phrase stops it only when two readers of the same text mark it | medium | 0.3 |
