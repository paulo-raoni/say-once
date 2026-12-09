# Changelog

## 1.0.0 - 2026-12-09

First release.

### Added

- The six jobs: remember a rule with who, when and why; bring it back where it applies; end it when
  its condition is met; learn from a command that fails; keep CLAUDE.md short; block a rule that
  keeps being broken.
- Secret handling: secrets are scrubbed before anything is stored and from most output, with no
  network and no model calls ([Secrets](docs/secrets.md)).
- Extensions: retire a rule that never comes up, turn a failing command into a rule, back a rule
  with a check, enforce rules already written in CLAUDE.md, and bring rules back after a compaction.
- say-once's own add, list, why, check and tidy calls run without a permission prompt, on every turn
  and in subagents, when Claude uses the plugin's full path; a bare `say-once` call is never
  approved; on native Windows they still prompt in practice ([Known limits](docs/limits.md)).
- A compiled-Python cache in the plugin's data folder: median hook time 104 ms before, 51 ms with
  it, about 208 ms for the first hook after an install or upgrade ([Storage](docs/storage.md)).
- The guard refuses Claude's attempts to forge a hook call or lift a block itself. A disguised
  lift (a name built from pieces, encoded or read from a file) is not caught by a text check; see
  [Known limits](docs/limits.md).
- `.env` files with a byte-order mark, or in UTF-16, are read; UTF-16 without a mark and UTF-32
  are not ([Known limits](docs/limits.md)).
- Native Windows (with Git for Windows), as well as macOS and Linux; WSL2 also works.

### Verified

What was checked, and what was not, is in [Verified](docs/verified.md).

- The one-line and two-step shell installs on Claude Code 2.1.336 and 2.1.337, and the in-session
  install on 2.1.339.
- Live tests on the final code (Claude Code 2.1.340): Opus 5.5 passed 15 of 15 test files, Sonnet 5.5
  14 of 15. The one that fails, `test_s3_failures`, fails because the model does not re-run
  `make test` after the refusal of `npm test`.
- Three blind gradings.
- The fast suite in CI on Ubuntu, macOS and Windows, Python 3.9 to 3.13.
- Native Windows, by hand inside Claude Code on one machine: jobs 1, 2, 5 and 6 and the secrets
  check. Jobs 3 and 4 there ran in CI only.
- Compaction recovery was checked by running the hooks; in one live session on 2.1.339 only the
  scoped-rule reminder was seen coming back.

Demo video: https://youtu.be/5sRC911s6d0
