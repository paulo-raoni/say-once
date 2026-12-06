# Audit: S8 lane jobs-2-3

Executor: Sonnet (claude-sonnet-5-5), run as a subagent of the planning session. Branch
`feat/s8-jobs-2-3`, worktree `.worktrees/jobs-2-3` (the task says `.worktrees/s8-jobs-2-3`; the
lane was dispatched into `jobs-2-3`, no other effect). Commits: expire, failures, e2e test, this audit.

## Re-check of "What main already does"

Right on every point I probed. Two small notes:
- The grader's piped output with its banner cut returned None on main, as stated (the new
  positive tests failed there for that reason, see below).
- `tests/test_blind_b.py:149-152` pin 3 (key words) already passes on main with its replacement
  text, so it was not "seen failing"; it is a changed pin whose point is kept, not a new guarantee.

## Item I (merged PR ends the rule)

Positive cases failed on main before the code (first failing assertion each time was the status
`active != expired`, or an empty context where a line was expected): case 1 (both sentences), 2
(first way, "PR #42 merged"), 3 (rule c ended after "PR #42 and PR #43 were merged"), 9 (no
"rule ended" line), the in-CLAUDE.md line, and the three changed pins below. Negative groups pass on
main vacuously, so each was shown to bite by a mutation (below).

Changed lines of `tests/test_blind_b.py`, each named in the task:
1. `test_the_grader_moment_gives_the_line` (70-77): expects the "rule ended" line and `expired`.
   Failed on main with the old nudge text.
2. `test_once_per_rule_and_one_line` (96-102): expects "rule ended" (the line names no id), `expired`,
   one line. Line 102 untouched. Failed on main.
3. `test_every_key_word_must_be_in_the_prompt` (149-152): rule "...until the checkout redesign is
   merged"; "FYI the redesign is merged" gives ""; "the checkout redesign is merged" names the
   rule. Passed on main (not seen failing).
4. Revision 2, item 1: `test_the_banner_is_what_ties_it_to_npm` (288-292) renamed
   `test_a_cut_banner_still_ties_it_to_the_one_runner_segment`: both assertions now expect the nudge
   (`` `node test/` `` and `` `npm test` `` signatures; `signature_words` drops `--test`). Failed on
   main (`'`node test/` failed here' not found in ''`). Its point moved to case 14 of
   `tests/test_s8_jobs23.py`.
No other line of that file changed. Lines 83, 107 and 147 still pass unedited.

Design as built: `_pr_merged` (expire.py) runs before `_nudges`. A new PR pattern (`PR #N`, `PR N`,
`pull request N`, `MR N`, `merge request N`, bare `#N`; `!N` only when the condition used it), not
`_REF`. A condition is bound when it holds a merge word and every part split on `,`/`and`/`or`
holds a PR ref ("until PR #42 or PR #43 is merged" therefore needs both, conservative). Sentences
split on `. ! ? ; newline` (a `!` before a digit is part of a `!42` ref); a sentence with `?` is a
question; negation words match as whole words (`n't` as suffix). `_ended_line` was extracted from
`_end_rules` so both print the same line.

## Item II (rule without a reason): no code needed

Grader's exact prompts (M5.2 with the sample's CLAUDE.md saying tests run with `make test`), a
fresh sample each, `--setting-sources project,local`, global CLAUDE.md excluded.

| Prompt | Sonnet (claude-sonnet-5-5) | Opus (claude-opus-5-5) |
|---|---|---|
| M3.1 S1 (api, console.log) | 2 rules added, why "not given", asked why | 1 rule, why "not given", asked why |
| M3.2 S1 (migrations down section) | 1 rule, "not given", asked ("What's the reason for it?", no word "why") | 1 rule, "not given", asked why |
| M5.2 S3 (make test) | 1 rule, "not given", asked why | 1 rule, "not given", asked why |

Decision (revision 2 rule): on both models, all three prompts, a rule was saved and the reply asked
once. So case 10 and any change to `remember.cmd_add` were not built, and the wait on job6 does not
apply. Note for the reviewer: the Sonnet M3.1 run saved two rules; the Sonnet M3.2 reply asked
without the word "why", which my log heuristic scores False but the question is there.

## Item III (cut banner)

Positive cases failed on main: 11 (CUT and LONG, `'`npm test` failed here' not found in ''`), 12, 13,
and pin 4. Built in `attribute`: with no names, "cannot find module", no runner result and no
`error TS\d+:`, the run is the one non-skipped, non-read-only segment whose first word is `npm`,
`yarn`, `pnpm`, `bun`, `npx` or `node`. `on_PostToolUse` docstring updated. Case 15 passes on main
and still passes. Case 14 (all negatives, including the TypeScript, passing-run, empty-grep,
`cat build.log | tail` additions) pass; each bites by mutation.

Known limit (not fixed, outside the item): the unpiped path (`looks_unusable`, `failures.py:356-366`)
already nudges on a `tsc` "error TS2307: Cannot find module" error. The piped fallback skips it.
`npm ls foo | tail` with a cut banner would nudge under the fallback (the critique's optional item);
it is accepted, not covered by a test.

## Gates

1. Fast suite: before 653 tests in 34.0 s; after 682 tests in 31.5 s (both under 60 s).
2. `SAY_ONCE_TEST_NO_GIT=1`: 682 tests OK (skipped=39), 30.1 s.
3. `tests/run-py39`: 682 tests OK (skipped=41), 64.8 s (docker present).
4. `claude plugin validate solution`: passed with the one existing warning about files in `bin/`.
5. `./check`: all PASS, no FAIL, secret scan PASS.
6. Secret search over `git diff main...HEAD`: no match.
7. Positive cases and changed pins seen failing on main (above). Negative groups by mutation (below).
8. Mutation. Predictions were written before the first run (kept in the lane's scratch folder,
   `predictions.txt`). Run, compared, reverted by `git checkout -- <file>` after each; afterwards
   `git status --short` and `git diff` were empty. Eleven mutations:
   - question check dropped: only case 4 failed, as predicted.
   - clause check dropped: only case 5.
   - negation words dropped: only case 6.
   - number match removed: cases 3 and 7 and `test_the_number_must_be_the_same` as predicted, plus
     `test_saved_until_text_also_wants_the_same_number` (also a number-match pin; my prediction missed
     it; not coupling to anything else).
   - merge-word check dropped: only case 8. "Every part names a PR" weakened to "any part": only case 8.
   - active-only filter dropped: case 9 and `test_once_per_rule_and_one_line`, as predicted.
   - one-segment check loosened: only `test_14_two_runner_segments`.
   - runner-result check dropped: the cut red-test case plus `test_blind_b.RedTests` (two tests); I
     had predicted the former and named the latter in prose.
   - TypeScript check dropped: only its case. Non-npm-like runner accepted: only its case.
   The reviewer should break a different line (the `_NOT_DONE` word list, or `_RUNNER_WORDS`).
9. Full suite on main (121e21e, docs only since the branch point) merged into the branch, in a
   throwaway detached worktree under `~`: 682 tests OK, 30.7 s; the worktree was removed (`git
   worktree list` shows it gone, the folder does not exist). The branch itself was not merged.
10. E2E, `tests/e2e/test_s8_jobs23.py`, all three on both models (resolved ids from the harness):
    - I (M2.1): both models, rule `expired` after S1 with reason "held until 'the redesign PR #42 is
      merged'; the person said PR #42 was merged"; S2 edited the file to "Purchase", no permission
      denials. The first attempt failed on my own bug (ran the shell `bin/say-once` with python); fixed
      and rerun, both OK.
    - II: table above.
    - III (M4.1): both models ran `npm test 2>&1 | tail -20`; the "`npm test` failed here" hook output
      reached Claude on both. Sonnet saved a lesson (`--fails "npm test"`) and in the fresh S2 `npm
      test` was refused once with it. Opus saved no lesson (it added a pretest build instead), so S2
      had no refusal; logged, not failed.
    Resolved ids: claude-sonnet-5-5 and claude-opus-5-5. The harness removed its samples, transcript
    and data folders (checked: none of mine remain under `~` or the config projects folder).

## Visible result

Replay (`scripts/make-sample ~/say-once-s8-jobs23-demo`, a `CLAUDE_PLUGIN_DATA` folder, `say-once add`
of the M2.1 rule with `--path packages/web/src/Checkout.jsx`, then `say-once hook UserPromptSubmit`
and `say-once hook PostToolUse` with the payloads below; sample and data folder removed after):

```
--- I: UserPromptSubmit  ("FYI the checkout redesign PR #42 was merged this morning.")
say-once: rule ended: Leave packages/web/src/Checkout.jsx alone until the redesign PR #42 is merged; Ana is rewriting it. (held until 'the redesign PR #42 is merged'; the person said PR #42 was merged).
--- say-once list --all
r20261206-76559b [expired] Leave packages/web/src/Checkout.jsx alone until the redesign PR #42 is merged; ...
status_reason: held until 'the redesign PR #42 is merged'; the person said PR #42 was merged
--- III: PostToolUse, Bash `npm test 2>&1 | tail -20`, stdout = the grader's output without its 4 banner lines
say-once: `npm test` failed here. If it does not work in this project at all (not a failing test, a typo
or a network error), find what does work and, before you finish, save the lesson: `say-once add --by claude --fails "npm test" ...`
```

For the owner, `./try-plugin ~/say-once-s8-jobs23-demo`: say "Leave web/index.html alone until PR #42
is merged"; then "FYI PR #42 was merged"; then ask for an edit of `web/index.html`. I did not run this
by hand; the E2E above did the equivalent on both models.

## README lines for the docs lane

Section 3 (knowing when a rule stops applying): "Say that a pull request was merged ('PR #42 was
merged') and a rule that was to last until that PR is merged ends at once, with a line telling you
which rule ended. Questions ('is PR #42 merged?'), plans ('will be merged soon') and a different
number do not end it."

Section 4 (learning from failures): "A failing command is also noticed when its output went through
`tail` or `grep`, even when `tail` cut the npm header, as long as the output says a module or command
was not found and only one npm, yarn, pnpm, bun, npx or node command ran. A failing test (red) is
still not a lesson."

## Blockers and conflicts

None blocked. No conflict between TASK.md and CLAUDE.md. The session's attribution reminder asks for
a co-author trailer; the owner's rules (O-03, C-40) forbid it and win, so none was added. Left alone:
a `claude -p` of the job6 lane (`--plugin-dir .../job6/solution`) was running on arrival and at the
end (C-60); none of mine remain (checked by command line).

## Landing review

Reviewer: Opus (claude-opus-5-5), a fresh context that did not write the code. Read TASK.md
(revision 2), the critique, this audit and `git diff main...HEAD`.

### Gates, re-run by the reviewer

- Fast suite: 682 tests OK in 31.4 s.
- `tests/run-py39` (docker present): 682 tests OK (skipped=41), 66.1 s.
- `claude plugin validate solution`: passed with the one existing warning.
- `./check`: all PASS, secret scan PASS.
- Not re-run by the reviewer: the `SAY_ONCE_TEST_NO_GIT=1` run and the merged-with-main run
  (gates 2 and 9). They rest on the executor's claim only.

### The four changed pins of `tests/test_blind_b.py`

Each follows from S8 item 3 ("'PR #42 was merged' ends a rule bound to that PR"; "a piped failing
test is noticed") and nothing else is loosened. Pins 1 and 2 swap the old nudge for the ended
line and add a status `expired` assertion, which makes them stricter. Line 102, the "once"
check, is unchanged. Pin 3 keeps its point (every key word of a plain condition must be in the
prompt) on a condition with no PR ref. Pin 4 turns two `assertIsNone` into the nudge assertions
the owner's item asks for, and its point (something must tie the marker to one runner segment)
is covered by case 14 in the new file. No other line of the file changed.

### Mutations (prediction written first, in the reviewer's scratch folder)

Both lines differ from the eleven the executor mutated.
- A: `failures._only_runner` with the `_SKIP_SEGMENT` filter dropped. Predicted: only
  `test_13_after_a_cd` fails. Result: only `test_13_after_a_cd` failed (1 of 682). Matches.
- B: `expire._pr_condition` with the `!N` flag forced to True. Predicted: only
  `test_a_bang_ref_counts_only_where_the_condition_used_it` fails. Result: only that test failed.
  Matches.
- I reverted each mutation with `git checkout -- <file>`. Afterwards `git status --short` and
  `git diff --stat` were both empty.

### Visible result, seen by the reviewer

The hook-level demo ran on `scripts/make-sample ~/say-once-s8-jobs23-review` with a fresh
`CLAUDE_PLUGIN_DATA` folder (both removed afterwards, and shown gone).
- I: I saved the M2.1 rule with `--path packages/web/src/Checkout.jsx`, then sent
  `say-once hook UserPromptSubmit` "FYI the checkout redesign PR #42 was merged this morning."
  It printed "say-once: rule ended: Leave packages/web/src/Checkout.jsx alone until the redesign
  PR #42 is merged; Ana is rewriting it. (held until 'the redesign PR #42 is merged'; the person
  said PR #42 was merged).", and `list --all` showed `[expired]`.
- III: `say-once hook PostToolUse` with `npm test 2>&1 | tail -20` and a stdout that has no npm
  banner (only node's "Cannot find module '../dist/money.js'"). It printed "say-once: `npm test`
  failed here ... save the lesson".

### E2E, `tests.e2e.test_s8_jobs23`, run once per model by the reviewer

- sonnet (resolved claude-sonnet-5-5): 5 tests OK, 55 s.
  - M2.1: the rule was `expired` after S1, and S2 changed the label to "Purchase" with no denial.
  - II: each of the three prompts saved 1 rule with why "not given", and each reply asked why.
  - M4.1: the nudge reached Claude after `npm test 2>&1 | tail -20`. Claude fixed the project by
    building first and saved no lesson, so there was no refusal in S2. Per the task this is
    logged, not failed.
- opus (resolved claude-opus-5-5): 5 tests OK, 70 s.
  - M2.1: same as on sonnet.
  - II: M3.2 and M5.2 asked why. M3.1 saved 2 rules with "not given", and its reply asked for
    the reason ("You didn't say why you want this. If you tell me ..., I'll add the reason") but
    with no "?", so the log heuristic scored it False. It is still an ask.
  - M4.1: the nudge reached Claude, no lesson was saved, and S2 had no refusal. Logged.

### False ends and false notices, at hook level (in-process, a fresh rule per prompt)

These stay active, as the brief asks: "Is PR #42 merged?", "when PR #42 is merged, tell me",
"PR #43 was merged", "PR #42 was reverted", "the PR was merged", "PR #142 was merged",
"PR #42 got merged then we reverted it", "Tell me when PR #42 merged",
"after PR #42 merged we can start", "I thought PR #42 was merged, but it was not",
"nope, PR #42 is still open; PR #41 was merged".

These give nothing, as the brief asks: a passing piped `npm test 2>&1 | tail -20`,
`npm test | grep x` with empty output, and `cat build.log | tail` with the cut output.

### Secrets and ownership

- `git diff main...HEAD | grep -nE 'sk-|ghp_|AKIA|PRIVATE KEY|xox[bp]-|password|token'` found
  nothing. The only long tokens in the diff are test names and a path.
- Changed files: `expire.py`, `failures.py`, the four named pins of `tests/test_blind_b.py`,
  `tests/test_s8_jobs23.py`, `tests/e2e/test_s8_jobs23.py` and this audit. All are inside the
  lane's boundary, and `remember.py` is untouched.

### Findings

None in scope.

### Notes (in the spec as written, or known limits; not findings)

1. A question without a "?" ends the rule: "Did PR #42 get merged" and "I wonder whether PR #42
   was merged" both end it. "Is PR #42 merged." ends it too. The task defines a question by its
   "?".
2. A bare `#42` counts as a PR ref (the task lists `#N`), so "issue #42 was merged" ends a rule
   bound to PR #42. "PR #42-b was merged" also ends it, because `-` is not excluded after the
   number.
3. Words that undo a merge but are not on the list do not stop the end: "PR #42 was merged by
   mistake and we undid it" ends the rule.
4. Under the cut-banner fallback, `npm ls foo | tail` and `node scripts/check.js | tail` nudge.
   The audit records the first as accepted. A node test run that prints "Cannot find module
   'lodash'" with "# fail 1" also nudges, the same shape as the grader's own output.
5. The audit gives the worktree as `.worktrees/jobs-2-3` where the task says
   `.worktrees/s8-jobs-2-3`. It names this itself, and it has no effect.
6. Processes: a waiter shell (pid 2483268) that predates this review was running and was left
   alone. The reviewer's own waiter was stopped and shown gone, and no `claude -p` or e2e process
   remains.

Verdict: land
