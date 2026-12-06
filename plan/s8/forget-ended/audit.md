# Audit: forget-ended

Executor model: Sonnet 5.5 (claude-sonnet-5-5). Branch fix/s8-forget-ended, from main at 1127aac.

## Findings

- `cmd_forget` (solution/lib/say_once/remember.py) now returns early for a rule whose status is
  `expired`, `retired` or `superseded`: prints one line, exits 0, writes nothing. The ended statuses
  are a local tuple checked against `store_mod.STATUSES`; store.py is untouched. `active` and `stale`
  rules are still retired.
- Line printed (reason is scrubbed like other stored text):
  `rule r20261206-abc123 already ended (expired: the person said PR #42 was merged); nothing changed`
- If the ended rule is in the CLAUDE.md block on disk, the block report follows the line (finding 2).
- No conflict between the task file and CLAUDE.md. The SessionStart hint at expire.py:597 is left as
  is (finding 7).

## Tests (tests/test_s8_forget_ended.py, 6 tests)

Expired, superseded, retired (reason unchanged after `--why` with a different text), ended rule in the
block, active still retired, stale still retired (passes on main by design).

Mutation 1, removing the status check. Prediction: expired, superseded, retired and block tests fail;
active and stale stay green. Result: exactly those four failed. Mutation 2, widening to "not active".
Prediction: only stale fails. Result: only stale failed. Both reverted; `git status` showed only the
intended change in remember.py and the new test file.

## Gates

Full suite 908 tests OK in about 40 s; no-git mode OK; tests/run-py39 OK; `claude plugin validate
solution` passed (warnings only); `./check` all PASS.

## Live (normal config)

test_s8_jobs23, whole module (5 tests): Sonnet run 1 OK, run 2 OK, run 3 OK (3 of 3). Opus run OK
(1 of 1). Before the fix: 0 of 3 on Sonnet.

## Not verified

Nothing blocked. Whether the person sees the new line in a real session is seen only through the e2e
test.
