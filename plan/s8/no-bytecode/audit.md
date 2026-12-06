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
