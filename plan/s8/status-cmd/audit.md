# Audit: status-cmd (`say-once status`, `/say-once:status`)

Executor: Sonnet 5.5 (claude-sonnet-5-5). Branch `feat/s8-status`, origin/main merged in (already up to date).

## Owner module
`remember.py` (`cmd_status` and `status_counts`, entry in `COMMANDS`), per critique F3: `status`
loads exactly what `list` loads, and no change to `main.MODULES` is needed. It reads through
`common.store(ctx).list(None)`, the store read `list` uses. Only public store names are used
(`store_mod.is_global`); no import of `main`.

## Definitions (the screen says each in words)
- Hooks ran this session: `SAY_ONCE_PROJECT` is set (the SessionStart hook exports it). A person can
  set it by hand; the screen says so. No other honest signal exists in Claude's Bash (F5).
- Python: `sys.executable` and `platform.python_version()`; no second detection (F10).
- Project root: `ctx.root`. Rules folder: `<root>/.say-once`, or "(not created yet)". The per-person
  data folder is not shown: the CLI never has it (F1); one line says only hooks know it.
- active = status active = what `list` shows. scoped = active and not `is_global`. blocked = active
  and mode block; written `w-` rules are not counted (the screen says so). ended = every other
  status, by name (retired, expired, stale, superseded). active + ended = what `list --all` shows.

## Files
`solution/lib/say_once/remember.py`, `solution/commands/status.md` (grant exactly
`Bash("${CLAUDE_PLUGIN_ROOT}/bin/say-once" status *)`, model-invocable, body as in rules.md),
`solution/bin/say-once` (the missing-Python message, `status` only), `README.md` (step 1, commands
table, Troubleshooting clause), `tests/test_s8_status.py`.

## Wrapper
When Python is missing and `$1` is `status`, it prints one line (Python 3.9+ not found, see
Troubleshooting) to stdout and exits 0. Tests: only `status` prints; `list`, hooks and no-argument
stay silent (the existing packaging test is untouched and still green); a missing `lib/` with Python
present prints nothing.

## Tests and fail-first
14 tests in `tests/test_s8_status.py`: counts (empty, active = list, scoped, blocked, ended per
status, active+ended = list --all), the whole screen by CLI, "not seen" without SAY_ONCE_PROJECT,
no rules folder, read-only (project and data folders byte-identical with `os.lstat` mtime_ns, and no
`.say-once/` created), the wrapper without Python (3 tests), the slash command's grant.
Fail-first: the file run against a `git archive` of origin/main: 6 failures and 6 errors of 14.

## Mutation
Prediction (made before the run; I did not write it to a file first, only in my working notes):
changing `status == "active"` to `== "retired"` in `status_counts` must fail the four count tests
that use rules (active = list, scoped, blocked, ended) and the whole-screen test; must stay green:
empty counts, no-rules-folder, hooks-not-seen, read-only, wrapper, grant tests.
Result: exactly those 5 failed, 9 stayed green. Reverted; the file matches its pre-mutation copy
(checked by grep and by the later full runs).

## Gates
- Suite: 1098 tests, 48.5 s, OK (skipped=1). With SAY_ONCE_TEST_NO_GIT=1: 47.5 s, OK (skipped=75).
- The new file runs in about 0.5 s.
- `claude plugin validate solution`: passed (with the usual warnings).
- `./check`: all good.
- `git merge-tree` against origin/main: clean.
- `tests/run-py39` (docker, Python 3.9): 1098 tests OK (skipped=78), 87 s.

## Traps (F8)
No "global" in the new strings; the new strings are few and plain (they enlarge `secrets.own_text`:
a `.env` value of 24 characters or fewer that is a substring of them would no longer be redacted in
output, same as for any new text in remember); remember does not import main.

## Not verified
README line 65 ("runs without asking too") is not extended to `/say-once:status`: not checked live in
`claude -p`, so it was left as it is. `/say-once:status` itself was not run inside Claude.

## Visible result (scratch project: 1 block rule, 1 path-scoped rule, 1 retired)
```
say-once status
Hooks ran this session: yes (SAY_ONCE_PROJECT is set; a person can also set it by hand)
Python: /usr/bin/python3 3.14.4
Project root: <scratch>/v
Rules folder: <scratch>/v/.say-once
Per-person data folder: known only to the hooks, not shown here
Active rules: 2 (what `list` shows)
  scoped: 1 (active, limited to paths, commands or keywords)
  blocked: 1 (active, mode block; written rules are not counted)
Ended rules: 1 (`list --all` adds them): retired 1, expired 0, stale 0, superseded 0
```
