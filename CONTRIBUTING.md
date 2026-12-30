# Contributing

Thanks for looking. A few things that will make a change easy to accept.

## Before you write code

Open an issue describing the problem. For a new visual engine, say which engine,
its licence, and what you actually ran.

## Standards

- Python 3.10+, standard library only for the core. A new runtime dependency needs
  a strong reason; most things have a 60-line standard-library answer.
- Modules in `src/r2v/modules` must not import adapters. Adapters must not import
  modules above `core`.
- Every new behaviour gets a test at the lowest level that can prove it. A check
  that has never failed is not a check: add the failing case too.
- Do not label anything production-ready that has not been run. Say what you ran.
- No secrets, keys, tokens, personal data or absolute paths from your machine.
  Run `python3 scripts/check_secrets.py` before you push. The workflow file for it
  ships in the tree but does not run here yet, so the check is yours to run.

## Commits

Small, focused commits with a message that says why, not just what. The changelog
gets an entry for anything a user would notice.

## Pull requests

Describe: what changed, what you ran, what you did not run, and any trade-off you
made. If you changed a schema, say which artifacts need migrating.

## Licence

By contributing you agree your work is licensed under MIT, the licence of this
project.
