# Audit: wrapper-speed (executor: Sonnet 5.5, claude-sonnet-5-5)

Branch perf/s8-wrapper-speed from main eb8e8b4. Task read with Revision 1 (wins).

## What changed
- `solution/bin/say-once`: `good()` (a Python launch) replaced by `usable()` (executable and not on the
  skip list). Exports `SAY_ONCE_INTERNAL_PY`, `SAY_ONCE_INTERNAL_WRAPPER` (absolute, from `$here`),
  `SAY_ONCE_INTERNAL_SKIP`, then `exec`s as before (`-s -E -B`, same command line).
- `solution/lib/say_once_run.py`: imports only `os`, `sys`; version check first; too old: appends
  `SAY_ONCE_INTERNAL_PY` to the skip list and `os.execv("/bin/sh", [sh, wrapper, *args])`; exits 0
  silently if the variables are missing, the path is already listed (loop bound), or `execv` fails;
  normal path pops the three variables before `from say_once.main import run`.
- ADR 0019 plus its README line; `docs/limits.md` (broken vs too-old Python) and `docs/storage.md`
  (the wrapper no longer runs `python3 -c`).
- `tests/test_s8_wrapper_speed.py`, 20 tests, every subprocess has a timeout.
Design is the one suggested in the task; no cache built or found better.

## Conflicts with the contract
None found. Behaviour change per Revision 1: an executable `python3` that crashes before the entry is
no longer skipped (pinned by `CrashesOnStart`, comment names the revision).

## Tests, on main versus now (new tests run against the old wrapper and entry)
Pass on main (pin today's behaviour): TooOldLinux (session start off, status off, other hook silent, no
leak), StdinReaches, DarwinCopy (all five), WrapperSyntax, TooOldLinux.test_started_once_then_off.
Fail on main (7): CrashesOnStart; LaunchCount x2 (normal path starts Python twice there); Entry
version-check-first, normal-path-removes-variables, no-variables-exit-quietly, no-loop. All pass now.

## Mutations (prediction written first, in the task run before the runs)
- M1 entry skips the check (`if False:`). Predicted: too-old Linux off tests, Darwin copy tests, Entry
  tests fail; launch-count green. Got 10 failures: 4 Darwin, 3 Entry, 3 TooOldLinux. Matches.
- M2 wrapper keeps a `-c` launch in `usable()`. Predicted: the two launch-count tests fail. Got those
  two plus `CrashesOnStart` and `test_started_once_then_off`, both of which also depend on the single
  launch / no probe: expected on reflection, my prediction was too narrow.
- M3 (reviewer's, also run by me) wrapper ignores the skip list. Predicted: Darwin and Linux too-old
  tests fail by timeout. Got 9 errors (timeouts), 180 s run, all others green. Matches.
All three reverted; `diff` against the saved copies empty, tree status shows only intended changes.

## Timings (14 cores, other lanes running; load average in the table)
Hook: `hook PreToolUse`, 50 calls, interleaved before/after, before = `git archive` of main in scratch.

| run | before ms/call (load) | after ms/call (load) |
|---|---|---|
| 1 | 103.9 (3.62) | 89.6 (3.49) |
| 2 | 107.7 (3.37) | 90.5 (3.26) |
| 3 | 107.7 (3.16) | 88.9 (3.07) |
| median | 107.7 | 89.6 (about 17 % less) |

Serial suite, `python3 -B -m unittest discover -s tests`, interleaved, two series of three.
Series 1 after-runs failed one test, `test_no_bytecode_written`, because a `__pycache__` appeared in
`solution/lib/say_once` (first run: my new test spawned Python without `PYTHONDONTWRITEBYTECODE`,
fixed in the test; runs 2 and 3 of that series failed the same way and I could not explain why: no
single test module or full run recreated it afterwards). Timings are kept, the failure does not change them.

| series | before s (load) | after s (load) |
|---|---|---|
| 1 | 56.4 (1.9), 60.4 (3.0), 65.1 (5.3) | 52.2 (2.2), 54.9 (2.9), 66.1 (6.2); rc 1 |
| 2, clean | 61.3 (3.8), 54.8 (3.8), 62.3 (3.9) | 66.8 (4.8), 66.4 (5.6), 57.6 (4.3); rc 0, no pycache |

Suite medians: series 1 60.4 vs 54.9; series 2 61.3 vs 66.4. The suite saving (about 4 to 8 s expected)
is inside the load noise and not shown by these runs; after has 20 more tests than before. The hook
saving is clear and consistent.

## Gates
Suite green (1191 tests, skipped 2); `SAY_ONCE_TEST_NO_GIT=1` green (skipped 94); `tests/run-py39`
green in Docker (1191 tests); `claude plugin validate solution`: passes, one warning about `bin/` that
exists on main; `./check` all good; `sh -n` and `dash -n` ok (also a test); `git merge-tree` against
origin/main: clean.

## Not verified here
- macOS itself (the Darwin branch ran on a copy with stubs, on Linux); CI on macos-latest and
  windows-latest.
- The `execv`-failure branch (fail open) has no test: it needs `/bin/sh` missing.
- The suite speed-up (noise).
