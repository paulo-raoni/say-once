# S8 lane "forget-ended": `forget` leaves a rule that has already ended as it is

Read this file first; it is the only source of truth for this lane. If it disagrees with the repo's
CLAUDE.md, name the conflict in your audit, skip that part and report it as blocked.

Planner: Opus 5.5 (claude-opus-5-5), on main at 1127aac.

## Source

The owner, 2026-12-06, about 05:20 UTC: "triage the two live tests that fail on main ... fix it if
it's small". The triage is in `/home/raoni/projects/say-once/plan/s8/e2e-triage.md` (main checkout,
read-only), section 2. In short:

- `tests.e2e.test_s8_jobs23.MergedPrEndsTheRule` fails on Sonnet 3 times out of 3, at
  test_s8_jobs23.py:118: `'retired' != 'expired'`.
- The prompt hook ends the rule correctly (status `expired`).
- The SessionStart hint (expire.py:597, `_ask_text`) still tells Claude: "If the person says that
  has happened, retire it with `say-once forget <id> --why ...`". Sonnet obeys.
- `cmd_forget` (remember.py:388-405) then overwrites the ended rule with `retired`, without checking
  that it is still active. The recorded reason the rule ended is lost.

## Setup

- **Branch:** `fix/s8-forget-ended`, in worktree `.worktrees/forget-ended`, from main at 1127aac.
  This file is copied to the worktree root as `TASK.md` (gitignored).
- **Audit:** `plan/s8/forget-ended/audit.md`, committed on the branch. Record the model.
- **Scratch:** only `/tmp/claude-1000/s/210135349012/scratchpad/forget-exec/`. Never `git stash`.
- **Owns:** `solution/lib/say_once/remember.py` (`cmd_forget` only), and a new
  `tests/test_s8_forget_ended.py`. Another lane (readonly-list) owns `backstop.py` and
  `tests/test_s8_perf.py`; do not touch them. Do not edit the e2e test.

## What to build

1. `cmd_forget` on a rule whose status is not `active` changes nothing. It prints one line naming
   the rule, its current status and its recorded reason, for example `rule r... already ended
   (expired: the person said PR #42 was merged); nothing changed`. It exits 0, because the person's
   aim, the rule no longer holding, is met. Check how `store.update` and the status values are
   defined, and use the store's own constants for "active".
2. Unit tests through the CLI, as the other `cmd_forget` tests do:
   - forget on an expired rule leaves `status` and `status_reason` unchanged, exits 0, and prints the
     line;
   - the same for a superseded rule and a retired one;
   - forget on an active rule still retires it, as today.

   Watch the new tests fail on main first.
3. **Mutation:** write a prediction first, then remove the status check, and see which tests fail.
   Revert, and show from `git status` that nothing is left.
4. **Live:** run `SAY_ONCE_E2E=1 SAY_ONCE_E2E_MODEL=sonnet python3 -B -m unittest
   tests.e2e.test_s8_jobs23` up to 3 times, in the foreground, on the normal config. Never set
   CLAUDE_CONFIG_DIR, and never read any credentials file. Record each result. Then run it once on
   opus.

## Gates

- `python3 -B -m unittest discover -s tests` green, under 60 s.
- `SAY_ONCE_TEST_NO_GIT=1 python3 -B -m unittest discover -s tests` green.
- `tests/run-py39` green.
- `claude plugin validate solution` passes.
- `./check` all PASS.
- Conventional Commits, with no attribution lines.
- Clean tree, and no process left.

## Visible result

The live run's result, and the CLI line printed for an already-ended rule, both in the audit.

---

## Revision 1 (author, after `plan/s8/forget-ended/critique.md`; this section wins)

All nine findings are taken. Read the critique at
`/home/raoni/projects/say-once/plan/s8/forget-ended/critique.md` (main checkout, read-only).

- **Finding 1:** the ended statuses are exactly `expired`, `retired` and `superseded`. `forget`
  still retires `active` and `stale` rules: a stale rule is paused, not ended. Add a unit test that
  `forget` on a stale rule retires it. That test guards against a regression; it passes on main.
- **Finding 2:** on an ended rule that `store_mod.in_block_on_disk(ctx.root, rule)` finds in the
  CLAUDE.md block on disk, print the "already ended" line, then `_block_report` as today. It still
  exits 0, and the rule file is unchanged. Add a unit test after the pattern of
  tests/test_hardening_3.py:74.
- **Finding 5:** there is no "active" constant. Name the ended statuses as a local tuple in
  `cmd_forget`, checked against `store_mod.STATUSES`. Do not touch store.py.
- **Finding 8:**
  - The retired-rule test asserts that `status_reason` is unchanged after `forget --why "<something
    different>"`, and that the "already ended" line is printed, so it fails on main.
  - The mutation prediction: with the status check removed, the expired, superseded and retired
    tests fail, and the active and stale tests stay green. Also run a second mutation that widens
    the check to "not active": the stale test fails.
- **Finding 9:** success on the live run is 3 out of 3 on Sonnet and 1 out of 1 on Opus, for the
  whole test_s8_jobs23 module, both of its e2e classes. Stop at the first failure, triage it, and
  report it.
- **Finding 7:** the SessionStart hint at expire.py:597 is out of scope and stays.
