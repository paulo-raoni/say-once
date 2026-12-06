# Critique of the "forget-ended" task file

Critic: Opus 5.5 (claude-opus-5-5), a fresh context that did not write the task. Read-only on main at
1127aac, except this file.

## Verdict

**Accept with changes.** The diagnosis is right and the fix is small, but "not active" is too
wide: it takes in `stale`, a status the plugin itself tells Claude to `forget`. Findings 1 and 2
must go into the task before the executor is briefed. The rest are clarifications.

## Findings

1. **`stale` must still be retired (must change).** `store.STATUSES` is
   `("active", "expired", "stale", "retired", "superseded")` (store.py:30). The task lists three
   ended statuses and its rule ("a rule whose status is not `active` changes nothing") also
   catches `stale`. A stale rule has not ended. It is paused because an anchor path disappeared, and
   `_anchors` sets it back to `active` when the path comes back (expire.py:703-709). The same
   function's line tells Claude to "ask the person whether to update or retire it
   (`say-once forget <id>`, then `say-once add` with the new path)" (expire.py:723-726). Under the
   task as written, that `forget` would print "already ended" and exit 0. The person's retirement
   would be silently dropped, and the rule could come back active later. Fix: refuse only
   `expired`, `retired` and `superseded`, so `forget` still retires `active` and `stale` rules. Add
   a unit test that `forget` on a stale rule retires it. That test passes on main, so it guards
   against regressions and is not a fail-first test. It should fail under the mutation that widens
   the check to "not active".

2. **Keep the CLAUDE.md block report when the ended rule is still on disk (must change).** Today,
   when the rule's line is in the on-disk block, `forget` prints `_block_report`
   (remember.py:406-407). The forget command body (commands/forget.md) and SKILL.md:68 both say to
   apply any block it prints. When a global rule expires while it is still listed in CLAUDE.md, the
   hook says only "it is still listed in CLAUDE.md" (expire.py:559-561). In that case `forget` is a
   natural way to get the corrected block. A no-op that prints one line loses that. Specify: when
   the status is ended and `store_mod.in_block_on_disk(ctx.root, rule)` is true, print the
   "already ended" line and then the block report. This is still exit 0, and the rule file is still
   unchanged. Add one unit test for it, after the pattern of
   tests/test_hardening_3.py:74. It does not affect the live test, because that rule is path-scoped
   and not in the block.

3. **Claim check: `cmd_forget`.** True in substance. It writes `status: retired` and overwrites
   `status_reason` with no status check. The range is remember.py:388-408, not 388-405 (the block
   report and `return 0` end at 408). On main, `forget` on a superseded rule also leaves
   `superseded_by` set next to `status: retired`, which is inconsistent. The fix removes that too.

4. **Claim check: `_ask_text`.** True. expire.py:585-602, with the line at 596-598. It is called
   at expire.py:945 with `store.list("active")` only, and the `asked` state makes it fire once per
   rule. In the failing run it fires at SessionStart, before the prompt hook ends the rule, so the
   hint is correct when it is shown. The conflict comes only from the order of events.

5. **Claim check: "use the store's own constants for active".** No such constant exists. store.py
   has only the `STATUSES` tuple, and every caller compares against the literal `"active"`
   (store.py:325, tidy.py:220/233/315/371, expire.py). store.py is not in the lane's boundary, so
   the executor cannot add one. Say so explicitly: name the ended statuses as a local tuple in
   `cmd_forget` (or check membership against values taken from `STATUSES`), and do not touch
   store.py.

6. **Exit 0 with no change does no other harm.** Checked each of these:
   - forget.md and SKILL.md: both only say "retire" and "apply any block printed". Item 2 covers the
     block.
   - tidy: it reads only active rules, and its own supersede path refuses non-active rules
     (tidy.py:371).
   - A blocked rule: enforcement and the lift guard read active rules only. The guard reports
     "no active rule with that id" (enforce.py:693-716), and an expired rule is no longer enforced
     even if its `mode` is still `block`. A no-op `forget` lifts nothing that was in force.
   - Recorded reason: kept. That is the purpose of the fix.

   `retired` on an already retired rule becoming a no-op is also fine: today it only overwrites the
   reason.

7. **Fixing `forget` alone should make the live assertion pass, and the hint is out of scope.**
   With the fix, Sonnet may still run `forget`, but the rule stays `expired` with its reason, so
   line 118 holds. Session 2 is a new session, and `_ask_text`/`_nudges` list only active rules
   (expire.py:945, 974), so the hint does not come back. The remaining cost is one wasted Bash call.
   Changing the hint at expire.py:597, or adding "nothing to run" to `_ended_line`, would edit
   expire.py, which is not in "Owns". Leave it out of this lane, as the task does, and record it as
   a possible follow-up. The task should say that explicitly, so the executor does not widen the
   boundary. The live test also depends on the model, so this is "should pass", not "will pass".

8. **The tests can fail on main, but only if the retired case is written with care.** On main,
   `forget` on expired or superseded rules changes the status to `retired`, so those tests fail. On
   a rule that is already retired, the status stays `retired` on main. That test fails on main only
   if it asserts that `status_reason` is unchanged after `forget --why "<something different>"`, or
   that the "already ended" line is printed. Say that in the task. The active case passes on main
   by design; it guards against regressions. The prediction for the mutation step should then name
   these: expired, superseded and retired fail; active and stale stay green.

9. **Live step: no pass criterion.** "Up to 3 times... record each result" does not say what
   counts as success, or when to stop early. State one, for example: stop at the first failure and
   triage it; success is 3/3 on Sonnet plus 1/1 on Opus. Also check that both e2e tests in
   test_s8_jobs23 are covered, since the command runs the whole module.
