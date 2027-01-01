# Security

## Reporting

Report a vulnerability privately to the maintainer rather than in a public issue.
Include what you did, what happened, and what you expected.

## What this project does with credentials

It stores none. Every external service is optional and configured by environment
variables (`R2V_*`), and `.env` is gitignored. `.env.example` contains placeholders
only.

## The attack surface worth knowing about

- **Engines are external programs.** An adapter runs a command built from a scene
  specification. A scene's `content.template` is passed to a build command; do not
  point a project at scenes you did not write.
- **Captured pages execute JavaScript.** `tools/capture_frames.mjs` loads a page in
  headless Chrome. Only capture pages produced by engines you trust.
- **Discovery makes outbound HTTP requests** to arXiv, OpenAlex and Crossref with a
  fixed user agent. It sends no project data. The one credential it may send is your
  free OpenAlex key (`OPENALEX_API_KEY`), to OpenAlex only; it is removed from logged errors.
- **Paper text is untrusted input.** Extracted text can contain instructions. The
  framework treats it as data; a stage that follows instructions found inside a
  paper is a bug worth reporting.

## The secret scan

`scripts/check_secrets.py` scans the tree for key-shaped strings and known
credential file names, and exits non-zero on a hit. Run it before every push:

```bash
python3 scripts/check_secrets.py
```

A GitHub Actions workflow runs it on every push and every pull request, so the
scan is automatic. Run it locally anyway before you push: a failed CI run is a
slower way to learn what the script would have told you in a second.
