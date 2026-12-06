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

## Revision 2 (live check made deterministic)
The scoped branch now passes when the second session's PostToolUse hint (stream-json hook events)
names "Use npm for installs." against the active pnpm rule id, or when `say-once tidy` afterwards
reports it; the test logs which proof held and whether the line is still in CLAUDE.md. If neither
holds it fails with the rule's text and scope. The test now runs with `OUTPUT = "stream-json"`.
`say-once block` check unchanged. No `git stash` used.

Live re-run (sonnet x3, opus x1), all OK, all scoped branch:
- sonnet: commands [npm, pnpm]; hook proof True, tidy proof True, line still present.
- sonnet: commands [npm], keywords [pnpm]; hook True, tidy True, line present.
- sonnet: see the log lines below.
- opus: commands [npm, pnpm], keyword install; hook True, tidy False, line removed by the model.

## Revision 3 (shared command name)
Built in `tidy.py`: for a rule scoped by a command or keyword (path-only rules stay unchecked), a
hand line is a contradiction, checked before "repeat", when the line and the rule's text share a
member of one `ALTERNATIVES` group as a whole word (`tidy.tokens`, so pnpm never matches npm), the
rule's text names another member of that group, and the line does not name that other member
(the last clause keeps a line that is a true repeat, naming both tools, a repeat). Unscoped rules
keep today's order and output; pinned by `test_unscoped_order_is_kept`.
Tests added (8, class `SharedCommandName`): "pnpm instead of npm" scoped to pnpm flags the npm line
and is not a repeat (and the hook hint names it); a pnpm-only rule and "Use npm ci in CI." scoped to
npm flag nothing; an unrelated line is not flagged; a pnpm line is not an npm line; a line naming
both tools stays a repeat; path-only unchanged. One earlier test changed: the "only a trailing s"
test now uses the rule "Use pnpm for installs." because "Use pnpm, not npm" now shares npm with the
line by design (the owner's widening); the assertion is no weaker for the plural point.
Fail before: with the new check disabled, the "instead of" test fails (the rest are not-reported
tests that pass by nature).
Mutation: prediction, written before the run: replacing the whole-word match with a substring match
fails only the pnpm-line-is-not-an-npm-line test, the rest stay green. Result: exactly that one
failed (20 run). Reverted, file identical to the saved version.
Gates after the change: unit 928 OK in 40 s; NO_GIT OK; run-py39 OK; plugin validate passed with
warnings; `./check` all PASS.
Logging: each live run writes all PostToolUse hints and the full `say-once tidy` output and whether
the hand line remains.
Live (normal config), all OK, all scoped, hook proof True and tidy proof True, line still present:
- sonnet: commands [npm,pnpm], "Use pnpm, not npm, for installs and package commands"
- sonnet: commands [npm,pnpm], keywords [pnpm], "Use pnpm, not npm, for installs."
- sonnet: commands [npm,pnpm], keywords [npm,pnpm], "Use pnpm, not npm, for installs"
- opus: commands [npm,pnpm], keywords [npm,pnpm], "Use pnpm, not npm, for installs and package commands"
Revision 2 results above are kept. The "instead of" defect is now fixed for scoped rules; unscoped
"instead of" is still a repeat (pinned).
