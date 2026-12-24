# Contributing

MiCerv is a personal project built with LLMs. The most useful contributions test how well it works:

- **Your language**: review or write its file in `src/micerv/data/languages/`, or a calibration story
  in the speech of your place. Native speakers are what this project lacks most.
- **Readings**: a calibration story in any language with planted errors, or the result of
  another model on the ones that exist ([docs/calibration.md](docs/calibration.md)).
- **Bug reports**, above all a finding the reader bot misses or invents, with the smallest text that
  shows it.
- **Small, focused pull requests.** Larger changes are best discussed in an issue first, since they
  must fit [the foundations](docs/FOUNDATIONS.md).

## Before opening a pull request

```sh
uv sync
uv run python scripts/ci.py fast   # lint, guarantees, sizes, skills and tests
uv run python scripts/ci.py full   # also builds the package and audits the dependencies
```

- One goal per pull request, kept small, with its own documentation updated.
- Clear names, short functions, and comments only for what the code cannot say.
- Tests for every change. What reads a file, stdin or a model's answer has a test with broken input.
- No new limit or shortcut without a row in [Known debt](docs/debt.md).
- The command has no runtime dependencies. Propose one in an issue first.
- Skills are in English, for a model to read, with the sections of the existing ones. Never put an
  invented story in a skill as an example, because a model copies it.
- No private details of any machine or person, and no text whose author has not agreed.

Pull requests are squash-merged: the title becomes the commit's title, and every commit message,
sign-offs included, its body.

## A person signs off every commit

Using an LLM is expected here, not a problem. Say in the description which
parts it wrote. But a person always answers for the code: you have read it,
you understand it, and you may submit it under the project's licence.

You state this with the [Developer Certificate of Origin](https://developercertificate.org/):
every commit ends with a `Signed-off-by` line with your real name and the
same address as the commit's author.

```sh
git commit -s                   # adds: Signed-off-by: Your Name <you@example.org>
git rebase --signoff origin/main  # signs off commits you already made
```

A sign-off from a bot or a coding assistant's address does not count. A pull
request from outside the project with a commit that is not signed off this
way, merges included, is closed automatically (see below), so bring your
branch up to date with `git rebase --signoff` rather than GitHub's "Update
branch" button, whose merge commit carries no sign-off. In the project's own
pull requests, `ci-fast` checks that at least one commit carries a person's
sign-off; the project signs them off as its maintainer.

## How contributions are triaged

- Within about 15 minutes, a pull request from outside the project is closed automatically, with a
  comment that says why, when its "What and why" section is missing or shorter than 40 characters,
  when it changes more than 500 lines or 50 files, when it has more than 250 commits, when a commit
  is not signed off by its author, or when it changes what decides how the code is checked, built or
  run: `.github/`, `.claude-plugin/`, `hooks/`, `scripts/`, `pyproject.toml`, `uv.lock`,
  `conftest.py`, `.gitattributes`, `docs/FOUNDATIONS.md` and `docs/guarantees.md`. Open an issue for
  those. Drafts are checked once they are marked ready.
- The rest goes to the maintainer, who decides. A pull request whose checks still fail a week after
  it was opened is closed.

By contributing you agree that your work is released under the
[Apache License, Version 2.0](LICENSE).
