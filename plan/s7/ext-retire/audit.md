# Audit: ext-retire (S7d)

Model: executor on Sonnet 5.5 (claude-sonnet-5-5). No live `claude -p` run was made, so no live model to report.

## What was built (TASK.md with Revision 1)
- `solution/lib/say_once/usage.py` (new): `usage.json` in the data folder, locked like `state._locked`
  (it reuses `state._locked/_load/_save`), atomic, capped at 64 KiB (inactive rule ids go first, then the
  oldest sessions, then the oldest rules). Schema: `{v, sessions:[[stamp, sid-hash12]], rules:{id:{last,n}}, nudged, nudged_ids}`.
  Constants at the top. `record`, `record_session` (skips "unknown", once per session id), `unused`, `due_nudge`, `nudge_text`.
- One-line calls: `scope.py` `_mark_shown` (`usage.record` when the mark reads back; covers shown and first-write refusal),
  `failures.py` `on_PreToolUse` (`usage.record` just before the deny). Plus the `usage` import in each.
- `tidy.py`: new `on_SessionStart` (counts the session, builds the nudge) and the `usage` import. No tidy CLI section (Revision 1.1).
- `tests/test_retire.py`: 18 tests. Candidates: scoped, active, not block, no strikes. Fails-only lessons, project-wide rules never listed.
- Not touched: `main.py`, `guard.py`, `backstop.py`, `README.md`, `expire.py`, `enforce.py`, `TASK.md`. No other file needed.
- Conflicts with CLAUDE.md: none found. Not done (optional in Revision 1.4): recording where a lesson covers a failure.

## Gates
1. Fast suite: 489 tests OK, 17 s; `test_retire.py` alone 0.11 s (lane adds under 1.5 s).
2. No-git run (`SAY_ONCE_TEST_NO_GIT=1`): 489 OK (skipped 31).
3. `tests/run-py39`: 489 OK (skipped 33).
4. `claude plugin validate solution`: passed with warnings (the standard note only).
5. `./check`: only the README FAIL; secret scan PASS.
6. Secret search over the staged diff: hits are only identifiers (`secrets.scrub`, the word "secret" in docs/tests); no value.
7. Each test imports `usage`, which did not exist before, so all fail without the code. The listed cases are in `Listing`/`Nudge`/`Log`.
8. Mutation. Prediction written first: removing `usage.record` in `scope._mark_shown` fails `test_rule_acted_on_is_not_listed`
   and `test_log_holds_no_rule_text`; everything else stays green, including the scoped-lesson test (the failures call site).
   Result: exactly those two failed (one error, one failure), 16 passed. Reverted; `git diff` shows only the intended lines.
   Finding: `test_rule_acted_on_long_ago_is_listed_again` does not depend on the record call (it never records), by design.
9. Merged-tree suite: see below.
10. SessionStart cost with 200 rules (in-process, no interpreter start): 5.9 ms on the nudging session, 0.2 ms when not due, 0 without data folder (limit 20 ms).

## Visible result (script: replayable; paths shortened)
Two scoped rules saved with the CLI, `said_at` set back 20 days by hand, 9 SessionStart hook calls with distinct ids,
one PreToolUse Read in rule A's scope, then the 10th SessionStart. (The nudge fires at the first session where the
10-session test holds, so rule A's use is recorded before the 10th, not after an 11th; the output lists only rule B.)

```
--- PreToolUse: Claude reads api/app.py (rule A comes up)
...additionalContext: "say-once: the rule for `api/**`: Every API handler validates input with validate_payload (...id r20261204-9c1d4f)."
--- 10th SessionStart (the say-once preamble is cut; this is the added part)
say-once: 1 rule never came up in the last 10 sessions (use is counted on this machine only). Ask the person whether to retire it. A rule for files that are rarely touched may still be worth keeping.
- r20261204-47d002 (20 days old): Migrations are reviewed by the data team before merging. To retire: say-once forget r20261204-47d002 --why "never came up in 10 sessions"
--- usage.json
{"nudged": "...", "nudged_ids": "b91411eb6e35", "rules": {"r20261204-9c1d4f": {"last": "...", "n": 1}}, "sessions": [[stamp, hash] x 10], "v": 1}
```
Only ids, hashes, stamps and counts are in the log. Not confirmed here: behavior in a real Claude Code session.
