# Secrets

Back to the [README](../README.md).

- **One write path.** Only `store.py` writes `.say-once/rules/`, and every write passes the scrubber.
- **The scrubber** (`secrets.py`) redacts values read from your `.env` files, known token shapes
  (private keys, `sk-`, GitHub, npm, AWS, Slack, `Bearer`, URL credentials) and random-looking
  strings, `NAME=value` with a secret-looking name, values under secret-looking JSON and YAML
  keys, prose such as "the password is X", and the value after `--password`-style flags
  or glued to `mysql -p`. It replaces them with `[secret]`. A shell variable reference such as
  `$STAGING_API_KEY` is kept: it names where the value lives (but `{ token: ${TOKEN}}` loses its closing brace and the reference). Rule text is
  scrubbed before it is stored, and again before most output.
- **Paths say-once wrote.** A path field (`scope.paths`, `anchors`, `until.path_exists`,
  `until.path_absent`, `check.glob`) that holds a random-looking folder name is kept when the
  folder exists in the project, and also on a rescan when its bytes are exactly what say-once last
  wrote, checked against a hash in the data folder (`rulepaths.json`, see
  [storage](storage.md)). Only the random-name check is skipped: `.env` values and token shapes are
  redacted every time, and a field you edited by hand is scrubbed in full.
- **Commit hashes.** A hash stays readable only when git confirms it is a commit in this project's
  repository; every other hash-like string stays redacted. Without git, a hash of up to 23 hex characters stays readable and a longer one (24 or more) is redacted.
- **The guard** (PreToolUse) refuses the common ways to change `.say-once/`: file tools, Bash
  writes, `cd`, `chmod`, `touch`, and python, node, perl or ruby one-liners that name it. A `find`
  with `-exec` may read it through a plain reader (`cat`, `head`, `grep`, ...) and nothing else. A
  command that names `.say-once` may pipe (or use `xargs`) only into a reader, so
  `find .say-once | xargs rm` is refused, also after a heredoc or a comment. On such a command
  (or one that names `CLAUDE.md` or `.claude/rules`), the text inside `$(...)`, `<(...)`,
  `>(...)` and `( ... )`, and each text between two backticks, is judged as its own command, with
  quotes, heredocs and comments ignored. So a writer is refused there even when it only appears in
  quoted text, such as a commit message that holds `$(rm -rf .say-once)`. For
  `CLAUDE.md`, `CLAUDE.local.md` and `.claude/rules`, a file-tool write is refused only when the new
  text holds a secret. A file counts as one of them by where it really points, not by its name: a
  link to `CLAUDE.md` (or a hard link), a `*.md` under a linked `.claude` or `.claude/rules`. A Bash
  command that writes one of them is refused when it expands a
  variable, reads the environment or names an env file, or when it holds a secret shape. A Bash
  command that only names one of them and holds a secret shape is refused too. It is also refused
  when a file it copies, links, moves or reads into one of them holds a secret, judged as the
  backstop would judge the result. Use Edit.
- **The store watcher** (see ["What it writes"](storage.md#what-it-writes-and-where)) keeps `.say-once/` to scrubbed rule files.
- **The backstop** (`backstop.py`) looks at the result, because a shell can hide what it writes. It
  scans `CLAUDE.md`, `CLAUDE.local.md` and `.claude/rules/**/*.md` in the project (following a
  linked `.claude`, `.claude/rules` or folder inside it), `CLAUDE.md` in
  the folders above it (`CLAUDE.local.md` too) and in the Claude config folder, at SessionStart,
  after tool calls that could write a file, and at Stop. It reports file and line, never the
  value, and tells Claude to replace the secret with where it lives. For a file outside the
  project it tells Claude not to edit it and to tell you. At Stop it blocks Claude at most once
  per session for each such line, and only for a strong hit (a `.env` value, a known token shape
  or a high-entropy string). It never writes an instruction file itself. After a shell command that
  only reads (see the read-only list in [Known limits](limits.md#known-limits)), it skips the scan.
- The limits of all this are in [Known limits](limits.md#known-limits).
