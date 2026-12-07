# Critique of plan/s8/8b-round2/TASK.md

Critic: Opus 5.5 (claude-opus-5-5), a fresh context that did not write the task. Main at 97ffd23.
Cherry-pick tried in a scratch worktree (detached at main), probed with `scope.recommends` directly,
then the worktree was removed (`git worktree list` shows only main and `.worktrees/worklog`).

**Verdict: accept with changes.** The history claims hold and the code applies cleanly; the
conflict is in a plan file the task does not mention, the cherry-pick touches a test file outside
the Owns line, change 2 rests partly on a false premise, and the live gate does not exercise the
slice.

## Findings

1. **The cherry-pick conflicts, but not where the task says.** Evidence: `git cherry-pick 63e444f
   3d58d58` on main: 63e444f applies cleanly; 3d58d58 stops with `UU plan/s8/learn-import/audit.md`
   (main already carries that audit plus the re-review; the commit's version lacks the re-review).
   `scope.py` and the tests merge without conflict; `relpath_of` (line 152) is untouched. After
   taking main's side of the audit, `test_s8_*` (428 tests) and `test_scope` (46) pass.
   Change wanted: replace the `relpath_of` hint with "3d58d58 conflicts only in
   `plan/s8/learn-import/audit.md`: keep main's version (`git checkout --ours`); the lane does not
   edit that file (C-05)". Then the lane writes no planner document.

2. **The cherry-pick writes a file outside the Owns line.** Evidence: 63e444f changes
   `tests/test_s8_learn_import.py` (+19: a `RecommendedFirstUse` class with a forbid-polarity test).
   Owns names only `scope.py` and `tests/test_s8_decisions.py` plus one new test file. Neither
   parallel lane owns it, so this is not a disjointness problem, only an unlisted file.
   Change wanted: add `tests/test_s8_learn_import.py` (the `RecommendedFirstUse` class only) to Owns.

3. **Change 2's list is partly already there.** Evidence: `unless` is in `_BEFORE_BAN` and
   `_AFTER_BAN` (scope.py lines 336, 340) and in 3d58d58's extra set; `approval` is in both ban
   sets; `approve` is in 3d58d58's `_CONDITION_WORDS`. `recommends("Use \`npm publish\` unless it
   is Friday", ...)` is already False after the cherry-pick. The new words are `provided`,
   `pending`, `okay` (and `okays`, since `_WORD` tokenizes whole words).
   Change wanted: name only the new words, and pin an "unless" text as a regression row, not as new
   work.

4. **"As long as" is not a word, and the code only matches words.** Evidence:
   `_plain_recommendation` checks single tokens from `_words_of` against a set. Adding `as` or
   `long` would refuse "Use `npm test` as the runner"-type rules. The task says "where a word is
   enough", which excludes it, but then lists it.
   Change wanted: either drop "as long as" to the known limits, or say explicitly that it is one
   phrase check (`as long as` in the lowered text) and pin both the refusal and a plain text using
   "as" that stays allowed. Smallest: drop it (nothing beyond the exit).

5. **"A condition in a second sentence stays a known limit" is not true of this code.** Evidence:
   `_plain_recommendation` scans the whole text, sentences included; row 28 "Get approval first.
   Then run `npm publish`." already refuses. The re-review's second-sentence example "Run `git
   push`. Ana has to okay it." passes today only because `okay` is missing; once change 2 adds
   `okay` it refuses. So the pinned "known limit" example, as the task frames it, would not exist.
   The real limit is the word list's open end (e.g. "Use `npm publish` – Ana decides", still True).
   Change wanted: reword the known limit as "a condition word outside the list, in any sentence",
   with "Use `npm publish` – Ana decides" (or similar) pinned as allowed with the known-limit
   comment, and pin "Run `git push`. Ana has to okay it." as must-refuse.

6. **Finding 2's fix is correct and sufficient for the three texts.** Evidence: after the
   cherry-pick all three re-review texts return True (allowed); the cut `[^.;!?]*` swallows ", and
   only after approval". With the cut stopping at a comma, "only" / "approval" remain in `kept` and
   are in `_CONDITION_WORDS`. The grading case "Run them with `npm test`, not Jest" and "Use `npm
   publish`" return True and keep no condition word, so they stay allowed. No change wanted; noted
   so the executor need not re-derive it.

7. **Change 3 does not name the line to mutate.** Evidence: `recommends` has several checks that
   refuse "Never run `npm publish`" (the negation word earlier in the sentence, the nearest-positive
   word, and at equal length `_CONDITION_WORDS` again, since `never` is in `_AFTER_BAN`). Flipping
   one may leave the forbid test green through another, which the prediction must foresee. Forbid
   tests also partly exist (63e444f's `test_a_forbidden_command_equal_to_the_prefix_still_refuses`,
   rows 24 to 35).
   Change wanted: name the polarity check to flip (e.g. the negation-earlier-in-sentence test in
   `recommends`), and add one forbid text that only that check refuses at greater-than-prefix
   length, so the mutation has a single expected failure.

8. **The live gate does not exercise the slice.** Evidence: `tests/e2e/test_s2_scope.py` has one
   test, `test_rule_reaches_api_work_only`, about an `api/` path scope; it never runs a recommended
   command. It spends usage and proves nothing about first use.
   Change wanted: replace it with the visible result (C-76): in a scratch project, save "Run them
   with `npm test`, not Jest" and "Use `npm publish`, not `yarn publish`, and only after approval"
   with `--command`, run `solution/bin/say-once hook PreToolUse` for each command, and record allow
   vs deny in the audit (as the re-review did). If a live run is still wanted, name one that
   touches this path; none of `tests/e2e/` does directly (`test_s8_jobs23` refuses a lesson, not a
   recommendation).

9. **Two gates need their exact command.** Evidence: "The suite (timed, 60 s)" has no command; the
   learn-import task wrote `python3 -B -m unittest discover -s tests` (under 60 s), and the
   re-review measured 55 s, little margin. "`git merge-tree`" names no refs.
   Change wanted: write `time python3 -B -m unittest discover -s tests` with `CLAUDE_PLUGIN_DATA`
   in a scratch dir, and `git merge-tree --write-tree main HEAD` (no conflict markers). The other
   gates run: `tests/run-py39` exists and docker is up here; `./check` exists.

10. **File-disjointness with the parallel lanes holds.** Evidence: failopen owns `hooks.json`,
    `tests/test_packaging.py` (one assertion), one new test file, one ADR and its index line,
    `plan/look.md`; redact-middle owns `secrets.py`, `store.py`, `tests/support.py`, new test files.
    None names `scope.py`, `test_s8_decisions.py` or `test_s8_learn_import.py`. The only overlap
    risk is unnamed new test files; this lane's is optional.
    Change wanted: if a new test file is made, give it a fixed name (`tests/test_s8_8b.py`) so the
    lanes cannot pick the same one.

11. **Scope is otherwise not over-built.** The three changes map to the owner's two rulings and
    the re-review's finding 2; README is excluded. No change wanted.
