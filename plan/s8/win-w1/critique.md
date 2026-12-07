# Critique of plan/s8/win-w1/TASK.md (W1, msvcrt locking)

Critic: a fresh context that did not write the task, Opus 5.5, 2026-12-06. Read: the task,
`plan/s8/windows/PLAN.md` (rules and row W1), `solution/lib/say_once/state.py`, its callers, the
branch diffs of the two lanes in flight, `tests/support.py`, `check`, `tests/run-py39`. One probe on
this machine's Windows Python 3.13 in a throwaway folder under the Windows %TEMP% (deleted, shown gone).

## Verdict: accept with changes

The claims about the code and about `msvcrt.locking` are true, the tests can be written on both
systems, the scope is W1 and no more, and the lane is file-disjoint from the two in flight. The
changes below close gaps an executor would otherwise fill by guessing.

## Findings

1. **The claims about the code are true.** `import fcntl` is line 11 of `state.py`; the lock is
   `fcntl.flock(fd, fcntl.LOCK_EX)` (line 38) and `LOCK_UN` (line 42) in `locked()`, unlocked in a
   `finally` before `os.close`. Callers of `state.locked`: `usage.py:88`, `written.py:518, 587, 632`,
   and inside `state.py` itself `set`, `add_item`, `reset`. `state.py` is the only module of
   `solution/` or `tests/` that imports `fcntl` (no `pwd`, `grp`, `termios`, `resource` either), so
   fixing it is what lets the modules import on Windows. No test mocks `fcntl`/`flock`.
   Change wanted: none; add `state.set/add_item/reset` to the named users so the executor tests the
   unchanged POSIX path through them too.

2. **The claims about msvcrt are true, measured.** Python docs for `msvcrt.locking`: the region
   "extends from the current file position for nbytes bytes, and may continue beyond the end of the
   file"; `LK_LOCK` "tries again after 1 second ... after 10 attempts ... OSError is raised". Probe on
   Python 3.13: a 1-byte lock on a 0-byte file succeeds; `LK_LOCK` against a holder in another process
   gave up after 9.1 s with errno 36 (EDEADLOCK); `LK_NBLCK` under contention raises errno 13 (EACCES);
   after `Popen.kill()` of the holder the lock was taken at once (0.000 s). Windows' LockFileEx docs say
   the OS releases locks of a terminated process but "the time ... depends upon available system
   resources". Change wanted: none to the claims; see 5 for the test.

3. **The lock region is relative to the file position, and the task does not say so.** Probe: unlock
   with the position moved to 5 fails (errno 13); unlock at 0 works. The lock file is never written,
   so the position stays 0 today, but nothing guarantees it. Change wanted: require
   `os.lseek(fd, 0, os.SEEK_SET)` before the lock and before the unlock, `nbytes` a named constant (1),
   and the fake-msvcrt test asserting the unlock uses the same offset/length as the lock.

4. **The retry loop must retry only on contention.** A loop on `LK_NBLCK` that catches every
   `OSError` spins forever on a real error (bad fd, EBADF, a file system that refuses locks), where
   `flock` today raises. Change wanted: retry on errno EACCES (13) and EDEADLOCK (36) only, re-raise
   anything else; a fake-msvcrt test for each. Note for the audit: like `flock` on a second open file,
   a second fd in the same process is refused (probe: errno 13), so nesting `locked()` deadlocks on
   both systems; behaviour unchanged, say so.

5. **The Windows path needs a seam to be unit-tested on Linux.** If `state.py` chooses the branch at
   import by `os.name`, a Linux test can reach the msvcrt code only by patching `os.name`, injecting
   `sys.modules["msvcrt"]` and `importlib.reload(state)`, which leaks into the rest of the suite
   (`usage`, `written` and other tests hold the same module object). Change wanted: name the seam:
   module-level helpers that take the msvcrt module (for example `_lock_nt(fd, msvcrt)`,
   `_unlock_nt(fd, msvcrt)`) called by `locked()` on `nt`, tested directly with a fake that records
   calls and fails with errno 13 for the first N tries; no reload of `state` in the shared test run.

6. **The crash test must wait with a bound, and avoid a start race.** Per finding 2 the OS release is
   not promised to be instant. Change wanted: the holder prints a line after it holds the lock, the
   test reads that line before the kill, then retries `LK_NBLCK`/`LOCK_NB` up to a bound (for example
   5 s) and asserts it got the lock within it.

7. **The 60 s suite budget is tight.** Recent measurements on main: about 49 s (status.md) and 55 s
   (the 8b critique). Two-process contention and crash tests cost Python start-up plus hold time.
   Change wanted: cap the new file's wall time (for example under 1.5 s, holds of about 0.3 s, polls of
   10-50 ms) and record the suite time before and after in the audit.

8. **The mutation names no prediction target and "before writing" is loose.** `locked()` on Windows
   writes nothing; the meaning is "unlock right after acquiring, before the `yield`". On Linux the
   two-process test exercises `flock`, so a Windows-branch mutation is caught on Linux only by the
   fake-msvcrt test, and on Windows by the contention test too. Change wanted: word it as "unlock
   before the yield, or replace the loop by one `LK_NBLCK` try"; the prediction names which tests fail
   on Linux (the fake-msvcrt ones) and which on Windows (also the contention test), and that the POSIX
   tests stay green.

9. **The Windows full-suite count needs a definition, a time limit and a home.** "How many tests
   import and run there" is not defined, and the Windows suite is unknown ground (W2-W5). After W1 the
   modules import, and `backstop._config_dir()` falls back to `~/.claude` because `clean_env()`
   strips every `CLAUDE*` variable; on Windows `expanduser` uses `USERPROFILE`, so in-process tests
   would stat the real Windows Claude config folder (stat only, per backstop.py:172, but the task says
   never touch it). Change wanted: define the numbers as "Ran N" and the count of
   `unittest.loader._FailedTest` import errors, run under `timeout` (for example 600 s), and set
   `USERPROFILE` and `HOME` to a folder inside the throwaway clone for that run.

10. **The gates are runnable; two are loose.** `./check`, `tests/run-py39` (docker is up on this
    machine), and `SAY_ONCE_TEST_NO_GIT` exist. "The suite" names no command and `git merge-tree`
    names no refs. Change wanted: `time python3 -B -m unittest discover -s tests`, and
    `git merge-tree --write-tree main HEAD` plus the same against `feat/s8-8b` and
    `fix/s8-redact-middle`, with no conflict.

11. **File-disjoint, verified.** `main...feat/s8-8b`: `scope.py`, `tests/test_s8_8b.py`,
    `tests/test_s8_decisions.py`, `tests/test_s8_learn_import.py`, `plan/s8/8b-round2/audit.md`.
    `main...fix/s8-redact-middle`: `secrets.py`, `tests/test_s8_redact_paths.py`,
    `plan/s8/redact-middle/audit.md`. This lane: `state.py`, `tests/test_s8_win_lock.py`,
    `plan/s8/win-w1/audit.md`. No overlap, no shared registry file, and neither lane touches
    `hooks.json`, `bin/say-once` or `state.py` (PLAN.md's rule). Both worktrees are clean. The macOS fix
    PLAN.md waits for has landed (#66). Change wanted: none.

12. **Nothing beyond W1, but the visible result and the task's copy are not named.** The crash and
    fake-msvcrt tests serve W1's "a concurrency test that runs on both"; the time limit is only
    proposed in the audit. Not named: the visible result (C-76) and where the executor reads the task
    (`plan/s8/win-w1/TASK.md` is untracked on main, so the worktree will not have it). Change wanted:
    name the visible result as the Windows Python run of `tests/test_s8_win_lock.py` and
    `import say_once.state` passing natively, its output recorded in the audit; copy the task to
    the worktree root as `TASK.md` (gitignored), leaving the original in place.
