# Testing policy

Owner's policy (2026-12-04), proposed with the planning session and agreed by the owner. Every
slice's `TASK.md` names the levels it needs. Keep it an MVP: stdlib `unittest` only, no test
framework, no coverage targets, no test for something that cannot break.

## Level 1: fast, on every change (whole set under 60 seconds, owner 2026-12-05)

`python3 -B tests/run_parallel.py` (since 2026-12-07; owner's answer that day). It runs each test
module in its own process, one per core, then the modules with wall-clock limits on their own, and
takes about 35 to 65 s on the 14-core dev machine, depending on load. CI and `tests/run-py39` use it. The serial command
`python3 -B -m unittest discover -s tests` still works and runs the same tests (about 60 s).

- **Unit tests:** pure functions in-process (scrubber, glob matcher, cue detection, rule
  validation, block rendering).
- **Hook-contract tests:** real hook JSON on stdin to `solution/bin/say-once hook <Event>` in a temp
  project. They check stdout (the exact JSON shape the hooks docs give), the exit code and the files
  written. One subprocess per behaviour, not per assertion, so the set stays fast.
- **Attack tests:** a fake secret, built at runtime by concatenation, planted through every path
  into the store, the data dir, CLAUDE.md edits, stdout and stderr. Each attack is seen failing
  once, against a neutered scrubber, before it is trusted.

## Level 2: only when a slice lands

- **Mutation check (reviewer):** the prediction is written first. Neuter one line the slice hinges
  on, different from the executor's, then run, compare, revert, and show the tree is clean.
- **End to end:** `SAY_ONCE_E2E=1 python3 -B -m unittest discover -s tests/e2e`.
  - Without the variable it skips, because it spends the owner's usage.
  - It runs `claude -p --model haiku` with try-plugin's flags, across two sessions, on a sample made
    by `scripts/make-sample` under the home folder, outside the repo and outside any scratchpad.
  - Each slice adds its own scenario file. It cleans up the transcript and data folders it created.
- **Python 3.9:** the fast set in the official `python:3.9` image:
  `tests/run-py39` runs `docker run --rm -v <repo>:/w:ro -w /w python:3.9-slim python -B
  tests/run_parallel.py`, the parallel runner, not `unittest discover`. If docker is not available
  it says so and exits non-zero; it never reports a pass it did not run.
- **Empty folder, no git:** the fast set with `SAY_ONCE_TEST_NO_GIT=1`, so every test project is a
  bare folder with no `.git` and no CLAUDE.md.

## Level 3: the owner

A look through `./try-plugin` on the sample project, in batches. The audit of each slice says what
to try and what should happen.

## Models for end-to-end runs (owner, 2026-12-04)

- haiku: the quick smoke only.
- Sonnet: every proving run.
- Opus: the final pass of each scenario.

The e2e files take the model from `SAY_ONCE_E2E_MODEL` (default `sonnet`); switching them is an S7
fix lane. Every audit records which model each run used.
