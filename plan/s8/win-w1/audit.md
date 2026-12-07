# Audit: S8 W1, session-state lock on native Windows

Executor model: Sonnet 5.5. Branch `feat/win-native`. Commit: `fix: lock session state with msvcrt on native Windows` (plus this audit).

## Change
`solution/lib/say_once/state.py`: `fcntl` is imported in a try/except (None on Windows). `locked()` calls
`fcntl.flock` as before on POSIX (same two calls). On `os.name == "nt"` it uses module helpers
`_lock_nt(fd, msvcrt, sleep)` and `_unlock_nt(fd, msvcrt)`: `os.lseek(fd, 0, SEEK_SET)`, then `msvcrt.locking`
on 1 byte (`_NT_LOCK_BYTES`), looping on `LK_NBLCK` with a 20 ms sleep, retrying only on errno 13 and 36,
re-raising anything else. Unlock only if the lock was taken (`held`), so a failed lock does not mask its error
with a failing unlock. No time limit, as `flock` has none. State.py was the only importer of `fcntl`.
Decision for the author: no time limit added (task said keep or propose); a limit would turn a stuck holder into a raise.

## Docs read
Python `msvcrt.locking`: the region starts at the current file position and may extend past the end of the file,
so a 1-byte lock on the empty lock file is valid; LK_LOCK retries 10 times at 1 s then raises. Critique probe also
showed it on 3.13. Errno 36 is EDEADLOCK only on Windows (35 on Linux), so the constant is a literal.

## Tests: `tests/test_s8_win_lock.py` (8 tests, 0.4 s)
Real: second process waits for a holder (ready line, 0.3 s hold); killed holder does not keep the lock; `state.set/add_item/reset`.
Fake msvcrt (no reload of `state`): retry on 13 and 36; other errno raised at once; same region from offset 0 for
lock and unlock; `locked()` on nt unlocks after the body, and not at all if the lock was never taken.
Fail-first against the old state.py: 5 of 8 fail (3 errors, 2 failures: the nt tests); the 3 real tests pass on old POSIX code, as they guard unchanged behaviour.
Note: nesting `locked()` in one process deadlocks on both systems (second fd refused); unchanged.

## Windows run (visible result, C-76)
Throwaway clone under the Windows %TEMP%, deleted afterwards (shown gone). Python 3.13 (`C:\Program Files\Python313\python.exe -B`).
- `import say_once.state` -> `import ok None` (fcntl is None).
- `unittest discover -s tests -p test_s8_win_lock.py -v`: `Ran 8 tests in 0.535s  OK` (all 8, including the real contention and kill tests).
- Whole suite, USERPROFILE and HOME set to a folder inside the clone, under `timeout 600`:
  before (main): Ran 230, 37 import errors (`_FailedTest`), FAILED (errors=142, skipped=4), 14.7 s.
  after: Ran 1158, 0 import errors, FAILED (failures=63, errors=205, skipped=8), 137 s. Those failures are W2-W5 ground, not triaged.
No Windows Claude config touched, Claude Code not run on Windows.

## Mutation (prediction in writing first)
Mutation: unlock right after acquiring, before the yield, on nt. Predicted on Linux: only
`test_locked_on_nt_unlocks_after_the_body_not_before` fails, the rest green. Result: exactly that one failed, 7 passed. Reverted by
`git checkout` of the file; tree status empty afterwards. The Windows-side prediction (the contention test also fails) was NOT run.

## Gates
- Suite: Ran 1158, OK (skipped=2), 53 s. With `SAY_ONCE_TEST_NO_GIT=1`: OK (skipped=94), 50 s. The suite time before was not re-measured here; status.md gives about 49 to 55 s on main, and the new file adds 0.4 s.
- `tests/run-py39`: OK, Ran 1158, skipped=99. `./check`: All good.
- `git merge-tree --write-tree`: clean against main and fix/s8-redact-middle. `feat/s8-8b` does not exist as a local or remote ref here, so it was not checked.

## Not verified
Windows-side mutation; macOS; behaviour under real lock contention across more than two processes; the suite time before.
