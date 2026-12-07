# Audit: lane 8b-round2

Executor: Sonnet 5.5 (claude-sonnet-5-5). Branch `feat/s8-8b`, from main 97ffd23.

## Cherry-pick
`63e444f 3d58d58` brought in as 261035d and d975141. Only conflict: `plan/s8/learn-import/audit.md`,
main's side kept (not edited). The macOS fix in `relpath_of` was untouched.

## Changes (commit "fix(scope): refuse a conditioned recommended command once...")
1. `_ALTERNATIVE` cut now stops at a comma (`[^.,;!?]*`).
2. Added to `_CONDITION_WORDS`: provided, pending, okay, okays. New `_CONDITION_PHRASES`
   ("as long as"), checked as a phrase in `_plain_recommendation`. "unless" and "approval" were
   already there (regression rows pinned only). A plain "as" stays allowed (pinned).
3. Forbid polarity tests, equal length and longer than the prefix.
All new tests are in the new `tests/test_s8_8b.py` (fixed name). `test_s8_decisions.py` and
`test_s8_learn_import.py` were changed only by the cherry-picked commits.

## Fail-first
Before the code change, `test_a_condition_after_the_rejected_alternative` and
`test_condition_synonyms` failed (2 of 7); the allowed and forbid tests were green. After: 7 of 7.

## Mutations (predictions in writing first, then reverted; tree clean after)
- M1, comma cut restored to `[^.;!?]*`: predicted only the alternative test fails. Result: exactly
  that one (1 failure in the s8 tests).
- M2, `_BEFORE_BAN` check in `_recommended_at` disabled: predicted `test_longer_than_the_prefix`
  plus existing MUST_REFUSE rows that rest on the before-ban, equal-length forbid green. Result:
  7 failures: that test and rows 16 to 20 and 21b of test_s8_decisions; the equal-length forbid
  test stayed green (a condition word refuses it too).
- M3, phrase check removed: predicted only `test_condition_synonyms`. Result: exactly that one.

## Visible result: the hook on scratch projects (real `solution/bin/say-once`, scratch data dir)
- "Run them with `npm test`, not Jest", `--command "npm test"`: allowed, context shown.
- "Use `npm publish`", `--command "npm publish"`: allowed, context shown.
- "Use `npm publish`, not `yarn publish`, and only after approval": denied once.
- "Never run `npm publish`": denied once.

## Known limit (pinned, not desired)
A condition in words outside the list, in any sentence: "Use `npm publish` - Ana decides" is
allowed (`test_known_limit_a_condition_word_outside_the_list`). The critique showed a condition in
a second sentence is already caught, so that is not the limit.

## Gates
Suite: 1168 tests, 52 s (under 60 s). `SAY_ONCE_TEST_NO_GIT=1`: OK, 52 s. `tests/run-py39`: OK
(101 s). `./check`: all good. `git merge-tree --write-tree main HEAD`: clean tree id, no conflict.
Live Sonnet e2e: replaced by the hook runs above, per Revision 1. No push, no stash.
