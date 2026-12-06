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

## Landing review

Reviewer model: Opus 5.5 (claude-opus-5-5), a fresh context that did not write the lane. Read the
diff (64e011b on main 1127aac) against TASK.md with Revision 1, the critique and the triage.

### What I ran

- Diff read: the early return covers exactly `expired`, `retired` and `superseded`; `active` and
  `stale` still reach `store.update`. No path writes an ended rule (the branch returns before the
  write). Ended rules can never be in `block_rules` (active only), so `in_block_on_disk` is the only
  case for the block report, and it is kept. The reason is scrubbed with `_scrub` and again by `say`.
  Exit 0 on every ended path.
- Mutation (a different line from the executor's): removed the two lines that print `_block_report`
  in the ended branch. Prediction, written first: exactly one failure in the full suite,
  `test_ended_rule_still_in_the_block_prints_the_report`; the other 907 green. Result: exactly that
  one failed (908 run). Reverted with `git checkout`; `git status --short` and `git diff HEAD` empty.
- Gates: unit suite 908 OK in 43.6 s; `SAY_ONCE_TEST_NO_GIT=1` 908 OK; `tests/run-py39` 908 OK;
  `claude plugin validate solution` passed with warnings; `./check` all PASS;
  `git merge-tree --write-tree origin/main HEAD` clean after `git fetch` (origin/main still 1127aac);
  merge-tree against `fix/s8-readonly-list` also clean (file-disjoint: backstop.py, test_s8_perf.py).
- Live, foreground, normal config (CLAUDE_CONFIG_DIR unset, no credentials read):
  `tests.e2e.test_s8_jobs23`, 5 tests each run: Sonnet run 1 OK (50.1 s), Sonnet run 2 OK (50.8 s),
  Opus run 1 OK (69.6 s). No process left afterwards.
- Secrets: the diff searched for key, token, password and private-key patterns; none.

### Findings

1. Info. `/say-once:forget` (commands/forget.md) and SKILL.md:68 still read true: "retire a rule;
   apply any block it prints". An ended rule is already out of force, and the block is still printed
   when its line is on disk. No wording change needed.
2. Nit. The `ended` tuple is filtered through `store_mod.STATUSES`; if a status were renamed there,
   the name would drop silently. The expired, retired and superseded tests would then fail, so it
   is caught; no change needed.
3. Nit. The "already ended" line goes through `say` with prose scrubbing on (not
   `fields_scrubbed=True`), although the reason was already scrubbed field by field. No harm seen;
   the printed line matched in tests and live.
4. Info, follow-up outside this lane. The SessionStart hint at expire.py:597 still suggests
   `forget` for a rule that may end later in the session; it now costs one Bash call that changes
   nothing. Left out of scope as Revision 1 says.

### Verdict

Land.
