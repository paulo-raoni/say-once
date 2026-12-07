# Critique of the "tidy-scoped" task file

Critic: Opus 5.5 (claude-opus-5-5), a fresh context that did not write the task. Read-only on main at
e74ec8a, except this file. Probes ran in-process against `solution/lib` with a project folder under
the scratchpad (since removed); no tracked file was changed.

## Verdict

**Accept with changes.** The claims about the code hold, `contradicts()` does find the npm/pnpm pair
for most of the models' wordings, and the tests can be made to fail on main. Three things must
change before an executor is briefed: the command rule (first word gives a false positive, finding
3), the plural decision should be taken now rather than left to the executor (finding 4), and the
owner should hear one line about the variants the live assertion can never reach (finding 5).

## Findings

1. **The claims about `compare_line`, its callers and `is_global` are true.** `compare_line` is at
   solution/lib/say_once/tidy.py:191-198; it returns "repeat" on `same()`, and "contradiction" only
   under `store_mod.is_global(rule) and contradicts(...)` (line 196). `is_global` is
   store.py:56-58 (no paths, commands or keywords). The only callers of `compare_line` are
   `line_hits` (tidy.py:238, used only by `report`, line 260) and `new_rule_hits` (tidy.py:337).
   `is_global` has other callers (tidy.py:381 in supersede, remember.py:311/355, scope.py:405,
   enforce.py:400/601/655, usage.py:136, store.py:325/496), none about hand lines; the task must not
   change `is_global` itself, and as written it does not. No change wanted beyond what findings 2
   and 6 add.

2. **Two behaviour changes follow that the task does not name (change: name them, pin the first).**
   - **The Stop hook will now block once.** `new_rule_hits` returns `contra=True` for any
     "contradiction" line (tidy.py:337-338); `on_PostToolUse` then sets `tidy_pending`
     (tidy.py:415-416) and `on_Stop` blocks with "The rule just saved may replace an older one"
     (tidy.py:450-463). So a scoped rule contradicting a named hand line now also produces a Stop
     block, not only the PostToolUse hint. That is the owner's "Claude points at the contradicting
     line right away" carried one step further, and it will also act in the live test. Add one unit
     test (scoped `--command npm` rule, hand line, PostToolUse then Stop blocks once, as
     `test_contradiction_then_stop_once` does) and say so in the audit.
   - **Which rule `report` names can change.** `line_hits` takes the first contradiction from the
     newest active rule (tidy.py:236-241). A newer scoped rule that names a line now wins over an
     older global rule that also contradicts it. "Unscoped behaviour unchanged" holds only when no
     scoped rule names the line; the unscoped test should use a store with no scoped rule.
   Also correct the wording of steps 2 and 3: the hint after `add` is not printed by
   `say-once add`; it is the PostToolUse hook output (`tidy.on_PostToolUse` with a saved payload,
   as tests/test_tidy.py:76-80 and 221-227 do). The audit's "hint line from a CLI run" should come
   from the hook (or `self.hook("PostToolUse", ...)`), not from `add`'s stdout. Note too that the
   `rule()` helper in test_tidy.py:57-63 hard-codes `commands: [], keywords: []`; the new file
   needs its own helper.

3. **"First word of the command" gives a false positive (must change: use every word).** Probe:
   a rule scoped `--command "npm run build"`, text "Use make build, not npm run build", against
   the hand line "Use npm for installs.": `contradicts()` is True (shared words "use", "npm" and
   opposite negation), and the first word "npm" is in the line, so the first-word rule would report
   an installs line against a build rule. With every word required, the same rule correctly names
   "Run npm run build before pushing." and not the installs line (probed). Rule wanted, in tidy's
   own tokens (`tidy.tokens`, so case and punctuation are handled as elsewhere):
   - a scoped **command** names the line when every word of the command prefix is a word of the
     line (any order);
   - a scoped **keyword** names the line when every word of the keyword is a word of the line;
   - a word matches a line word that equals it or equals it plus a trailing "s" (finding 4);
   - a rule scoped only by paths never names a line.
   A rule scoped `--command "npm install"` still names "Use npm for installs." under this rule
   ("npm" and "installs" are both words of the line); requiring the words consecutively would miss
   it, which is why "any order" is proposed.

4. **Plurals: decide now, accept a trailing "s" (change: put the decision in the task).** The
   triage's variant `--keyword install --command pnpm` with "Use pnpm for all installs." is
   reachable only through the plural: with the exact word, `names` is False and tidy prints
   nothing; with "install" matching "installs" the hint is produced (probed:
   `say-once: rule ... may contradict line 3 of CLAUDE.md "Use npm for installs." ...`). The task
   already prefers "more" when a model variant needs it, so the executor would reach the same
   answer; leaving it open only adds a fork. Only the plain "+s" form: no stemming, no "-es"/"-ed".

5. **`contradicts()` finds the pair for most wordings, not all (change: tell the owner one line,
   and keep the no-loosening rule for the live run).** Probe of `contradicts(Text(rule),
   Text("Use npm for installs."))`:
   - True: "Use pnpm, not npm", "Use pnpm, not npm, for installs.", "Use pnpm for all installs.",
     "Use pnpm (not npm) for package installs; ...", "Do not use npm; use pnpm.", "Install
     dependencies with pnpm, not npm.", "npm is no longer used; use pnpm", and the e2e TWO text.
   - False: "Use pnpm install instead of npm install." ("pnpm install"/"npm install" give no named
     tool in group 0 because both are present un-negated; no negation).
   - **"Use pnpm instead of npm for installs." is reported as a "repeat"**, not a contradiction:
     "instead" is a stop word, negation agrees, Jaccard 0.75 makes `same()` "near", and
     `compare_line` returns "repeat" before any scope check. That is a pre-existing defect, out of
     this lane's scope.
   - **Unreachable by design:** a rule scoped only `--command pnpm` (no `install` keyword, no npm)
     never names "Use npm for installs." under the owner's rule; probed: no hint.
   So the unit assertions are reachable (the `--command npm` group and the `--keyword install`
   variant), but the live scoped assertion fails whenever the model scopes only to pnpm or writes
   "instead of". The task should state both as known outcomes: the run is recorded as a failure with
   the rule's text and scope, never made green by loosening. One plain line to the owner before
   dispatch: "With your rule, a pnpm rule scoped only to pnpm, or worded 'pnpm instead of npm', will
   still not flag the npm line, so the live test fails on those runs; fine, or widen?"

6. **The tests can fail on main, but the "unrelated line" test needs a line that would contradict
   (change: pick one).** On main, `report` for `--command npm` "Use pnpm, not npm" with the hand
   line prints `nothing to tidy` (probed; also the earlier critique), so the first group fails on
   main as required. The not-reported tests pass on main by nature; they earn their keep only under
   the mutation. "Run the linter before commits." does not contradict "Use pnpm, not npm" at all
   (`contradicts` False, probed), so dropping condition (a) would leave that test green and prove
   nothing (C-27). Use a line that contradicts the text but names no scoped word, for example
   "Use yarn for the docs site." (yarn vs pnpm, group 0, contradicts True), and for the path-only
   case a contradicting line such as "Use npm for installs in web/." with the rule scoped
   `--path web/**`. The mutation prediction then is: both not-reported tests fail, the reported
   group and the unscoped test stay green.

7. **The owner's points are all covered, and nothing beyond them is built.** Reports only, never
   edits CLAUDE.md (step 2); names-the-command-or-keyword condition (step 1); the hint uses the same
   check (step 2); the three unit groups and the mutation (steps 3-4); then the live test as chosen
   in (a), with the global CLAUDE.md excluded the way test_s8_jobs23.py:59-64 does, both writes
   (settings.local.json and the `.git/info/exclude` line) (step 5). Ownership is limited to
   tidy.py, the e2e test and one new test file. The extra unit test in finding 2 pins an existing
   consequence, it adds no code. Step 5's "`say-once block` has no npm line" repeats the check kept
   at test_s6_tidy.py:82; say it is the same check, as the earlier critique (finding 3) asked.
