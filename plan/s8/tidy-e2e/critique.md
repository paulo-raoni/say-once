# Critique of the "tidy-e2e" task file

Critic: Opus 5.5 (claude-opus-5-5), a fresh context that did not write the task. Read-only on main at
e74ec8a, except this file. One CLI run in a scratch copy of the sample app, since removed.

## Verdict

**Rework.** The scoped-branch assertion the owner chose cannot be reached on today's plugin code.
`say-once tidy` never reports a contradiction between a hand-written CLAUDE.md line and a scoped
rule, by design. Step 1 of the task would therefore always stop the lane as blocked. Since the answer
is already known, the owner should get the question now, before any executor is briefed. The owner
said: "If tidy does not report that contradiction today, tell me before changing tidy." The other
claims hold (findings 3 to 6).

## Findings

1. **The planned assertion cannot be reached (must change: take it to the owner now).**
   `tidy.compare_line` returns `"contradiction"` only when
   `store_mod.is_global(rule) and contradicts(t_rule, t_line)` (solution/lib/say_once/tidy.py:196),
   and `is_global` is false for any rule with a path, command or keyword
   (solution/lib/say_once/store.py:56-58). `report` → `line_hits` → `compare_line`
   (tidy.py:231-245, 286-295) is the only route by which tidy names a hand line, so a scoped pnpm rule
   is never reported against "Use npm for installs.". Nor is it reported as a "repeat": `same()` needs
   the same negation (tidy.py:110), and "use pnpm, not npm" is negated while the hand line is not.
   Checked with the CLI on a scratch copy of tests/fixtures/sample-app, with the hand line appended:
   - npm rule `--command npm`, then pnpm rule `--command npm --supersedes <npm id>`: `say-once tidy`
     printed `nothing to tidy`.
   - Then a pnpm rule `--keyword install --command pnpm` was added: `nothing to tidy`.
   - Then an unscoped pnpm rule was added: tidy reported
     `- line 5 "Use npm for installs." may contradict rule r20261206-5f83b0 "Use pnpm for all installs.": propose removing line 5 of CLAUDE.md; rule r20261206-5f83b0 replaces it (the project's own CLAUDE.md).`
   So the report exists only for the unscoped case, which already takes the marker branch.
   Change wanted: drop step 1 as an executor step, and put one plain line to the owner. The line
   states that tidy does not flag the hand line for a scoped rule, and that the PostToolUse/Stop hint
   does not either (`new_rule_hits`, tidy.py:336-341, uses the same `compare_line`). It asks the owner
   to choose:
   (i) change tidy so a hand line, which is global, is reported against a scoped rule whose scope it
   covers. That is a plugin change in tidy.py, and tidy-e2e then waits for it.
   (ii) a different deterministic check for the scoped case.
   (iii) the triage's option (b).
   Rewrite steps 2 and 5 once the owner answers.

2. **This is a product gap, not only a test gap (worth telling the owner).** With a scoped pnpm
   rule, the project's CLAUDE.md keeps saying "Use npm for installs." and nothing in say-once
   points at it. Neither tidy nor the after-`add` hint nor the Stop hook names it. That matches the
   triage: the model "leaves the hand line ... and asks whether to replace it". The question in
   finding 1 is therefore a product decision, not test plumbing.

3. **Claims about test_s6_tidy.py hold.** The failing assertion is line 86. Everything up to line 82
   (`npm_lines(self.say_once("block")) == []`) is what step 2 keeps. The stderr logging is on lines
   77-78, 89 and 95-97. The scoped branch's "`say-once block` has no npm line" check repeats line 82.
   That is harmless, but the task should say it is the same check, so nobody counts it as new
   coverage.

4. **The global CLAUDE.md exclusion is described correctly.** test_s8_jobs23.py line 9 (docstring)
   and lines 59-64 (setUp) write `.claude/settings.local.json` with
   `claudeMdExcludes: [<config_home>/CLAUDE.md]` and add that file to `.git/info/exclude`. The
   harness passes `--setting-sources project,local` (tests/e2e/_harness.py:138), so the local
   settings file is read. Make step 3 name both writes, the settings file and the `.git/info/exclude`
   line. The second keeps the sample's tree clean, and "the code around them" leaves it implicit.
   test_s6's setUp appends the hand line after `super().setUp()`, so the exclusion code goes beside
   it with no conflict.

5. **The triage is reported faithfully.** Section 1 of plan/s8/e2e-triage.md says the models scope
   with `--command npm`, `--keyword install` or `--command pnpm`, and proposes options (a) and (b).
   One wording drift: the triage's (a) asserts the hand line "is flagged (kept or proposed for
   removal)", meaning by Claude. The owner's words, which the task copies, make it a tidy report.
   The task follows the owner, which is right (O-10), but the owner may have read (a) as the
   triage's weaker form. Mention this when asking finding 1's question.

6. **Loosening.** As written, nothing is loosened in the unscoped branch. In the scoped branch the
   marker and on-disk block checks are replaced by an owner-chosen check, which is not a loosening
   under C-67, because the owner decided it. But if the tidy assertion were dropped or softened to
   reach green (for example "tidy output mentions npm"), that would be a loosening. The rewritten task
   should keep the explicit ban.
