# Audit: code-quality (ruff config, lint and types in CI, type hints)

Branch feat/code-quality, from main 20e3431. Ruff 0.17.6, mypy 1.19.1 (the first mypy that resolved
on python:3.9-slim; pinned in CI). Both ran in the local python:3.9-slim image, worktree mounted
read-only, no venv on the host. `free -m` showed about 14.5 GB free first. No container is left
(`docker ps -a` empty).

## Line length

160. The longest line is 160 (tests/test_store_redteam.py); solution/ tops out at 138.
`ruff check` with E501 at 160 is clean.

## Ruled out of scope (config, with reasons, in pyproject.toml)

- Global: UP031 (170 hits in solution, printf formatting everywhere; a rewrite is a refactor) and
  UP004 (16 `class X(object)` in solution; removing the base is not an annotation).
- say_once_run.py: UP036 (the bare wrapper checks the Python version on purpose).
- tests/**: F401 (`import support` is used for its side effect on sys.path), F841, E741, E731,
  B007, B023, B904, UP008, UP021, UP022 (all edits to test code, which the task does not allow).
- keep-runtime-typing = true (test_packaging.py:110-112 rejects `X | Y` annotations).
- tests/fixtures excluded (frozen copies).
- No ruff finding was fixed in code on this branch.

## Annotated signatures (59 module-level functions, all `-> ...` plus parameters)

store 20 (17 public helpers plus on_SessionStart, on_PostToolUse, on_Stop), main 8, remember 5,
scope 2, failures 4, enforce 6, expire 4, tidy 5, backstop 4, guard 1.
`ctx` is left unannotated everywhere (no import of a say_once module for types). Class methods,
nested functions and variables are not annotated; say_once_run.py is untouched.
Types come from `from typing import Any, Optional` under `TYPE_CHECKING = False` /
`if TYPE_CHECKING:`; no runtime typing import (`typing` not in sys.modules after loading all ten
modules, same as main).

mypy (`python_version = "3.9"`, `follow_imports = "silent"`, explicit `files`, non-strict): clean on
the ten modules. Three `# type: ignore[var-annotated]` with a reason: store.py (`out`, `hits`) and
enforce.py (`seen`); annotating the variable would add a string constant to the function and change
own_text.

## Diff check

`git diff main -- solution/`: 59 changed signature lines, `from __future__ import annotations` and
the TYPE_CHECKING import block in each of the ten modules, and the three comment-only edits above
(code unchanged on those lines). Nothing else. Own_text sha256 with all ten modules loaded
(path-normalised) is identical on main and on the branch; the loaded say_once module list is
identical.
Note: main's `hash()`-free check ran from a `git archive` copy in the scratch folder.

## Gates (local)

- ruff check solution tests: pass. mypy: pass.
- Full suite (`python3 -B tests/run_parallel.py`): 1525 tests, 0 failures, 19 skipped.
- tests/run-py39 (docker): 0 failures, 120 skipped (no git or make in the image, as designed).
- ./check: all good.

## Planted failures (both reverted; the diff and `git status` match what they were before)

- Prediction first: an unused `import json` in scope.py makes ruff fail with one F401 and mypy stay
  green. Result: ruff "Found 1 error" (F401), mypy "no issues found".
- Prediction first: `def writes() -> str` in store.py makes mypy fail with one return-value error
  and ruff stay green. Result: mypy "Incompatible return value type (got int, expected str)", one
  error; ruff "All checks passed".
- Nothing pushed.

## Not confirmed here

- The CI lint job itself, the matrix on every OS and Python version (Windows is
  `continue-on-error` in tests.yml and stays so), and the 21:00 UTC deadline: only CI can show them.
- Conflicts with the task: Revision 1 says to use `str | None` in annotations; that is rejected by
  tests/test_packaging.py, so the annotations use `Optional[...]`.
