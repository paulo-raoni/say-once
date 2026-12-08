# Audit: seen-and-dupes

Commit 1 (`fix: flag a rule saved twice under another scope spelling`): `store.scope_path_key`
(public, no scope import) used in `Store.overlapping` and `tidy._scope_key`; `tidy.new_rule_hits`
reports exact or near text across different scope keys (never contradiction). `compare` and
`report` unchanged apart from the key; `test_tidy.py:103` untouched.

Commit 2 (`fix: no first-use refusal in the session that saved the rule`): `remember._mark_shown`
called from `on_PostToolUse` (new success path, reads `tool_response`) and from
`on_PostToolUseFailure`; sets the literal `"shown"` key, only for an active rule stored by this
session; no `usage.record`. One line in `docs/how-it-works.md`.

Exits: (i) tests `test_add_names_the_older_rule_under_another_spelling`,
`test_tidy_reports_the_repeat_across_spellings`, plus converse `test_spellings_that_differ_stay_apart`.
(ii) `test_hook_names_the_older_keyword_rule_for_a_near_pair` (grader's B13 pair, `near`).
(iii) `SavedHere` tests: saving session not denied, other session denied once, other-session rule
denied, non-save command marks nothing, failure path, compaction refuses again.

Fail first (new code reverted, tests run): scope_path_key test errored (no attribute); the add,
tidy and hook tests failed or errored (no overlap line, "nothing to tidy", empty hook output);
4 SavedHere tests failed with remember.py restored to HEAD (saving session, failure path,
compaction, strike). Then all 14 green.

Side effect (meant): a check-backed rule broken right after its save in the saving session gets a
strike (1, remind) instead of a refusal; pinned by a test.

Gates: tests/run_parallel.py 1409 tests, 0 failures; ./check all PASS. Nothing blocked. The
ADR 0009 line is the author's.

## Revision 2

`tidy.new_rule_hits` skips the cross-scope merge line for a near pair that contradicts ("Use pnpm,
not npm" vs "Use npm, not pnpm"); the message tail is a tuple of words joined at run time, so
`secrets.own_text` gains nothing; the docs line is rewrapped. Fail first (tidy.py at HEAD): the
contradiction test and the own_text test both failed; both pass now. Suite with `python3 -B`, `./check`: see commit.
