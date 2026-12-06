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

## Landing review

Reviewer: Opus 5.5 (claude-opus-5-5), a fresh context that did not write the lane. Read the diff
e74ec8a..8c388fe against the task and Revisions 1-3, and the critique.

### What I ran
- CLI probes (`say-once add` then `say-once tidy` in a scratch project) on the branch, and the same
  pairs through main's `solution/` (origin/main 7d1428f, tidy.py unchanged since e74ec8a).
- Unit suite 928 OK in 40.3 s; `SAY_ONCE_TEST_NO_GIT=1` OK; `tests/run-py39` OK;
  `claude plugin validate solution` passed with warnings; `./check` all PASS;
  `git merge-tree --write-tree origin/main HEAD` clean after `git fetch`.
- Mutation (prediction written first): in `_shares_command`, the executor's third clause
  `members - line` replaced by the author's literal `len(members) > 1`. Predicted exactly one
  failure, `test_a_line_naming_both_tools_is_a_repeat`, all else green. Result: exactly that one
  failed (928 run). Reverted with `git checkout`; `cmp` against the saved copy identical and
  `git diff HEAD --quiet` clean.
- Live, normal config: `test_s6_tidy` sonnet run 1 OK (scoped, commands [npm]; hook proof True,
  tidy proof False, the model removed the line), sonnet run 2 FAIL (see finding 2), opus OK
  (scoped, commands and keywords [npm, pnpm]; both proofs True, line kept). Extra sonnet runs:
  one more FAIL at the same step, then four OK in a scratch copy of the merged tree with debug
  logging (all scoped, both proofs True). Main's own test on main, sonnet x5: the supersede step
  passed every time, all five then failed at the marker check (the defect this lane fixes).
- `test_s8_skill_supersede` does not exist on the branch base; run on a scratch copy of the
  merge with origin/main, sonnet: OK.
- Secrets: the diff's added lines searched for key, token, password, PEM, home-path and e-mail
  shapes: nothing.

### Findings
1. **Medium, a question for the author and owner, not an executor defect.** The shared-command
   check returns "contradiction" without `contradicts()`, so a scoped rule flags lines that agree
   with it. Probed, branch only (main and unscoped rules: nothing to tidy): rule "Use pnpm, not
   npm" `--command pnpm` flags "Run pnpm -r build in CI." and "Never use npm for installs.";
   "Use pnpm instead of npm" flags "Use pnpm for installs.". Each also sets the Stop block. This is
   the owner's words read literally ("share a command name") and Revision 3's rule exactly, so it
   is not changed here (O-05). A narrow repair, if wanted: skip when the shared member is the
   rule's own `Text.tools` choice or is negated in the line.
2. **Medium, unproven cause.** 2 of my 6 branch sonnet runs of `test_s6_tidy` failed at the check
   kept from main, "an npm rule is still active": the model did not supersede the npm rule (its
   text was the longer "Use npm for installs (the lockfile is package-lock.json)"). Main: 0 of 5
   at that step. `compare()` between the two scoped rules gives no hint on main or branch
   (probed), so the lane's code does not decide it; the new CLAUDE.md hint and Stop block may draw
   the model's attention instead. The executor's earlier runs all passed that step. Not loosened.
3. **Low.** `_members` does not apply `_NOT_A_TOOL_AFTER_MAKE`, so "Make sure" counts as the
   tool make: "Make sure to npm run lint before pushing." `--command "npm run"` flags "Run npm run
   build in CI.". `Text`'s own tool finder skips it.
4. **Low.** `hook_hints` collects every say-once hook answer (SessionStart, UserPromptSubmit,
   PostToolUse and the Stop block), logged as "PostToolUse hints (all)". The proof stays sound:
   it needs the rule id, the hand line and "may contradict line", all plugin output.
5. **Info, the third clause.** "and the line does not name that other member" fits the owner's
   aim: without it an identical line ("Use pnpm instead of npm for installs.") is a contradiction
   (mutation above). Its cost: "Use npm, not pnpm." against "Use pnpm, not npm" stays a "repeat",
   the same as main for unscoped rules, so no regression.
6. **Info, the plural test.** `test_only_a_trailing_s_is_accepted` is new in this lane (absent on
   e74ec8a), changed between the lane's own commits. Not loosened: the new rule still contradicts
   the line (`--keyword installation` flags it, probed), so only the plural decision keeps it
   unreported.
7. **Info, the live proofs.** Both proofs read plugin output only (the hook event stream and
   `say-once tidy`), each needing the rule id and the hand line; neither can pass if the plugin
   never pointed at the line. Every check up to `npm_lines(block) == []` is kept; the marker
   checks are kept for an unscoped rule, as the owner chose. Nothing loosened.
8. **Info, unscoped unchanged.** Ten unscoped pairs give identical output on main and branch,
   including "instead of" read as a repeat.

### Verdict
**Land.** The code matches Revisions 1-3, every non-live gate is green, the mutation was caught as
predicted, and the live proofs are sound. Finding 1 goes to the author as a question; finding 2
is a red required run at a pre-existing step, recorded for the author.

## Revision 4 (fix round, executor Sonnet 5.5)
Changed `tidy.py` `_members` / `_shares_command`: `_members` now returns, per group, the members
present and the members rejected ("not" within three words before, or "instead of" just before),
and skips "make" when followed by a "not a tool" word (finding 3). The shared-command check fires
only when the rule's text rejects a tool and also chooses another of the group, and the line names
the rejected tool without rejecting it. So it does not fire when the shared tool is the one the rule
chooses (finding 1, first case) or the line negates it (second case). I used this rejection test,
not `Text.named`, because for "pnpm instead of npm" `Text.named` has no un-negated choice (both are
un-negated words); the "instead of" form needed its own reading. The old "line does not name the
other member" clause is subsumed: an identical "instead of" line rejects npm itself, so it stays a
repeat.
Tests (4 added, all failed before the change; 24 in the file): "Run pnpm -r build in CI." and
"Never use npm for installs." against "Use pnpm, not npm" (--command pnpm), "Use pnpm for installs."
against "Use pnpm instead of npm" (and "Use npm for installs." still flagged), and the "Make sure to npm
run lint" probe with `--command "npm run"` against "Run npm run build in CI.". Every owner case
passes, unscoped output unchanged.
Finding 4: the log label is now "say-once hook answers, all events", and `hook_hints` says so.
Gates: unit 932 OK in 38 s; NO_GIT OK; run-py39 OK; plugin validate passed with warnings; `./check`
all PASS.
Live (normal config), all 4 OK, all scoped, hook proof True every run:
- sonnet, commands [npm,pnpm] keywords [npm,pnpm], "Use pnpm, not npm, for installs": tidy proof
  False, the model removed the line (the accepted outcome).
- sonnet, commands [npm,pnpm], "Use pnpm, not npm, for installs": tidy True, line kept.
- sonnet, commands [npm] keywords [npm,pnpm], same text: tidy True, line kept.
- opus, commands [npm,pnpm] keyword install, "Use pnpm for installs, not npm.": tidy True, kept.
No run failed, so finding 2 (the model not superseding the npm rule) did not show this round; it
stays recorded, not chased.

## Re-review after the fix round

Reviewer: Opus 5.5 (claude-opus-5-5), the same landing reviewer, on the diff 37d15e2..8899229
against Revision 4.

### What I ran
- CLI probes (`say-once add`, then `say-once tidy`, in a scratch project) for findings 1 and 3, the
  owner's cases, other negations ("never", "don't", "no", "avoid", "rather than", "in place of", a
  word between "not" and the tool), and agreeing lines.
- The unscoped pairs (eleven, the earlier ten plus one) through main's `solution/` (origin/main)
  and through the branch: output identical (`diff` empty).
- Mutation, prediction written first: in `_members`, drop the "instead of" rejection, keeping only
  the "not" window. Predicted exactly two failures, `test_instead_of_is_a_contradiction_not_a_repeat`
  and `test_the_tool_an_instead_of_rule_chooses_is_not_flagged`, and everything else green. Result:
  exactly those two failed (932 run). Reverted with `git checkout`; `cmp` against the saved copy
  identical, and `git diff HEAD --quiet` clean.
- Gates: unit 932 OK in 38.3 s; `SAY_ONCE_TEST_NO_GIT=1` OK; `tests/run-py39` OK;
  `claude plugin validate solution` passed with warnings; `./check` all PASS;
  `git merge-tree --write-tree origin/main HEAD` clean after `git fetch`. Secrets search of the
  added lines: nothing.
- Live, normal config, `test_s6_tidy` on sonnet: OK. Scoped (commands [npm, pnpm]), "Use pnpm, not
  npm, for installs and package commands"; hook proof and tidy proof both True; the npm rule was
  superseded; the line was kept and its removal proposed.

### Findings
1. **Closed: earlier finding 1.** "Run pnpm -r build in CI.", "Never use npm for installs." against
   "Use pnpm, not npm" and "Use pnpm for installs." against "Use pnpm instead of npm" (all scoped to
   pnpm) now report nothing. "Don't use npm for installs." and "No npm in this repo." also report
   nothing.
2. **Closed: earlier finding 3.** "Make sure to npm run lint before pushing." `--command "npm run"`
   no longer flags "Run npm run build in CI.".
3. **Closed: earlier finding 4.** The log label now reads "say-once hook answers, all events", and
   `hook_hints` says so.
4. **Owner's cases pass.** Flagged: "pnpm instead of npm" (with and without "for installs"),
   "Use pnpm, not npm" scoped to npm or to pnpm, the three wordings the models used live, "Never use
   npm; use pnpm.", "Don't use npm, use pnpm." and "Use pnpm, not the old npm client.". Not
   flagged: "Use pnpm for the docs site.", "Use npm ci in CI." and the unrelated linter line.
5. **Low, residual false positives, not in the owner's examples.** Against "Use pnpm, not npm"
   scoped to pnpm, the shared-command check still flags the agreeing lines "Avoid npm for
   installs." and "Use pnpm rather than npm for installs.", because only "not" and "instead of"
   count as rejecting. "Use pnpm instead of npm for installs." and "pnpm only; never the npm client"
   are flagged by the Revision 1 `contradicts()` path. Main flags those two the same way for an
   unscoped rule, so that is consistent with today's tidy.
6. **Low, residual false negatives, not in the owner's examples.** These rules flag nothing against
   "Use npm for installs.": "Avoid npm, use pnpm.", "Use pnpm rather than npm.", "Use pnpm in place
   of npm.", "Use pnpm and do not ever run the npm client." (the "not" is more than three words
   before the tool), and "No npm: use pnpm." (the three-word window also marks the chosen pnpm as
   rejected). Against "Use pnpm, not npm", the line "Do not forget npm ci for installs." is not
   flagged, because its "not" is read as rejecting npm.
7. **Info.** Earlier finding 2 (the model sometimes not superseding the npm rule) did not show in
   this run. It stays recorded.

### Verdict
**Land.** Findings 1, 3 and 4 are closed, every owner case passes, unscoped output is identical to
main, the new mutation was caught as predicted, and every gate is green. Findings 5 and 6 are
wordings outside the owner's examples. Each one only adds a "may contradict" report or misses one;
tidy never edits a file.
