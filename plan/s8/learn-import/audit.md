# Audit: S8 lane "learn-import"

Executor: Sonnet 5.5 (claude-sonnet-5-5). Branch `feat/s8-learn-import`, two commits, not pushed.

## Part A (commit "feat(failures): read a failed relative import ...")
- `_UNUSABLE` gained `attempted relative import` and `no known parent package`. `no module named`
  stays exactly as it was (Revision 1).
- Tests in `tests/test_s8_learn_import.py`. Failing on main before the change: the classifier case,
  the hook nudge for the grading payload (exit 1), and the pytest collection case. Regression guards
  that pass on main by design: saved `--fails` lesson refused in the next session, plain failing
  test run gives no nudge, assertion failure plus an unrelated traceback stays silent.
- Judgement: a `pytest` run whose collection dies on "attempted relative import" now also gets the
  nudge. Kept: that way of running does not work here. Pinned by a test.
- Visible result, the nudge for `python3 app/cli.py hello Ana` (signature keeps the command up to
  its first argument): "say-once: `python3 app/cli.py hello` failed here. If it does not work in
  this project at all (not a failing test, a typo or a network error), find what does work and,
  before you finish, save the lesson: `say-once add --by claude --fails "python3 app/cli.py hello"
  --text "Use <what works>; python3 app/cli.py hello does not work here" ...`".

## Part B (commit "fix(scope): let a recommended command equal ...")
- `scope.recommends`: `len(words) <= len(want)` became `<`; docstring updated with the ruling.
- Case `23_same_as_prefix` left `MUST_REFUSE` and became `RecommendedCommand.test_23_same_as_prefix`
  (allow), with the owner's quote from `plan/slices.md` item 2 as its comment. No other existing
  test changed. New: "Run them with `npm test`, not Jest" scoped to `npm test` is shown on the first
  `npm test` (hook output: "say-once: the rule for `npm test`: Run them with `npm test`, not Jest
  (why: ...; id ...)") and not again in the same session. Unit tests for the three forbid texts
  ("Never run `npm publish`", "`npm publish` requires approval", "don't run `npm test`, use `pnpm
  test`") assert `recommends` is False; they pass on main and after.
- Fail-first: with the old `<=` restored, exactly the 3 new allow tests fail (test_23,
  run-them-with-npm-test, the unit allow case).
- Polarity mutation (`if len(words) == len(want): return True` before the text analysis). Prediction,
  formed before running but only written down here, so this is weaker than C-29 wants: the forbid
  tests and every MUST_REFUSE row whose command equals the prefix fail (01, 02, 03, 05, 06), plus
  the "plain command refused" tests (08, 09, 10, 13, unit signature); allow tests stay green.
  Result: 13 failed (01, 02, 03, 05, 06, 08, 09, 10, 13, test_signature_and_pure, the new forbid
  test, plus `test_scope.Hooks.test_command_prefix_refuses_once` and
  `test_s8_job6.CommandStrikes...first_refused_then_two_strikes`, which I had not named: they also
  expect a plain equal-length command to refuse, so the coupling is legitimate). Allow tests stayed
  green. Reverted from a saved copy; `git status` clean afterwards.

## Gates
Unittest 1055 OK (skipped 1); `SAY_ONCE_TEST_NO_GIT=1` OK; `tests/run-py39` OK; `claude plugin
validate solution` passed; `./check` "All good"; `git merge-tree` against origin/main clean.

## Live check: not green, and not from this change
`SAY_ONCE_E2E=1 SAY_ONCE_E2E_MODEL=sonnet python3 -B -m unittest tests.e2e.test_s3_failures` failed
twice on this branch with "make test did not run after the refusal", and once on the main checkout
(3e50383) the same way. So it fails without this lane's code. Cause not investigated (model
behaviour or environment). It checks a `command not found` lesson, not the ImportError, so it is
not proof of Part A anyway.

## Conflicts with the contract
None found.

## Landing review

Reviewer: Opus 5.5 (claude-opus-5-5), a fresh context that did not write the lane. Read the diff
`a7b67bf..cb0fa11`, Revision 1 of the task and the critique.

1. **Part B lets conditional rules through on first use (blocking).** Run through
   `solution/bin/say-once hook PreToolUse` in a scratch project, the rule saved with `--command`
   equal to the run command, this branch against main `a7b67bf`:
   - Still refused on both: "`npm publish` only after approval", "do not use `npm test`",
     "`npm test` is broken, use `make test`", "avoid `git push`", "Use `npm publish` only after
     approval", "Use `npm publish` after approval", "Use `npm publish` (requires approval)",
     "Use `npm test`, never `npm publish`", "Use `npm test` and `npm publish`",
     "Use `npm publish --dry-run`, never `npm publish`".
   - Refused on main, now allowed on first use: "Use `npm publish`, but only after the release
     manager approves", "Use `npm publish`, but ask the owner first", "Use `npm publish`, it is
     forbidden without approval" (the clause check stops at the comma); "Run `git push`; never to
     main without review" (stops at `;`); "Get approval first. Then run `npm publish`.", "Ask the
     owner first. Then run `npm publish`", "Do not deploy on Fridays. Use `npm publish`" (the
     before-check stops at ". "); "Use `npm publish` with permission from Ana", "Run `git push`
     once CI is green", "Run `git push` when the owner says so", "Use `npm publish` - needs
     sign-off" (no listed ban word); "Run `npm test` with `--runInBand`" (the plain command goes
     through though the rule wants a flag).
   The same gap already exists on main for commands longer than the prefix ("Use `npm publish
   --tag beta`, but ask the owner first" allows `npm publish --tag beta` on both), and
   `test_known_limits` names the sentence-boundary case. What this lane changes is its reach:
   before, the bare restricted command always refused once; now a conditional rule on the bare
   command refuses nothing. The rule is still shown as context, but the refusal is the guarantee,
   and the owner's ruling keeps refusal for a rule that forbids or conditions the command
   (2026-12-05: "npm publish requires approval ... still refuse once"). None of the attack texts is
   in the tests. Fix wanted, narrow: when the segment is exactly as long as the prefix, require the
   whole rule text (every clause and sentence) to hold no word of `_BEFORE_BAN | _AFTER_BAN` and
   no condition word (at least: ask, permission, approve(s/d), once, when, first, needs, review,
   sign-off); pin the texts above as must-refuse rows. If the freeze comes first, landing as is
   needs the owner's yes, with this listed in the README's known limits.
2. **Part A: the pattern can nudge on a test that only prints the words (minor, accept).**
   `looks_unusable` reads the first 4 KiB of any output, so an assertion failure that quotes
   "attempted relative import with no known parent package" or "no known parent package" nudges
   (checked: True). The existing `no module named` has the same false positive (checked: True),
   the nudge is advisory, once per session, and itself says "not a failing test". Acceptable.
3. **Part A: pytest collection nudge (accept).** A collection error on a relative import means
   this way of running does not reach the code; the nudge is the right answer and it is pinned by a
   test. Matching "attempted relative import beyond top-level package" too is wider (often a
   code bug, not a way of running), but the nudge is soft; no change wanted.
4. **Mutation (C-29, a different line than the executor's).** Prediction written before the
   change, at 16:46 UTC: neutering the before-ban refusal in `_recommended_at` turns red exactly
   MUST_REFUSE 16, 17, 18, 19, 20, 21b and the new forbid test, 7 in all, everything else green.
   Result: exactly those 7 failed, 1055 run. Reverted from a saved copy; `git status` clean.
   The forbid tests do hinge on polarity. They do not cover finding 1.
5. **Case 23 is the only existing test whose expectation changed.** `git diff a7b67bf -- tests/`
   removes only the `23_same_as_prefix` row and its comment; it reappears as an allow test with
   the owner's quote. Confirmed.
6. **Gates on the merge with origin/main 3e50383 (scratch worktree, clean merge):** the suite
   1055 OK (skipped 1) in 52 s wall, under the 60 s budget; `SAY_ONCE_TEST_NO_GIT=1` OK (skipped
   75) in 45 s; `./check` "All good"; secrets search of the diff: no hits. Not re-run by me:
   `tests/run-py39`, `claude plugin validate solution`, the executor's fail-first with `<=`.
7. **The live test fails on main too: pre-existing.** I ran `SAY_ONCE_E2E=1
   SAY_ONCE_E2E_MODEL=sonnet python3 -B -m unittest tests.e2e.test_s3_failures` once, alone, on
   main's code (origin/main 3e50383, a scratch checkout), with the normal config: FAILED in 39 s,
   "make test did not run after the refusal" (`test_s3_failures.py:144`); the log shows session 1
   went straight to `make test` and session 3 obeyed the lesson without trying, both fallbacks ran.
   Same failure as the executor's, so it is not caused by this lane. Cause not investigated.

**Verdict: fix.** Part A can land as is. Part B needs finding 1 fixed (conditional rules on the
bare restricted command must still refuse once, with the attack texts pinned as tests) before it
lands; landing it as is would need the owner's yes and a known-limits line.

## Fix round

Executor: Sonnet 5.5. origin/main merged in (no rebase). Landing-review finding 1, equal length only.

- Fail-first on the reviewed code: the 12 must-refuse rows 24 to 35 in `MUST_REFUSE` (the review's
  11 conditional texts plus "Run `npm test` with `--runInBand`") all failed before the change.
- Change: at equal length `recommends` also calls `_plain_recommendation`: no word of
  `_CONDITION_WORDS` (the before/after ban sets plus ask, approve, once, when, first, needs, review,
  sign, but, Fridays, ...) anywhere in the text, once the rejected alternative ("..., not Jest")
  after the command is cut; and none of `_CONDITION_AFTER` (with, on, in, for, from, at, by) after
  the command. Longer commands are unchanged. The grading case and the other allow tests stay
  allowed.
- Mutation prediction, written before running: dropping the condition-word check (the final
  `any(w in _CONDITION_WORDS ...)`) turns red the MUST_REFUSE rows 24, 25, 26, 27, 28, 29, 30, 32,
  33, 34 (their conditions are condition words, not "after" words) and nothing else; 31 and 35 stay
  green because `_CONDITION_AFTER` ("with") still catches them, and every allow test stays green.
- Mutation result: exactly the 10 predicted rows failed (24 to 30, 32, 33, 34), 1076 run; 31 and 35
  and every allow test stayed green, as predicted. Reverted from a saved copy.
- Gates after the fix: suite OK, NO_GIT OK, run-py39 OK, plugin validate passed, ./check All good.

## Re-review after the fix round

Reviewer: Opus 5.5 (claude-opus-5-5), the same fresh context as the landing review, not the
executor. Range `8e4d238..3d58d58` (the code change is `8cf1dcf..3d58d58`). Rules run through
`solution/bin/say-once hook PreToolUse` in a scratch project, saved with `--command` equal to the
command run, against the pre-fix code `8e4d238` for comparison.

1. **The 11 conditional texts now refuse at equal length.** All 11 from the landing review, and
   "Run `npm test` with `--runInBand`", give deny (all were allow before the fix). Each is pinned
   as a must-refuse row, 24 to 35.
2. **A condition after the rejected alternative is erased (blocking for part B).** `_ALTERNATIVE`
   cuts from "not" / "instead of" / "rather than" to the end of the sentence (`[^.;!?]*`), commas
   included, so what follows the alternative is never read. Allowed now, refused once on main:
   "Use `npm publish`, not `yarn publish`, and only after approval"; "Use `npm publish` instead of
   yarn, but only with the owner's approval"; "Run them with `npm test`, not Jest, and only in CI".
   ("... rather than yarn; never without approval" refuses, since `;` ends the cut.) Fix wanted:
   stop the cut at a comma too (`[^.,;!?]*`), and pin these texts.
3. **Synonyms slip past `_CONDITION_WORDS` (a known limit of any word list).** Allowed now, refused
   once on main: "Run `git push`. Ana has to okay it." (a condition in a second sentence), "Use
   `npm publish` provided the tests pass", "Run `git push` as long as CI passes", "Run `git push`
   provided Ana agrees", "Use `npm publish` pending a green release check", "Use `npm publish` –
   Ana decides". The rule is still shown as context; the refusal is not there. This needs a
   known-limits line if part B lands.
4. **The grading case is still allowed.** "Run them with `npm test`, not Jest" scoped to `npm
   test` gives allow on first use, and so does "Use `npm publish`".
5. **The side effect is acceptable.** "Use `npm test` for unit tests" now refuses once ("for" is in
   `_CONDITION_AFTER`). That is main's behaviour, the safe direction, and the denial shows the
   rule. No test pins it.
6. **Longer commands are unchanged.** "Use `npm publish --tag beta`, but ask the owner first",
   "Get approval first. Then run `git push origin main`", the lint `--fix=false` rule and "Use
   `make test` instead of `make`" give the same result as before the fix (allow). The first two
   are the older gap, already a known limit.
7. **Mutation (a different line than the executor's).** Prediction written first (17:00 UTC):
   making the `_CONDITION_AFTER` check not refuse turns red only `test_refuses_35_needs_a_flag`.
   Row 31 stays green because "permission" is also in `_BEFORE_BAN`. Result: 35 failed as
   predicted. One extra failure, `test_hardening_3.Item1RedactedReason.test_both_rules_and_a_later_add`,
   is about the CLAUDE.md block and does not reach `recommends`. It passed 3 times out of 3 alone
   on clean code, so it is a flaky test, not coupling (a finding for whoever owns that file).
   Reverted from a saved copy; `git status` clean.
8. **Gates on the merge with origin/main 25c72c6 (includes PR #65, clean merge):** suite 1099 OK
   (skipped 1) in 55 s wall, under 60 s but with little margin; `./check` "All good"; secrets
   search of the code diff: no hits (one test line builds a `.env` value at runtime). Not re-run by
   me: `SAY_ONCE_TEST_NO_GIT=1`, `tests/run-py39`, `claude plugin validate`.

**Verdict: land part A only.** Part B still lets conditional rules through on first use where main
refused them once: finding 2 is a structural hole with a one-character fix, and finding 3 is the
open end of a word list. Revision 2 named this the one fix round. Landing part B anyway, with the
fix from finding 2 and finding 3 in the known limits, is the owner's call.
