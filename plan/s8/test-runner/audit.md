# Audit: S8 lane "test-runner"

Model: Sonnet 5.5 (claude-sonnet-5-5), executor.

## Step 1: isolation (written before the runner)

Checked on this branch with grep over `tests/*.py` and `tests/support.py`, against the critique's list.
- Temp folders: all made by `tempfile.mkdtemp`; no `gettempdir()`, no fixed path written. Every `/tmp`
  hit in tests is text inside a command the guard classifies (test_enforce, test_hardening_2,
  test_written_rules), never a path the test writes. No collision.
- Data folders: `CLAUDE_PLUGIN_DATA` is per test; no `SAY_ONCE_DATA` or `XDG_*` anywhere. No collision.
- HOME: set per test or patched in process and restored; other runs only stat the real `~/.claude`. No collision.
- Ports and sockets: none found (`-Dserver.port=8081` is fixture text). No collision.
- Writes in the checkout: none found; REPO is read only. No collision.
- Locks: `fcntl.flock` on a file in the per-test data folder. No collision.
- Environment set by one module for another: each restores what it changes, and each module gets its own
  process in the runner. No collision.
- Test files changed: none.
- Timing-sensitive tests (the real parallel risk): test_s8_fix_secret_nested Linear.test_chains and
  WorstShapeTiming, test_hardening_3 test_the_scan_costs_nothing_on_other_commands, test_s8_redteam
  Performance.

## Built
- `tests/run_parallel.py`: one `sys.executable -B -m unittest discover -s <folder> -p <module>` process per
  module, `-j` (default `os.cpu_count()`, 1 if None), `--folder` (default: the runner's own folder),
  `--timeout` (default 300 s; the whole process tree is killed: new session and `killpg` on POSIX,
  new process group and `taskkill /T` on Windows), stdin is DEVNULL, only `-v -q -f -b -c` pass through
  (others exit 2). Largest file first. Counts come from unittest's `Ran N tests` and `OK`/`FAILED (...)`
  text; a module fails on a non-zero exit, no `Ran` line, zero tests (exit 5 included), or any failure
  or error. Failing modules print first; one summary line; exit 1 if none found. No bytecode written.
- `tests/test_run_parallel.py`: 12 tests on fixtures in a temp folder.
- CI runs the runner on every OS; `tests/run-py39` runs it; docs/design.md line 23 and
  docs/verified.md lines 12 and 25-26 updated (the stale "about 50 s" is now 13 s parallel, 60 s serial).
- `./check` and `plan/testing.md` untouched, as decided.
- Test files changed for isolation: none (no collision found).

## Timings (this machine, 14 cores; load = 1-minute average)
- Serial, three runs: 61.6 s, 61.9 s, 62.2 s; 1183 tests (1171 + the 12 new), 2 skipped; load 1.7 to 2.9.
- Runner, three runs at load 5.2 to 5.3 (other lanes running): 13.8, 12.5, 12.4 s; 52 modules, 1183 tests, 2 skipped.
- Ten back-to-back runs at the default, started with load under 4: 12.6, 13.2, 13.3, 13.1, 13.5, 13.3,
  13.6, 13.3, 13.2, 13.5 s; zero failures, so no timing-test flake seen.
- `-j 1`: 63.9 s, 1183 tests, 2 skipped (same counts as serial).
- `SAY_ONCE_TEST_NO_GIT=1`: serial 58.1 s, 94 skipped; runner 13.1 s, 94 skipped.
- `tests/run-py39` (Docker, Python 3.9, no git): all 52 modules pass, 29.2 s, 99 skipped.

## Mutations (predictions written before each run)
1. Ignore the exit code only (the exit-code branch disabled). Prediction: only the fixture that prints OK
   then exits 3 at shutdown fails; the self-kill, import-error and zero-test fixtures stay green because
   the missing or parsed summary still catches them. Result: exactly that one test failed. Matched.
2. Count a zero-test module as fine (both "ran zero tests" reasons removed). Prediction: only
   test_a_module_with_zero_tests fails. Result: exactly that one. Matched.
Both reverted from a saved copy; `git diff` empty afterwards.

## Gates
Serial suite and runner, with and without `SAY_ONCE_TEST_NO_GIT=1`: green. `tests/run-py39`: green.
`./check`: All good. `git merge-tree --write-tree origin/main HEAD`: clean. No `__pycache__` left in tests/.

## Not confirmed here
CI on macOS and Windows (the runner uses `taskkill` and `CREATE_NEW_PROCESS_GROUP` there, untested here).

## Landing review

Reviewer: Opus 5.5 (claude-opus-5-5), a fresh context that did not write the runner or the task.

### Mutation (prediction written before the run)
Line mutated: `tests/run_parallel.py:86`, `reasons.append("crashed: exit %s and no unittest summary" % rc)`
replaced by `pass` (the "no summary" decision; the executor mutated the exit-code branch and the
zero-test branch, not this line). Prediction: all 12 tests in `tests/test_run_parallel.py` stay green,
because every fixture without a summary (the self-kill) also exits non-zero, which line 90 catches; no
fixture exits 0 with no summary, so nothing exercises this line. A probe with a module that runs
`os._exit(0)` at import goes from red to green.
Result: all 12 runner tests stayed green, and the `os._exit(0)` probe went from exit 1 (`crashed: exit 0
and no unittest summary`) to exit 0. Matched the prediction, so the line is right today but no test
holds it (finding 2). Reverted from a saved copy; `git diff --stat` afterwards showed only this audit
file, and `tests/run_parallel.py` has no change.

### Runs on the real suite (this machine, 14 cores; load = 1, 5, 15-minute averages at the start)
- Runner: 14.3 s, load 3.54 / 4.31 / 3.88; 14.4 s, load 4.96 / 4.60 / 3.98. Both exit 0, 52 modules
  reported of 52 `tests/test*.py` files found, 1183 tests, 2 skipped.
- Serial: 62.8 s, load 6.94 / 5.09 / 4.15; 1183 tests, OK (skipped=2).
- `-j 1`: 68.5 s, load 4.47 / 4.71 / 4.08; 1183 tests, 2 skipped: the same counts as the serial run.
- No `tests/__pycache__` left; `git merge-tree --write-tree origin/main HEAD` clean.

### Checked and found right
Green requires unittest's own success: a non-zero exit (other than 5), a missing `Ran` line, `Ran 0`,
exit 5, or a `FAILED (...)` line each fail the module, and a timeout kills the process group (POSIX) or
the tree (`taskkill /T`, Windows) and fails the module. `os.cpu_count()` None gives 1. `sys.executable`
is used. `tests/e2e` has no `__init__.py`, so neither the serial run nor the runner discovers it, and
`-p <name>` cannot pick up a second file. The CI step runs the runner on every OS, and Windows stays
`continue-on-error`. `tests/run-py39` forwards to the runner. Failure output prints first and the
`FAILED MODULE` lines close the log, which reads well. The docs lines name the runner and the serial
command, and both still work.

### Verdict: fix round

1. **A module that is found but never reported can still give a green exit.** If `run_module` raises
   in a worker thread (for example `OSError` from `Popen`: too many open files, out of memory), the
   thread dies. Its module, and with `-j 1` every module still queued, is silently dropped. The summary
   counts only `results`, and the exit is 0. Reproduced with a scratch probe that patched `run_module`
   to raise for one of two fixture modules at `-j 1`: the probe printed "1 modules ... 0 failed modules"
   and the runner returned 0, with only a thread traceback on stderr. *Fix wanted:* catch every
   exception per module in the worker and record it as a failed result with the traceback. Also fail the
   run, naming the missing modules, whenever the number of modules reported differs from the number
   found. Add a test that fails when either guard is removed, and watch it fail.
2. **No test holds the "exit 0 with no summary" rule (line 86).** The reviewer's mutation survived (see
   above). A module that calls `os._exit(0)` or `sys.exit(0)` at import is caught today only by that one
   line. *Fix wanted:* add a fixture `import os\nos._exit(0)\n` to `Failing`, expecting a non-zero exit
   and `FAILED MODULE`, and confirm it goes red with line 86 neutered.
3. **Windows: printing a child's output can crash the report.** The child's bytes are decoded as UTF-8
   with `replace`. On a Windows runner the child writes in cp1252, so any non-ASCII byte becomes U+FFFD,
   and `print` to a cp1252 stdout then raises `UnicodeEncodeError`. That loses the summary. It is not a
   false green, because the exit is non-zero. *Fix wanted:* call
   `sys.stdout.reconfigure(errors="replace")` (3.7+) at the start of `main`, or write the bytes through
   `sys.stdout.buffer`.
4. **The docs' "about 13 s" holds only on this machine.** The 13 s is the time on a 14-core machine. The
   CI runners have 3 or 4 cores, and there it will be about 20 to 30 s. *Fix wanted:* say "about 13 s on
   a 14-core machine" in `docs/design.md` and `docs/verified.md`.

Not confirmed here: the runner on real macOS and Windows CI (taskkill, CREATE_NEW_PROCESS_GROUP, the
cp1252 path in finding 3). CI will show it.

## Fix round

Changes: (1) each worker catches every `Exception` per module and records a failed result with the
traceback; after the join, any found module without a result is added as a failed result "found but never
reported", so the run exits 1 and names it. (2) New fixture `os._exit(0)` in `Failing`. (3) `main` calls
`reconfigure(errors="replace")` on stdout and stderr. (4) Docs say "about 13 s on a 14-core machine".
New tests: 3 (15 in the file; real suite 1186 tests).

Mutations (predictions written before each run, line restored from a saved copy after each):
- Line 86 neutered: predicted only the new exit-0 test fails. Result: only that one failed. Matched.
- `except Exception` neutered: predicted the per-module exception test fails and the count test stays
  green. Result: only the exception test failed. Matched.
- Count guard (`if name not in reported`) neutered: predicted only the never-reported test fails.
  Result: only that one failed. Matched.
- Reverted: `git diff --stat tests/run_parallel.py` shows only the intended fix.
Not tested: the `reconfigure` call (needs a cp1252 stdout, a Windows case); CI will show it.

Gates: runner 3 runs, exit 0 each, 52 modules, 1186 tests, 2 skipped, 12.9 / 12.8 / 13.7 s; serial
`unittest discover -s tests` OK (skipped=2); no `tests/__pycache__` left.

## Re-review

Reviewer: Opus 5.5 (claude-opus-5-5), a fresh context that wrote neither the runner, the fix nor the
landing review. Read `git diff ebf3a66..HEAD` (commit ed3b544).

### The four findings
1. Fixed. The worker wraps `run_module` in `except Exception` and records a failed result with the
   traceback ("runner error while running the module"), so the remaining modules still run. After the
   join, every found module without a result becomes a failed result "found but never reported", so a
   `BaseException` that kills a worker thread (the test uses `SystemExit`) still gives exit 1 and names
   the module. Two in-process tests hold the two guards; the executor's mutations of each were matched.
2. Fixed. The `os._exit(0)` fixture is in `Failing` and asserts a non-zero exit, `FAILED MODULE` and "no
   unittest summary"; the executor saw it go red with line 86 (now 87 after the import) neutered.
3. Fixed as worded: `reconfigure(errors="replace")` on stdout and stderr at the start of the run, guarded
   for streams without it (the in-process tests' `StringIO`). Not exercised on a cp1252 stdout here; CI on
   Windows will show it.
4. Fixed: both docs say "about 13 s on a 14-core machine".

Still no path to a green exit with a module unrun, failed, crashed, timed out or at zero tests: each sets a
reason in `run_module`, a worker death is caught by the count guard, and the exit is 1 whenever any result
carries a reason. Nothing outside the findings changed: the diff touches only the runner, its tests, the
two docs lines and this audit. No secret in the diff.

### Mutation (prediction written before the run)
Line mutated: `tests/run_parallel.py:176`, `return 1 if failed else 0` replaced by `return 0` (the final
exit decision; not line 86, the `except` or the count guard). Prediction: 9 of 15 fail, every test that
asserts a non-zero exit (the 7 in `Failing` other than the print-order test, and both `Dropped` tests);
`Passing` (3), the print-order test and `Usage` (2, which return before that line) stay green.
Result: exactly those 9 failed, the other 6 passed. Matched. Restored from a saved copy; `cmp` with the
copy is identical and `git diff --quiet` was clean.

### Gates (this machine, 14 cores, load 2.63 / 4.27 / 4.12 at the start)
- Runner tests: 15 tests, OK.
- Runner on the real suite: exit 0, 52 modules of 52 `tests/test*.py`, 1186 tests, 2 skipped, 13.8 s.
- `tests/run-py39` (docker, Python 3.9): exit 0, 52 modules, 1186 tests, 99 skipped, 0 failed modules,
  24.4 s; no container left running.
- No `tests/__pycache__` left.

Minor, not blocking: the edited line in `docs/design.md` now runs past the file's wrap width.

### Verdict: land

## Revision 3

Cause: on PR #90's CI the wall-clock test `test_hardening_3` failed on 3-4 core runners loaded by the other
modules. Thresholds untouched.

Change: `tests/run_parallel.py` has one named constant `TIMED_MODULES` (`test_s8_fix_secret_nested`,
`test_hardening_3`, `test_s8_redteam`) with a comment saying why and that a module there must hold a
wall-clock assertion. With `-j` above 1 the other modules run in parallel first, then the timed ones one at a
time with nothing else running; `-j 1` keeps today's order. `--timed` overrides the list (used by the tests).
Two tests (`Timed`) on fixtures that write start and end times to a file: a timed module starts only after all
others ended, and timed modules do not overlap each other.

Mutation (prediction first): run the timed modules in the parallel phase (`run_phase(modules, args.j)`).
Predicted: the two `Timed` tests fail, the other 15 stay green. Result: exactly those two failed. Reverted;
the diff holds only the intended change.

Times (14 cores, load 1.2 to 2.9): runner on the real suite 23.0, 22.5, 22.3 s (52 modules, 1188 tests, 2
skipped); with SAY_ONCE_TEST_NO_GIT=1 21.6 s; serial 58.7 s. Docs now say about 22 s. `tests/run-py39`: exit 0,
44.3 s, 1188 tests, 99 skipped. `./check` all good; merge-tree against origin/main clean.
