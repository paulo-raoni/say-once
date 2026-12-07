# Audit: no-bytecode

Executor model: Sonnet 5.5.

Cause 1 (reproduced, confirmed): `tests/test_s8_cli_and_cycles.py` imports `say_once` (inside a test)
without importing `support`, so it never set `sys.dont_write_bytecode`. Run alone without -B
(`python3 -m unittest test_s8_cli_and_cycles` from tests/, or `python3 tests/test_s8_cli_and_cycles.py`)
it wrote `solution/lib/say_once/__pycache__`. Full discovery was already clean because an earlier module
imports `support` first. Fix: the module sets the flag itself (smallest change; one line, no shared hook).
Before: loop over every test file run alone on a clean tree, only this file left a pycache under solution/.
After: same loop, nothing under solution/; full `unittest discover -s tests` without -B leaves nothing under solution/.

Cause 2 (hardening, no reproduced write): `try-plugin`, `./check` and the e2e harness's `claude -p` env did not
carry PYTHONDONTWRITEBYTECODE. Added to all three. CI already sets PYTHONDONTWRITEBYTECODE=1 and runs `python -B`
(confirmed in .github/workflows/tests.yml). `scripts/make-sample` runs no Python.

Not fixable: `tests/__pycache__` (support and the first test module, compiled before the flag can be set) appears
under bare `unittest discover` without -B. It is outside solution/, gitignored, and not checked by
test_no_bytecode_written. Only -B or the env var avoids it.

Gates: suite 1146 tests OK (skipped=2) in about 53 s; ./check All good. test_no_bytecode_written unchanged.

## Landing review
Reviewer model: Opus 5.5 (fresh context, did not write the lane).

Verdict: **land**.

| Check | Result |
|---|---|
| Scope | `git diff main...HEAD`: only `check`, `try-plugin`, `tests/e2e/_harness.py`, `tests/test_s8_cli_and_cycles.py` and this audit. Nothing under `solution/`; `test_no_bytecode_written` unchanged. |
| Cause on main | A `git worktree add` of main (ba5ef3e) in a scratch folder: `python3 -m unittest tests.test_s8_cli_and_cycles` without -B left `solution/lib/say_once/__pycache__`. Same command on the branch: nothing. Scratch worktree removed. |
| Other modules | Ran every `tests/test_*.py` and `tests/e2e/test_*.py` alone from `tests/` without -B (e2e skipped, imports still run), plus full `unittest discover` without -B: no `__pycache__` under `solution/`. The two modules with no `support` import (`test_s8_learn_import`, `test_s8_jobs23`) import other test modules first, which set the flag. |
| Shell and Python | `bash -n` on `check` and `try-plugin`, `py_compile` on both Python files: clean. The export in `check` comes after `set -euo pipefail` and touches nothing else; the `try-plugin` line joins the existing env prefix of `exec claude`; the harness adds one key to the child env. |
| Other entry points | CI sets the env var and runs `python -B`; `tests/run-py39` passes both; `plan/s8/code-review/time-hooks.py` runs the plugin only through `bin/say-once`, which already sets both. |
| Gates | `./check` "All good"; suite with -B: 1146 tests OK (skipped=2) in 52 s. |

Note for landing: main moved on (#82) after this branch was cut, so a two-dot `git diff main` also shows
the README line and the random-path-line audit as reverted. They are not part of this lane; rebase onto
main before landing (no file overlap). No separate mutation run: the reproduction on main is the
unfixed line, and it fails as predicted.
