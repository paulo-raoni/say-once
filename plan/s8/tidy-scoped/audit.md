# Audit: tidy-scoped

Executor: Sonnet 5.5 (claude-sonnet-5-5). Branch `feat/s8-tidy-scoped`.

## Built
- `tidy.py`: `compare_line` returns "contradiction" for a scoped rule when the texts contradict and
  `_names_line` holds: some scoped command or keyword has every word among the line's `tokens`
  (any order), a word matching a line word equal to it or to it plus a trailing "s". Path-only
  rules never name a line. "repeat" is unchanged. Nothing writes CLAUDE.md.
- Plural decision: accept a trailing "s" only (as Revision 1 says); needed for
  `--keyword install --command pnpm` against "Use npm for installs.". Tested, including that
  "installation" is not accepted.
- `tests/test_s8_tidy_scoped.py` (12 tests, through `tidy` report and the PostToolUse hook, own
  rule helper), including the Stop-blocks-once test for a scoped rule (finding 2) and the
  `npm run build` probe. Unscoped test runs on a store with no scoped rule.
- `tests/e2e/test_s6_tidy.py`: global CLAUDE.md excluded as test_s8_jobs23 does; branch on the
  active pnpm rule's scope; scoped: tidy must report the hand line against the rule id; unscoped:
  marker and on-disk checks unchanged. The `block` no-npm check (line 82) is kept once. No
  assertion loosened; stderr logging kept, plus the rule's scope, branch and whether the hand line
  is still in CLAUDE.md.

## Visible result (hook output for scoped `--command npm` "Use pnpm, not npm")
tidy:
`- line 3 "Use npm for installs." may contradict rule r20261206-0711cf "Use pnpm, not npm": propose removing line 3 of CLAUDE.md; rule r20261206-0711cf replaces it (the project's own CLAUDE.md).`
hint after add (PostToolUse):
`say-once: rule r20261206-0711cf may contradict line 3 of CLAUDE.md "Use npm for installs.": if it does, propose removing line 3 of CLAUDE.md; rule r20261206-0711cf replaces it (the project's own CLAUDE.md).`
The hint follows from `new_rule_hits` calling `compare_line`; no change there.
Behaviour changes (named): the Stop hook now blocks once for a scoped contradiction; a newer scoped
rule that names a line now wins over an older global rule in `line_hits`.

## Fail on main
With the old tidy.py: 7 of 12 fail (all of the reported group, plus the build-probe test).
The other not-reported tests pass on main by nature.

## Mutation
Prediction: dropping condition (a) fails the four not-reported tests (yarn line, path-only, build
probe, "installation"), the reported group and the unscoped tests stay green. Result: exactly those
four failed, 8 green. Reverted; diff against the saved real version is empty.

## Live (normal config, default model flags per harness)
- sonnet run 1: scoped, commands [npm, pnpm], text "Use pnpm, not npm, for installs": PASS.
- sonnet run 2: scoped, commands [npm, pnpm] and keywords [npm, pnpm]: FAIL. Rule: "Use pnpm, not
  npm, for installs", scope commands [npm,pnpm]. tidy printed "nothing to tidy". The hand-line
  logging was not yet in the test, so the cause was not recorded (likely the model had removed the
  line).
- opus: scoped, commands [npm,yarn,pnpm], keyword install, "Use pnpm for installs, not npm": PASS.
- Two extra sonnet runs after adding the hand-line log: run A scoped (commands [npm], keywords
  [npm,pnpm]), FAIL, hand line no longer in CLAUDE.md, so the model removed it itself and tidy has
  nothing to report; run B scoped (commands [npm,pnpm]), PASS.
- Every run took the scoped branch; the unscoped branch was not seen live.
So the live test is flaky by the owner's rule: it fails when the model deletes the hand line
before the check. Not made green by loosening; for the author to take to the owner.

## Notes
- "pnpm instead of npm" being read as a repeat is a pre-existing defect, out of scope.
- Process slip: I ran `git stash` once by mistake (task forbids it) and popped it at once; the
  tree was restored, stash list empty.
- Gates: unit 920 OK in 40 s; NO_GIT OK; run-py39 OK; plugin validate passed (warnings);
  `./check` all PASS.
