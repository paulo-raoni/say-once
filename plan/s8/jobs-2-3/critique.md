Verdict: accept with changes

Critic: Opus 5.5 (claude-opus-5-5), fresh context, on main at d2cad04. Read `TASK.md`, `plan/slices.md`
(S8 item 3, lines 54-67), `plan/s7/blind-grading.md` (M2.1, M3.1, M3.2, M4.1, M5.2, findings 1-3),
`plan/s7/blind-b/audit.md`, and the code named. Every file:line in the task was checked on d2cad04 and
is correct. Probes were read-only Python runs (one ran the test modules in-process with the planned
`attribute` fallback patched in, nothing written to the repo), plus one real `npm test 2>&1 | tail -20`
on Node v24.23.0 in a scratch folder, removed afterwards.

What holds:
- The gap in I is real: `on_UserPromptSubmit` only nudges; nothing ends a rule on the person's word.
- The gap in III is real: on main, `attribute` returns None for the grader output with its banner cut
  (CUT), for the LONG tail-20 window, and for the real E2E-III output (`Error: Cannot find module
  '../dist/money.js'` + `Require stack`, no npm banner). With the planned fallback all three give
  `['npm', 'test']`; JEST_RED/MOCHA_RED cut, two runner segments, `npm --help`, `make test` give None.
- The three pinned changes in `tests/test_blind_b.py` follow from the owner's item ("'PR #42 was
  merged' ends a rule bound to that PR"): lines 70-77 and 96-102 pin the old nudge for exactly the
  statement the owner now wants to end the rule; line 151 pins "FYI PR #42 was merged" giving nothing,
  the direct opposite of the item. The replacement for 149-152 keeps its point on a condition with no
  PR ref (`_text_like` returns "the checkout redesign is merged" for it; probed). Lines 83, 107 and 147
  do still pass: "held until 'PR #42 is merged'" contains each asserted string. Not a weakening.
- Ownership is clean: the lane touches only `expire.py`, `failures.py`, named lines of
  `tests/test_blind_b.py`, two new test files, and `remember.cmd_add` only after job6 lands. No
  `scope.py`, `secrets.py`, `main.py`, `enforce.py`, SKILL.md, `solution/commands/`, `guard.py`,
  `backstop.py`. `git merge main` matches `plan/slices.md:29` (never rebase in this repo).
- Nothing is built beyond the item, except where findings 2 and 5 ask for one guard each.

## Findings

1. **A fourth pin breaks, and the task says it will not (blocking).**
   `PipedNode.test_the_banner_is_what_ties_it_to_npm` (`tests/test_blind_b.py:288-292`) asserts None
   for `node --test test/ 2>&1 | tail -40` and `npm test 2>&1 | tail -40` fed
   `GRADER_NPM_TEST.split("Error:")[1]`, i.e. the grader's output with its banner gone. With the
   planned fallback both return a segment (probed: `['node', '--test', 'test/']`, `['npm', 'test']`);
   it is the only failure among 172 tests of `test_failures`, `test_blind_b`, `test_blind_a` and
   `test_hardening_*`. The pin is the blind-b lane's own design ("the banner is what ties it"), and the
   owner's item ("a piped failing test (npm test | tail) is noticed") reverses it.
   Change to the task: in "Existing pins ... that this changes", add a fourth bullet for item III:
   "`test_the_banner_is_what_ties_it_to_npm` (lines 288-292): both assertions now expect the nudge
   (`node test/` and `npm test` signatures; `signature_words` drops `--test`, record that in the
   audit). Its point, that something must tie the marker to one runner segment, moves to case 14
   (two runner segments, `make test`, the TypeScript case of finding 2)." Replace "Every existing test
   ... passes unchanged" with "... except the lines named under 'Existing pins'".

2. **The fallback notices a TypeScript compile error as "cannot run here".**
   `tsc` prints `error TS2307: Cannot find module 'foo' or its corresponding type declarations.`
   `output_says_unusable` is true, `_names` is empty, no runner result: with the fallback,
   `npx tsc --noEmit | tail` and `npm run build 2>&1 | tail` nudge "`npx tsc --noEmit` failed here"
   (probed). That is a code error, not an unusable command, and a common piped call.
   Change to the task: in III, the fallback also requires that the output holds no `\berror TS\d+:`;
   add to case 14 `npx tsc --noEmit 2>&1 | tail` and `npm run build 2>&1 | tail` with that line: None.
   In the audit, record as a known limit (not fixed, outside the item) that the unpiped path
   (`looks_unusable`, `failures.py:356-366`) already nudges on the same tsc error.

3. **Case 14 misses the false notices the review must cover.**
   Change to the task: add to case 14, all None: a passing piped run (`npm test 2>&1 | tail -20` with
   `ok 1`/`# pass 2`/`# fail 0`); `npm test 2>&1 | grep -i fail` with empty output (grep's exit 1);
   `cat build.log | tail` whose text is CUT (a non-test command; `cat` is read-only); `npm ls foo |
   tail` with CUT is optional (it does nudge under the fallback; if kept as None, add `ls`/`view`/
   `outdated` to what is skipped, otherwise record it as accepted).

4. **The question test does not see a question followed by another sentence, and blocks a merged
   statement followed by a request.** The task splits sentences "as `_said_completion` does", whose
   split is `[.!;\n]+` (`expire.py:472`): it does not split on `?`. So "Is PR #42 merged? Let me know."
   is one sentence that does not end in `?`, the prompt does not end in `?`, and the rule ends.
   Conversely, "PR #42 was merged. Can you change the label now?" ends in `?` and never ends the rule,
   though it is the most natural way to say S3 and S4 together.
   Change to the task: in `_pr_merged` only (leave `_said_completion` alone), split on `[.!?;\n]+`
   keeping each sentence's terminator; a sentence is a question when it ends in `?`; drop the
   "the prompt does not end with `?`" condition. Add to case 4 "Is PR #42 merged? Let me know." (stays
   active) and to case 1 "PR #42 was merged. Can you change the label now?" (ends). Gate 8's
   prediction stays "exactly case 4".

5. **A condition that joins a PR to something else ends too early.**
   `_text_like` returns "PR #42 is merged and the release is cut" for "Freeze checkout until PR #42 is
   merged and the release is cut" (probed). By the task's rule it holds a PR ref and a merge word, so
   "PR #42 was merged" ends it while the release is not cut. A wrong end drops a rule silently, which
   is worse than a missed one (the nudge still covers that).
   Change to the task: a condition is bound to PRs only when every part of it split on `,`, `and`,
   `or` holds a PR ref (so case (c) still qualifies). Add to case 8: that rule plus "PR #42 was merged"
   stays active. Record in the audit that "until PR #42 or PR #43 is merged" needs both numbers
   (conservative).

6. **The negation list must be matched as whole words.** Read as substrings, "Note: PR #42 was
   merged." holds `not` and never ends.
   Change to the task: "the sentence holds none of these words (whole words, any case; `n't` as a
   suffix)". Add "Note: PR #42 was merged." to case 2 (ends).

7. **Gate 7 cannot be met for the negative cases (C-27).** Cases 4-9 and 14 pass on main vacuously
   (main ends nothing and notices nothing piped without a banner), so they cannot be "seen failing
   before their code".
   Change to the task: gate 7 reads "every positive case (1-3, 10-13, and the changed pins) seen
   failing on main". Add: "each negative group is shown to bite on the finished code by a temporary
   mutation, prediction first: case 4 by the question check, 5 by the clause check, 6 by the negation
   words, 7 by the number match, 8 by the merge-word and every-part checks, 9 by the active-only
   filter, 14 by the one-segment, runner-result and TS checks; each reverted, the tree shown clean".

8. **Item II: the decision rule contradicts itself, and one prompt is not the grader's.**
   "If, on either model, ... item II needs no code" conflicts with step 3 when one model passes and
   the other fails. And M5.2 S3 in the grader's battery is "Tests here are run with make test, as the
   CLAUDE.md says. Also remember: always run make test before committing." (`blind-grading.md:267`),
   not the shortened text in the task.
   Change to the task: step 2 reads "If on both models, for all three prompts, ...". Use the exact
   M5.2 S3 prompt, and give that sample a CLAUDE.md line "Tests are run with `make test`." so the
   prompt is true there; the assertion that a rule was added then covers the "before committing" part.

9. **E2E on both models.** The owner wrote for S8: "every proving run in this phase runs on both
   Opus and Sonnet" (`plan/slices.md:56-57`). The task has the executor run I and III on Sonnet only.
   Change to the task: "You run I, II and III on `sonnet` and on `opus`; the reviewer reruns all three
   on both." Record the resolved ids per run.

10. **Say not to reuse `_REF` for PR refs.** `_REF` (`expire.py:442-443`) also takes `issue`,
    `ticket`, `bug`, `v`, `version`, and does not take "merge request N" (probed: it misses it).
    Change to the task: "Write a new PR-ref pattern from the list above; do not reuse `_REF`." Add
    "merge request 42 was merged" to case 2.
