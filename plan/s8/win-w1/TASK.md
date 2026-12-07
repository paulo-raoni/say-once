# S8 lane "win-w1": file locking that works on native Windows (step W1)

Read this file first; it is the only source of truth. Planner: Opus 5.5, on main (read `git log -1`).

Source: the owner's answers of 2026-12-06: native Windows "on its own branch ... Order: msvcrt,
hook launching ..., entry point, Python lookup and paths, then the rest." and "Windows plan yes, Git
for Windows required". Order item 5 of about 21:00 UTC. The plan is `plan/s8/windows/PLAN.md` on
main (read "Rules of the attempt" and row W1). Decision point Tuesday 12:00 CET; nothing of this
branch is merged to main before the Windows CI column is green and the owner's live check passes.

## Setup
Branch `feat/win-native` (long-lived for W1-W6), worktree `.worktrees/win-native`, from main. This
lane is W1 only. Audit `plan/s8/win-w1/audit.md`, committed, model recorded. Owns
`solution/lib/say_once/state.py` and one new test file `tests/test_s8_win_lock.py`. Never `git
stash`. Do not push (the author pushes the branch for the CI's Windows column).

## Change
`state.py` imports `fcntl` at module level (line 11) and locks with `fcntl.flock(fd, LOCK_EX)` /
`LOCK_UN`. Make the lock work on both:
- POSIX: unchanged behaviour (flock), byte for byte the same calls.
- Windows (`os.name == "nt"`): `msvcrt.locking` on a byte range of the same lock file, blocking until
  acquired (LK_LOCK retries only about 10 times one second apart and then raises: loop on
  `LK_NBLCK` with a short sleep; today's `flock` blocks with no time limit, used by `written.py`
  and `usage.py` through `state.locked`: keep that, or propose a limit in the audit), and
  unlock in the same `finally`. Make sure the byte range exists or is lockable on an empty file
  (verify from the Python docs; say what you read).
- The import of `fcntl` must not fail on Windows: no module of say-once may fail to import because of
  `state.py`.
Tests (`tests/test_s8_win_lock.py`), runnable on both:
- two processes contend for the lock; the second waits until the first releases (timestamps), on
  whatever OS runs the test;
- a crash holding the lock (process killed) does not leave it locked forever (OS releases it);
- the Windows code path is exercised on Linux by a fake `msvcrt` module (unit test of the loop and the
  unlock), and on Windows for real.
Run the new test file and `python -c "import say_once.state"` on this machine's Windows Python
(`"/mnt/c/Program Files/Python313/python.exe" -B`, from a throwaway `git clone` of the branch under
the Windows %TEMP%, deleted at the end); record the results. Do not expect the whole suite to pass on
Windows (W2-W5); record how many tests import and run there before and after, as a number.
Mutation, prediction first: make the Windows branch unlock before writing (or drop the retry loop).

## Gates
The suite (timed, 60 s), `SAY_ONCE_TEST_NO_GIT=1`, `tests/run-py39`, `./check`, `git merge-tree`.
Never touch any Windows Claude config, never run Claude Code on Windows. Conventional Commits, no
attribution, clean tree. Aim for 4 hours.

---

## Revision 1 (author, after `plan/s8/win-w1/critique.md`; this section wins)

Read the critique at `/home/raoni/projects/say-once/plan/s8/win-w1/critique.md` (main checkout, read-only) in
full; every finding's "Change wanted" applies, in particular: the lock region from an explicit
`os.lseek(fd, 0, 0)` (3); retry only on contention errnos, re-raise others (4); the seam as named in
5; the crash test with a ready line and a bounded wait (6); the new file's wall time capped as in 7;
the mutation worded as in 8, prediction first; the Windows counts defined as in 9 and recorded in the
audit; the gates as in 10. Visible result (12): the audit records the Windows-Python run of the new
test file and the import check, with their output lines.
