# Engineering decisions

Back to [How it is built](design.md#how-it-is-built). This is an index: one short section per area, with
links to the records instead of copies of them. The decision records are in [`docs/adr/`](adr/README.md).

## Testing

Standard-library `unittest` only, no framework. The fast suite runs through `tests/run_parallel.py` (one
process per test module); the modules with wall-clock assertions (`TIMED_MODULES` in that file) run alone,
after the others. Attack cases are seen failing first, then the code, then green ([`plan/workflow.md:40`](../plan/workflow.md), [`plan/testing.md:20`](../plan/testing.md)). There is no coverage
target ([`plan/testing.md`](../plan/testing.md)). A run on 2026-12-08 measured 94% line and 91% branch
coverage, but that number is not recorded anywhere in the repository. The levels are in
[`plan/testing.md`](../plan/testing.md); the counts are in [`verified.md`](verified.md).

## Mutation

Per slice, the reviewer neuters one line the slice hinges on, by hand, after writing a prediction
([`plan/testing.md`](../plan/testing.md), Level 2). There is no mutation tool in CI: mutmut needs pytest
and cannot reach the hook subprocesses, where the behaviour is (owner's decision, 2026-12-08; not measured here).

## Lint and types

`ruff` (rules E, F, W, B, UP, line length 160) and `mypy` (not strict, Python 3.9) are set in
[`pyproject.toml`](../pyproject.toml), where each ignore carries its reason. mypy checks only the files
listed there; a module joins the list once it is annotated. There is no formatter: the existing style is kept.

## CI

[`.github/workflows/tests.yml`](../.github/workflows/tests.yml) runs 16 jobs: the fast suite on 3 operating
systems (Ubuntu, macOS, Windows) x Python 3.9 to 3.13 (15 jobs, 3.9 on Ubuntu 24.04), and one lint job
(ruff and mypy). Windows is informational (`continue-on-error`): a failure there is reported but does not block a
merge, because native Windows is only partly verified ([`verified.md`](verified.md)). A macOS job
that is cancelled with no steps is runner capacity, not a test failure: re-run it (owner's observation, 2026-12-08). Live tests never run in
CI (`SAY_ONCE_E2E` is never set).

## Design

A dispatcher (`bin/say-once`, then `lib/say_once/main.py`) calls one module per concern, each with an
`on_<Event>` function ([how it is built](design.md#how-it-is-built), [ADR 0019](adr/0019-one-python-launch-per-call.md)).
A module that crashes is skipped (fail open). All output is scrubbed once, in `main.build_output`. The
shell splitters (`guard._SEGMENT_SPLIT`, `remember._split_segments`, `scope.split_segments`,
`failures.segments`) are separate on purpose, because each answers a different question; see the comments at
[`guard.py:33-40`](../solution/lib/say_once/guard.py) and the docstring at
[`failures.py:119-123`](../solution/lib/say_once/failures.py).

## Comments

A comment says why, not what. An owner decision in a comment names its ADR or plan file (owner's rule, 2026-12-08).

## Performance

The target is under 200 ms per hook. Bytecode goes to `$CLAUDE_PLUGIN_DATA/pycache` through
`-X pycache_prefix` in `solution/bin/say-once`; where that variable is not set to an absolute path, the wrapper
falls back to `-B` (no bytecode). The measured times, with the machine and the method, including the cache
numbers, are in [`storage.md`](storage.md#hook-timings) and the README ("Measured"). Walks are bounded: folders by
`secrets.MAX_FOLDERS` (5,000) and `.env` files by `_ENV_MAX_FILES` in `secrets.py`; the instruction-file scan
by `MAX_FILES`, `MAX_FILE_BYTES` and `MAX_HOOK_BYTES` in `backstop.py`.

## Git

[ADR 0017](adr/0017-merge-commits-only.md): merge commits, never squash, rebase or force-push; one pull
request per slice. Lane branches are deleted after landing ([`plan/workflow.md:55`](../plan/workflow.md)).
