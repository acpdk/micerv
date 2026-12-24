# Dependencies

The command uses only Python's standard library (3.11 or later), so installing it brings no other
code to the person's computer.

| Used to develop | Why |
|---|---|
| `hatchling` | Builds the package |
| `pytest` | Tests |
| `ruff` | Lint |
| `pip-audit` | Known vulnerabilities in the rows above |

`uv.lock` pins them with hashes and Dependabot proposes updates once they are 7 days old. The
workflows' actions are pinned by commit.

## Ours, and why

| Part | Why not a library |
|---|---|
| EPUB writer (`export.py`) | One text and a table of contents: about 100 lines against a dependency with an XML parser |
| Checks of JSON files (`design.py`, `reader/notes.py`) | The rules cross files and texts, which a schema cannot say |
