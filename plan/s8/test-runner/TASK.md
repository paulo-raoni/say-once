# S8 lane "test-runner": the fast suite in parallel processes, one per core

Read this file first; it is the only source of truth. Planner: Opus 5.5, on main (read `git log -1`).

Source: the owner's answer of 2026-12-07: "a parallel test runner that runs test modules in separate
processes, one per core (test infra, every test and assertion unchanged), as the way ./check and CI
run the suite. Confirm first that tests don't share temp folders, data folders or fixed ports. Keep
the 60 s budget." Author's decision (recorded in `plan/status.md`): `./check` is the challenge's own
hand-in checker and has never run the suite, so it is not changed; the runner is how CI and
`tests/run-py39` run the suite.

Why: the serial suite (`python3 -B -m unittest discover -s tests`) takes about 60 s, its budget.

## Setup
Branch `test/s8-test-runner`, worktree `.worktrees/test-runner`, from main. Audit
`plan/s8/test-runner/audit.md`, committed, model recorded. Owns a new runner file under `tests/`
(not named `test*.py`, so discovery never imports it), `tests/run-py39`, `.github/workflows/tests.yml`,
a new test file for the runner, and the lines in `docs/design.md` and `docs/verified.md` that name
how the suite runs. Not product code, not other test files except to fix a proven isolation bug (see
step 1), not README.md. Never `git stash`. Do not push.

## Change
1. **Isolation first, written in the audit before any runner code.** Search every test module and
   `tests/support.py` for: fixed paths under the temp folder or the home folder (any path not made by
   `tempfile`), shared data folders (`SAY_ONCE_DATA`, `XDG_*`, `HOME` overrides: is each per test?),
   fixed TCP or UDP ports, files written inside the checkout, global locks, and environment state
   one module expects another to set. List each hit and whether two modules running at once can
   collide. A real collision is fixed in the test's setup only (a unique folder instead of a fixed
   one), never by loosening an assertion, and listed in the audit. If a fix would change what a test
   asserts, stop and write it in the audit instead.
2. **The runner**, Python 3.9 stdlib only, runnable as `python3 -B tests/<name>.py` from the repo
   root, on Linux, macOS and Windows: discover the `tests/test*.py` modules, run each in its own
   `python -B -m unittest discover -s tests -p <module file>` subprocess (so imports behave exactly
   as in the serial run), with as many at once as `os.cpu_count()` (an option to set the number; 1
   reproduces the serial run). Pass extra arguments such as `-v` through. Start the slowest modules
   first (a fixed list or a timing file is not needed; longest-first by a simple order you justify
   is enough). Buffer each module's output and print it whole, failures first; end with one summary
   line: modules, tests run, failures, errors, skips, wall time. Exit non-zero if any module fails,
   errors, crashes, times out, or runs zero tests, or if no module is found. The environment is
   passed through unchanged (`SAY_ONCE_TEST_NO_GIT`, `SAY_ONCE_E2E` never set by the runner).
3. **Use it:** CI runs the runner instead of `python -B -m unittest discover -s tests` on every OS
   (Windows stays continue-on-error); `tests/run-py39` runs it inside the container; the docs lines
   that name the suite command name the runner, and say the serial command still works.
4. **Tests for the runner**, on small fixture modules in a temp folder (not the real suite): a
   passing set exits 0 with the right counts; one failing test, one import error, one module with
   zero tests, and a module that kills its own process each exit non-zero and name the module.

Measure, three runs each, idle, with load average: the serial suite and the runner, on this machine.
The runner must be under 60 s with a wide margin; record the numbers. Also run it with `-j 1` once and
compare the test count with the serial run: the same number of tests and skips.

Mutations, prediction first: make the runner ignore a module's non-zero exit; make it count a
zero-test module as fine.

## Gates
The serial suite and the runner (timed), both with `SAY_ONCE_TEST_NO_GIT=1` too, `tests/run-py39`,
`./check`, `git merge-tree` against origin/main. Conventional Commits (`test:`, `ci:`, `docs:`), no
attribution, clean tree. Aim for 3 hours.

---

## Revision 1 (author, after `plan/s8/test-runner/critique.md`, verdict accept with changes; this section wins)

Read the critique in full at `/home/raoni/projects/say-once/plan/s8/test-runner/critique.md` (main
checkout, read-only) and apply every finding as written there: the isolation list it already made
(verify it, do not redo it from nothing), the four timing tests and ten clean runs at the default
(a flake in a timing test is reported in the audit, never fixed by touching the test), the folder
option for the fixture tests, `sys.executable`, a stated timeout that kills the whole process tree,
counting zero tests from unittest's output (3.12+ exits 5), a Windows-safe self-kill fixture, only
the verbosity flags passed through, the fixture that prints OK and exits non-zero for mutation 1, and
`docs/verified.md:25`'s "about 50 s". `plan/testing.md` is the author's; do not touch it.
`./check` stays unchanged (author's decision, recorded in `plan/status.md`).

Two other lanes (`wrapper-speed`, `redact-b`) run their gates on this machine at the same time:
record the load average with every timing, and take the ten clean runs when `uptime` shows a load
under 4, waiting if needed.

---

## Revision 2: the fix round (author, after the landing review in the audit; this section wins)

Read `plan/s8/test-runner/audit.md`, "## Landing review", and fix findings 1 to 4 as the review
words them: (1) every exception per module becomes a failed result, and the run fails when modules
reported differ from modules found, each guard with a test seen failing when the guard is removed;
(2) a fixture module that exits 0 with no unittest summary, in `Failing`, seen failing under the
reviewer's mutation of line 86; (3) `sys.stdout.reconfigure(errors="replace")` (and stderr) at the
start of `main`; (4) the docs say "about 13 s on a 14-core machine". Add "## Fix round" to the
audit. One fix round: commit, clean tree, gates as before (the ten-run repeat is not needed again;
three runs are).

---

## Revision 3: a red CI check (author, after PR #90's CI; this section wins)

On PR #90, `test_hardening_3.Revision3.test_the_scan_costs_nothing_on_other_commands` failed on
macos-latest py3.9 (1.45 s, limit 1.0) and ubuntu-latest py3.10 (0.59 s, limit 0.5): 3-4 core
runners loaded by the other modules. Thresholds are never changed (C-67). Author's decision
(recorded in `plan/status.md`): the runner runs the modules that hold wall-clock assertions
(`test_s8_fix_secret_nested`, `test_hardening_3`, `test_s8_redteam`) one at a time, after every
other module has finished, with nothing else running. Keep that list in one named constant with a
comment saying why (wall-clock assertions; a module added there must also hold one). `-j 1` keeps
today's order. Test: with a fixture "timed" list, the runner starts a timed module only after all
others have ended (for example, each fixture records start and end times in a file in the temp
folder). Mutation, prediction first: run the timed modules in the parallel phase. Update the docs
line about the timing if it changes, and record the new local times (three runs). Add
"## Revision 3" to the audit. Commit, clean tree, the same gates.
