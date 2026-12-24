# Security

MiCerv is an experiment, mostly written by LLMs, and it has never had an external security audit.

## Reporting a vulnerability

Report it privately through GitHub's
[private vulnerability reporting](https://github.com/acpdk/micerv/security/advisories/new)
(the **Security** tab of this repository, **Report a vulnerability**). Please do not open a public
issue for something that could be exploited.

Useful details are the commit you tested, how to reproduce it and what an attacker gains.

## What to expect

This is a personal project, so there is no fixed response time. Reports are read and answered in the
private advisory. An exploitable issue stays private until its fix is merged; then the advisory is
published, with credit unless you prefer otherwise.

## Scope

Only the latest `main` is supported. Everything in the repository is in scope: the command, the
hooks, the skills and the workflows. `--command` runs the program that you name, by design.
