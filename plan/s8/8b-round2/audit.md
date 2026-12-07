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

## Landing review

Reviewer: Opus 5.5 (claude-opus-5-5), a fresh context that did not write the lane. Branch
`feat/s8-8b` at 090d7a2, against origin/main 97ffd23. Method: `scope.recommends` of this branch and
of origin/main side by side on about 190 attack texts (equal length and longer), and the real
`solution/bin/say-once hook PreToolUse` on throwaway projects with a scratch `CLAUDE_PLUGIN_DATA`
for five of them, both trees. Main refuses every equal-length command once, so every equal-length
"allowed" here is new.

1. **The comma fix is partial: a condition after the rejected alternative is still erased when no
   comma precedes it, even with words that are in the list.** `_ALTERNATIVE` cuts to the next
   `.,;!?`, so a colon, a dash, a bracket or a bare "and" does not stop it, and the condition is
   cut away before `_CONDITION_WORDS` looks. Refused once on main, allowed on first use here
   (the first two also through the real hook): "Use `npm publish`, not `yarn publish` (only after
   approval)"; "Use `npm publish` not yarn: approval first"; "Use `npm publish`, not `yarn publish`
   - only after approval"; "Use `npm publish`, not `yarn publish` and only after approval"; "Use
   `npm publish`, not yarn: requires approval"; "Use `npm publish` instead of yarn once approved";
   "Use `npm publish`, not yarn unless told otherwise"; "Use `npm publish` not yarn when
   releasing". Each holds a listed word (only, approval, requires, once, unless, when). This is the
   re-review's finding 2 in another punctuation, the class the owner's ruling says must refuse
   once. Fix wanted: the cut may remove only the negation and the alternative it names (one
   backticked span or one word), or the cut-away text is also checked for condition words other
   than the negation itself; pin these texts as must-refuse-once.
2. **A forbidding rule phrased by its consequence goes through when "with" sits before the
   command.** "Use `yarn publish`, with `npm publish` it breaks" (real hook: denied on main,
   context only here), "Use `yarn publish`. Use `npm publish` and you break the lockfile": "with"
   and "use" are positive words and "breaks"/"break" are in no list. Word-list class, but on the
   forbid side the owner named; at least "break", "breaks" belong with "broken", "fails".
3. **Inflections of listed words slip through.** "ok"/"OK" (only "okay", "okays" are listed),
   "okayed", "signs" ("sign" is listed), "needed" ("need", "needs" are): "Use `terraform apply` -
   Ana has to OK it" (real hook: allowed here, denied on main), "Use `terraform apply`, Ana signs
   off", "Use `npm publish`. Ana's OK is needed.", "Use `terraform apply`, Ana okayed it". Cheap to
   add with the fix of finding 1.
4. **The pinned known-limit example is honest but the audit's limit is incomplete.** "Use `npm
   publish` - Ana decides" is allowed and "decides" is in no list, as stated. But the audit names
   the word list as the only limit; finding 1 is a structural limit with listed words and must not
   be filed as "outside the list". Other open-end words seen allowed: "so long as", "assuming",
   "given", "sparingly", "rarely", "during", "within" (all refused once on main).
5. **Every listed condition word works.** Each of the 59 words of `_CONDITION_WORDS`, in a second
   sentence, after a comma, and after "not yarn,", refuses; "as long as" refuses with extra spaces,
   capitals, a sentence break and hyphens; plain "as" stays allowed.
6. **What holds.** Negations before the command ("Don't use X unless", "Avoid X", "Do not, ever,
   use X", "Never; use X"), every "instead of X use Y" order with X the restricted command, bans
   after it ("is forbidden", "?? Never!", "... never"), quoted, double-backticked and unquoted forms,
   and every command longer than the prefix behave exactly as on main. The grading case "Run them
   with `npm test`, not Jest" and "Use `npm publish`" go through (real hook: context, no deny).
7. **Reviewer mutation R1** (a line other than the executor's three): the `_CONDITION_AFTER` check
   in `_plain_recommendation` replaced by `if False:`. Prediction written first: exactly one
   failure, `test_refuses_35_needs_a_flag`, everything else green (row 31 is held by "permission").
   Result: exactly that one failure of 1168. Reverted; `git status` clean, `git diff` empty.
8. **Gates.** `time python3 -B -m unittest discover -s tests` with a scratch `CLAUDE_PLUGIN_DATA`:
   1168 tests OK (2 skipped), 54.1 s wall, under 60 s with little margin. `./check`: all good.
   `git merge-tree --write-tree origin/main HEAD`: exit 0, tree b3fec6e, no conflict. Secret search
   of `git diff origin/main...HEAD`: nothing. Not re-run by me: `tests/run-py39`,
   `SAY_ONCE_TEST_NO_GIT=1`.

**Verdict: fix.** Finding 1 lets a conditional rule ("only after approval") through on first use
where main refused it, with words already in the list; that is the risk the owner ruled out. Fix it
(with findings 2 and 3 alongside, small), pin the texts, then land.

## Fix round (Revision 2), executor Sonnet 5.5

Allow-list of shapes replaces the deny-list. At equal length `recommends` returns
`_plain_shape(text, segment)`: the whole text (case-insensitive, trailing period allowed) must be
"<verb> [them|it with] <cmd>" with verb use, run, prefer, always use, always run; optionally one
rejected alternative (", not X", " not X", " instead of X", " rather than X"); or "instead of X,
<verb> <cmd>". `<cmd>` is the backticked segment, case-sensitive; X is one backticked command or one
bare word, and it must not be the command itself. Anything else refuses once as on main.

Removed as dead: `_CONDITION_WORDS`, `_CONDITION_PHRASES`, `_CONDITION_AFTER`, `_ALTERNATIVE`,
`_plain_recommendation`. Kept: `_BEFORE_BAN`, `_AFTER_BAN` and the nearest-positive check, still the
only guard for a command longer than the prefix. The equal-length branch returns before them, so
"instead of X, use cmd" is not refused by the "instead" ban word.

Tests (`tests/test_s8_8b.py`): 37 must-refuse texts (landing review findings 1 to 4, the earlier
rounds, extra-word variants), 16 allowed shapes (including the grading case and "Use `npm
publish`"), the command-must-be-the-rule's-own check, and the forbid-polarity tests, unchanged.
Fail-first on the old code: the review-text test and the allowed-shapes test ("Instead of yarn, use
..." was refused by the ban word) failed; the forbid tests were green.

Mutations (predictions written first in the scratchpad `predictions.txt`; both reverted, tree clean):
- Widen the shape with trailing `.*`: predicted the review-text test, the harmless-text test and the
  older equal-length refuse rows fail, forbid and allowed tests green. Result: exactly those (11
  failures: the two new tests plus rows 24 to 27 and 31 to 35); allowed and forbid green.
- Drop the alternative-is-not-the-command guard: predicted only
  `test_the_command_must_be_the_rules_own`. Result: exactly that.

Hook runs (real `solution/bin/say-once`, scratch data): allowed: "Run them with `npm test`, not
Jest"; "Use `npm publish`". Denied once: the review's "(only after approval)", "not yarn: approval
first", "with `npm publish` it breaks", "Ana has to OK it", "so long as the build is green", and
"Never run `npm publish`".

What the allow-list misses (safe, possibly annoying): a recommendation phrased any other way is
refused once as on main, for example "Use `npm publish` for releases" (pinned as refused).

Gates: suite 1167 tests, 58.5 s (under 60 s, thin margin; the review measured 54 s on a quieter
machine), see the report for the other gates.
