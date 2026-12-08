# Changelog

## 1.0.0 - YYYY-MM-DD

First release.

### Added

- The six jobs: remember a rule with who, when and why; bring it back where it applies; end it when
  its condition is met; learn from a command that fails; keep CLAUDE.md short; block a rule that
  keeps being broken.
- Secret handling: secrets are scrubbed before anything is stored and from most output, with no
  network and no model calls ([Secrets](docs/secrets.md)).
- Extensions: retire a rule that never comes up, turn a failing command into a rule, back a rule
  with a check, enforce rules already written in CLAUDE.md, and bring rules back after a compaction.
- Native Windows (with Git for Windows), as well as macOS and Linux; WSL2 also works.

### Verified

What was checked, and what was not, is in [Verified](docs/verified.md).

- The one-line and two-step shell installs on Claude Code 2.1.336 and 2.1.337, and the in-session
  install on 2.1.339.
- Live tests on Sonnet 5.5 and Opus 5.5, and two blind gradings.
- The fast suite in CI on Ubuntu, macOS and Windows, Python 3.9 to 3.13.
- Native Windows, by hand inside Claude Code on one machine: jobs 1, 2, 5 and 6 and the secrets
  check. Jobs 3 and 4 there ran in CI only.
- Compaction recovery was checked by running the hooks, not yet in a live session.
