# Audit: env files with a byte-order mark (red-team W1)

## Change
- `secrets._read_env_values` now opens env files with `utf-8-sig`. It is the only reader of env
  files (every other module gets the values through `secrets.load_env_values`).
- New `tests/test_s8_env_bom.py`: 4 attack cases x env names (`.env`, `.env.local`,
  `.env.production`, `config/app.env`, `.envrc`) x with and without `export`, plus a no-BOM control
  class (same cases, today's behaviour). Fake value only.

## Gates
- `./check`: all good (run with the untracked red-team report moved out of the worktree for the
  run, because its fake secrets trip the "no secrets" check; moved back, not committed).
- `tests/run_parallel.py`: 1537 tests, 0 failures, 19 skipped (free memory was 13 GB first).
- ruff 0.17.6 and mypy 1.19.1 in python:3.9-slim, worktree read-only: clean. No container left.

## Evidence
- Before the fix: 26 failures in the new file, all in the BOM classes; the control class was green.
- Mutation (reverted the encoding only). Prediction: the same 26 BOM cases fail, control stays
  green. Result: 26 failures, control OK. Restored; the diff holds the one-line change.
- `scrub` itself is BOM-safe: a leading BOM before `DB_PASSWORD=...`, `password: ...`, `Bearer ...`
  or a token shape is still scrubbed (checked by hand; `own_text` untouched).

## Other readers of user files (BOM-safe or not)
| Reader | BOM effect | Action |
|---|---|---|
| secrets.py:795 env files | leak (W1) | fixed |
| written.py `_read_file` (CLAUDE.md, rules; utf-8) | BOM stays as U+FEFF in line 1; scrub and judge still match | safe |
| written.py:127 `_scoped_front_matter` (`startswith("---")`) | a BOM before `---` makes a scoped `.claude/rules` file look unscoped, so it is scanned as ordinary text: extra scanning, no leak, no missed guard | not changed |
| written.py:339, 376, backstop.py:300, state.py:96, store.py json loads of our own files | a hand-BOM'd JSON file fails to parse and is skipped (fail-open); our writers never add a BOM | not changed |
| guard.py:1585, enforce.py:488/1215 (bytes decoded utf-8) | BOM stays in text; matching unaffected | safe |
| tidy.py:191 CLAUDE.md hand lines | BOM glued to line 1; at most a comparison miss for a duplicate, no secret involved | not changed |
| gitignore, settings | not read by the plugin's Python | n/a |

Not confirmed: the plugin's behaviour inside a live Claude Code session (no `claude` run).
