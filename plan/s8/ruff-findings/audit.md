# Audit: ruff findings in solution/

ruff 0.17.6 (docker python:3.9-slim, worktree mounted read-only, no host install).
Command: `ruff check --select B023,B904,F401,F841,B007 --target-version py39 solution/`.

## Findings and fixes
The numbers differ from the owner's list by one: B007 appears twice.
- B023 failures.py:696: `field` lambda reads `env`. Fix: `lambda t, env=env: ...`.
- B904 store.py:115 and :359: `raise RuleError(...)` inside `except`. Fix: `from None`
  (the messages are the user-facing text; literals unchanged).
- F401 failures.py:18: `store_mod` unused (no other use in failures.py; no test reads
  `failures.store_mod`). Import removed.
- F841 guard.py:1571: `read = count = 0` -> `read = 0`.
- B007 enforce.py:885 (`rel` -> `_rel`) and backstop.py:421 (`pk` -> `_pk`). The second was not in
  the owner's list; same code, and the gate needs zero findings.

## B023 verdict: not a real bug
The lambda is built, called (inside `way_on`/format arguments) and the function returns in the
same loop iteration; nothing keeps it alive to see a later `env`. Behaviour is identical, so no
failing test is possible. Fixed the plain way.

## Own-text check
Before/after of the critique's command (sorted say_once modules + sha256 of own_text):
identical (sha256 8927f934...b304; same 13 modules).

## Gates
`./check`: all good. `tests/run_parallel.py`: 1513 tests, 0 failures. ruff on the five codes: zero.
No container left; ruff wrote nothing into the tree.

## Mutation
Prediction: removing `from None` at store.py:115 gives exactly one B904 and nothing else.
Run: ruff reported one B904 at store.py:115 and nothing else. Reverted; `git diff --stat` shows
only the intended files.
