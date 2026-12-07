# Critique: S8 lane "test-runner"

Critic: Opus 5.5 (claude-opus-5-5), a fresh context that did not write the task. Read against main at
eb8e8b4. Measurements were made on a `git archive main` copy in a scratchpad folder, with a throwaway
parallel script. Both have since been removed.

## Verdict: accept with changes

The design is sound and meets the budget with a wide margin. One process per module, running
`python -B -m unittest discover -s tests -p <file>`, finds exactly the tests the serial run finds:
1171 tests and 2 skips, the same as the serial run. The isolation search found no shared temp
folder, no fixed port and no write into the checkout. The changes below fill gaps that the executor
would otherwise fill by guessing (C-11). Two of them need a decision in the task: the timing tests
under load (finding 3) and mutation 1, which the count parsing can mask (finding 7).

## Timing (this machine, 14 cores, WSL2, Python 3.14)

| Run | Wall | Tests / skips | Load (1 min) after |
|---|---|---|---|
| parallel, 14 at once, 3 runs | 12.5 / 13.2 / 13.2 s | 1171 / 2 | 2.2 / 3.6 / 5.3 |
| parallel, 14 at once, 10 more back-to-back runs | 13.2 to 15.2 s, no failure | 1171 / 2 | rising to 10.4 |
| parallel, 14 at once, `SAY_ONCE_TEST_NO_GIT=1` | 12.0 s | 1171 / 94 | 7.0 |
| parallel, 4 at once | 17.8 s | 1171 / 2 | |
| parallel, 2 at once | 31.2 s | 1171 / 2 | |
| parallel, 1 at once (one process per module) | 58.8 s | 1171 / 2 | |
| **three 14-at-once runs started together** | about 31 s each | **1 failure in 3 runs**: `test_s8_fix_secret_nested.Linear.test_chains` | 15.9 |

The serial figure is from `plan/s8/suite-speed/critique.md`: 59.6 s, 1171 tests, 2 skipped. At 14
at once the CPU time was 89 s user and 13 s sys over 12.5 s of wall time, so only about 7 cores are busy. The floor is the
slowest module: `test_s8_fix_secret_nested` took 10.6 s, then `test_cli` 10.2 s, `test_cleanup`
8.0 s, `test_hardening_3` 6.8 s and `test_hooks` 6.6 s. In my script, ordering by file size, largest
first, was enough to start these early.

## Isolation search (step 1), what I found, so the task can name it

- **Temp folders:** every one is made by `tempfile.mkdtemp(prefix=...)`. That covers support.py:84
  and about 25 sites in test_guard, test_hardening_1/2/3, test_store_state, test_store_redteam,
  test_dispatcher, test_expire, test_packaging, test_s8_redteam, test_s8_job6, test_s8_perf,
  test_s8_status, test_secrets, test_secrets_falsepos, test_secrets_redteam and test_s8_failopen.
  None uses `gettempdir()` and none uses a fixed `/tmp/...` path. Every `/tmp`, `$TMPDIR` or `$HOME`
  in a test is a string in a command the guard classifies, never a path that is written.
- **Data folders:** `CLAUDE_PLUGIN_DATA` is always `self.data` under the test's own temp folder,
  or empty or removed on purpose (test_backstop:252, test_dispatcher:116 with `/x`, never written,
  test_scope:132, test_enforce:84). No test sets `SAY_ONCE_DATA` or `XDG_*`.
- **Home:** test_backstop, test_cleanup, test_s8_job6 and test_s8_perf set `HOME` and
  `CLAUDE_CONFIG_DIR` to a per-test folder, and test_s8_macos_links patches `HOME` in process.
  Other hook runs keep the real `HOME`. backstop `_config_dir` and `_above_project` then *stat* the
  real `~/.claude` names (backstop.py:168), but they write nothing, so there is no collision.
- **Ports or sockets:** none. `localhost` appears only in fake e-mail addresses and `.env` text.
- **Writes in the checkout:** none found. `REPO` is only read: CLAUDE.md in test_backstop:377,
  SKILL.md, manifests, and the `python_files()` walk in test_packaging. test_packaging:150 asks
  `scripts/make-sample` to target `REPO/sample` and asserts that it refuses and creates nothing.
  `tests/run-py39` mounts the repo read-only (`:ro`), so a write there would already fail. The
  `tests/__pycache__` in the main checkout (support, test_backstop and test_cleanup, Python 3.14,
  Dec 6 16:17) is gitignored and comes from an earlier run without `-B`. Nothing the suite does now
  wrote it.
- **Locks:** `state.locked` uses `fcntl.flock` on a file in the per-test data folder only.
- **Environment changed in process:** test_backstop:57-74, test_cleanup:404-413,
  test_s8_shared_helpers:111, test_scope:132, test_enforce:84 and test_s8_macos_links:72 (a
  `chdir`). Each restores what it changed. In the runner each module gets its own process, so this
  coupling shrinks rather than grows.
- **Modules that import other test modules:** test_s8_jobs23 (test_expire, test_blind_b,
  test_failures), test_s8_learn_import (test_failures) and others through `ExpireCase`. They
  import from the same folder, which `-s tests` puts on `sys.path`, so they import the same way as
  in the serial run. The count matched.
- **Load-sensitive wall-clock assertions (the real parallel risk):**
  `test_s8_fix_secret_nested.Linear.test_chains` (relative, 2.5x),
  `test_s8_fix_secret_nested.WorstShapeTiming` (< 2.0 s),
  `test_hardening_3...test_the_scan_costs_nothing_on_other_commands` (< 0.5 s and < 1.0 s, timing a
  wrapper launch), and `test_s8_redteam.Performance` (< 0.5 s per hook run). All passed in 14 runs
  at 14 at once. test_chains failed once when three runners shared the machine (see finding 3).

## Findings

1. **The claims in the task hold.** The serial suite is about 60 s (59.6 s measured earlier, 58.8 s
   one per module). `./check` never runs the suite: it has no `unittest` and no `tests/` reference.
   It came with the starter kit (2f0587b) and has been changed once since (8bff933). CI and
   `run-py39` run the exact serial command the task names. The design is sound on Python 3.9 to
   3.13 with the stdlib only (`subprocess`, `concurrent.futures` or a hand-run pool, `re`).
   *Change wanted:* none.

2. **Name the isolation result in the task, so step 1 is a check and not a hunt.** Put the list
   above into the task, or a short form of it: no collision found, timing assertions named. Step 1
   then becomes "confirm this list on the branch, and add anything new". *Change wanted:* add the
   list. Keep the rule that a real collision is fixed in setup only.

3. **The timing tests are the real parallel risk, and the task does not mention them.** They passed
   in 14 of 14 runs at the default of 14 at once. With three runners at once, which is three lanes
   each running its gate on this machine, test_chains failed once:
   `0.0319 not less than 0.0253` at 100 KB. `plan/status.md` already records one flake of the same
   test on a slow macOS runner. The owner asked for one process per core, so the default stays.
   *Change wanted:* (a) name the four timing tests in the task. (b) Add a gate: ten back-to-back
   runner runs at the default, idle, with zero failures, recorded in the audit. (c) Say what the
   executor does on a flake: it records it in the audit and stops. It never edits the test or its
   threshold (C-67) and never lowers `-j` silently. (d) Tell the planner that lanes running gates at
   the same time can flake test_chains, so gates in parallel lanes should not overlap.

4. **The runner needs a folder option, or step 4 cannot be built as written.** Step 4 tests the
   runner "on small fixture modules in a temp folder", but step 2 fixes discovery to `tests/`.
   *Change wanted:* give the runner one option for the start folder, defaulting to the runner's own
   folder (not the current folder). Say the fixture tests use it.

5. **Name the interpreter, the timeout and the process-tree kill.** (a) Use `sys.executable`, not
   `python`. On macOS runners `python` may not exist, and in CI it must be the matrix Python.
   (b) "Times out" has no number. Give one, for example 300 s per module: the slowest module is
   about 11 s, and each wrapper call in the tests already has `timeout=30`. (c) On timeout,
   `subprocess.run(..., timeout=)` kills only the direct child. The test modules launch the wrapper
   and git, and a grandchild that keeps the pipe open can hang the read after the kill. Ask for
   `start_new_session=True` and `os.killpg` on POSIX, and `CREATE_NEW_PROCESS_GROUP` plus `kill()`
   on Windows, or a documented equivalent. (d) Pass `stdin=subprocess.DEVNULL`, so 14 children
   never share the terminal's stdin. (e) Treat `os.cpu_count()` returning `None` as 1.

6. **Define "zero tests" and the counts by unittest's text, not by exit code.** Python 3.9 to 3.11
   exit 0 on `Ran 0 tests`. Python 3.12 and later exit 5. A module that crashes or is killed prints
   no summary line. *Change wanted:* the task should say what to read. Counts come from
   `^Ran (\d+) tests?` and from the `OK` or `FAILED (...)` line, which carries `failures=`,
   `errors=`, `skipped=`, `expected failures=` and `unexpected successes=`. A module fails if its
   exit is non-zero, there is no `Ran` line, or Ran is 0. Exit 5 counts as zero tests, not as a
   crash. Under `SAY_ONCE_TEST_NO_GIT=1` no module is all skipped (94 skips, every module ran
   tests), so the zero rule is safe there.

7. **Mutation 1 can be masked; the prediction must name the test that catches it.** If the runner
   also fails a module whose parsed `FAILED (failures=N)` line shows failures, then making it
   "ignore a module's non-zero exit" still fails the failing-test fixture. Only the killed-process
   fixture and the import-error fixture can then show the mutation. On 3.9 an import error prints
   `FAILED (errors=1)` and Ran 1, so the count catches it too. That leaves the killed process: no
   summary line. If the runner already fails on a missing summary, even that fixture stays red. So
   ignoring the exit code alone may change nothing, and the mutation "survives" for a good reason.
   *Change wanted:* pick a mutation that bites. Either neuter the whole failure decision for a
   module (exit code and parsed counts together), or add a fixture that exits non-zero after a
   clean `OK` summary (`unittest.main(exit=False)` then `sys.exit(3)` at module level, or
   `atexit`), which only the exit-code check catches. Write the prediction for that fixture.

8. **A killed-process fixture must work on Windows too, or say it is skipped there.** `os.kill(os.getpid(),
   signal.SIGKILL)` does not exist on Windows. `os.abort()` or `os._exit(9)` at module import works
   on all three OSes. Windows CI is continue-on-error, but the runner's own tests should not be the
   reason it is red. *Change wanted:* say so in step 4.

9. **Pass-through arguments: limit them.** "Pass extra arguments such as `-v` through" also lets
   through `-k`, which leaves most modules with zero tests (finding 6), so the runner fails. It also
   lets through `-p` and `-s`, which collide with the runner's own. `tests/run-py39 "$@"` forwards
   whatever it is given today. *Change wanted:* pass through only `-v`, `-q`, `-f`, `-b` and `-c`,
   reject anything else with a message, and say `run-py39` forwards to the runner with the same
   limit. This is less to build, not more.

10. **The longest-first order: file size is enough.** File size, largest first, put the five
    slowest modules among the first started in my run, and wall time came within about 2 s of the
    slowest module. *Change wanted:* name "file size, largest first" as acceptable, so no time goes
    into a timing file.

11. **"`-j 1` reproduces the serial run" is not exact.** It is one process per module, not one
    process for all of them. Counts match (1171 and 2), but environment coupling between modules is
    not reproduced. *Change wanted:* word it as "-j 1 runs the modules one at a time" and keep the
    count comparison gate.

12. **The docs: one more line, and one stale figure.** `docs/verified.md:25-26` says "1,171 fast
    tests run in about 50 seconds" with the serial command, and the measured time is now about
    60 s. `plan/testing.md:9` names the suite command too, but it is a planner file (C-05), so the
    executor must not edit it. *Change wanted:* list verified.md lines 12 and 25-26 and design.md
    line 23 as the executor's. The planner updates `plan/testing.md` itself at landing.

13. **The runner is covered by an existing check.** `test_packaging.test_python39_syntax` walks
    every `.py` under `tests/`, so the runner's file gets the 3.9-syntax check for free. The
    runner must also leave no `__pycache__`. *Change wanted:* say that the runner sets
    `sys.dont_write_bytecode = True`, or runs only with `-B`, as status #83 requires.

14. **Nothing is built beyond the exit, if findings 9 and 10 are taken.** Measuring three runs
    each, idle, is right. "Wide margin" should be a number. *Change wanted:* "under 30 s"; measured
    12 to 15 s.

15. **The author's decision on `./check`: acceptable, but say it plainly to the owner.** The owner's
    words as the task quotes them are "as the way ./check and CI run the suite". The task does not
    do the `./check` half. `plan/workflow.md` section 7 allows "deviations from the owner's exact
    wording that keep its intent", and the line in `plan/status.md` gives what, why and how to undo
    it. The reason is true: `./check` is the challenge's hand-in checker, it came with the kit, and
    it has never run the suite. A 13 s step there would also mean a grader's run depends on the
    test suite. So the decision stands, but it drops half of an explicit request, not just wording.
    I could not find the quoted words in `.worklog/` (they are from 2026-12-07; no entry for that
    date is there yet), so I could not check the quote itself. *Change wanted:* none to the lane.
    The owner's return summary should put this line first among the "decided while away" lines,
    as a one-line yes/no for the owner.
