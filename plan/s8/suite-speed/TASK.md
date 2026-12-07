# S8 lane "suite-speed": bring the suite back under its 60 s budget with margin

Read this file first; it is the only source of truth. Planner: Opus 5.5, on main (read `git log -1`).

Why: the suite's budget is 60 s (`python3 -B -m unittest discover -s tests`). Main measured 58.1 s
after #87 (with another lane running), and PR #88 adds about 3 s. The owner's rule (C-67): no test is
weakened to pass: no removed or loosened assertion, no new skip, no lowered threshold, and the
budget is not raised.

## Setup
Branch `test/s8-suite-speed`, worktree `.worktrees/suite-speed`, from main. Audit
`plan/s8/suite-speed/audit.md`, committed, model recorded. Owns test files only, except
`tests/test_s8_redact_paths.py` and `tests/test_s8_win_lock.py` (other lanes). No product code. Never
`git stash`. Do not push.

## Change
1. Measure: the 25 slowest test classes or methods (for example run each test module alone and time
   it, or a small timing runner in your scratchpad; do not add a timing tool to the repo). Record the
   table in the audit.
2. Speed up the slowest without weakening any: shared fixtures (`setUpClass` for an expensive
   read-only setup, built once), fewer subprocess launches where a test runs the same wrapper call
   many times in a loop that proves nothing more after the first few (only if the repeated calls
   prove no more; say why for each), smaller sleeps where a sleep is not what is tested, cached git
   repos copied with `shutil.copytree` instead of re-created. Every assertion stays; every case that
   was checked is still checked.
3. Target: the suite at most 45 s on this machine when idle, measured three times; record the numbers
   before and after, and the load average at each run.
For each changed test, show in the audit that it still fails when the code it guards is broken: one
mutation per changed module (prediction first), reverted.

## Gates
The suite (timed, three runs), `SAY_ONCE_TEST_NO_GIT=1`, `tests/run-py39`, `./check`, `git merge-tree`
against origin/main. Conventional Commits (`test:`), no attribution, clean tree. Aim for 2 hours.

---

## Revision 1 (author, after `plan/s8/suite-speed/critique.md`, verdict rework): on hold

The critique measured the suite at 59.6 s idle, about 62 s once #88 and win-native land, with two
thirds of it in 409 wrapper launches that are each a checked case; test-only, non-weakening levers
save about 1 to 5 s. The lane is held for the owner's answer on whether the wrapper's launch path
(product code, `bin/say-once`, which the Windows branch also owns) may be made faster.
