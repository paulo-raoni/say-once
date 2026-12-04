# S6 audit: keep the instructions clean

Executor's completion report for `feat/s6-tidy`. A claim, not evidence: read the diff.

## Outcome

Built as specified with revisions 2 and 3: `say-once tidy`, `say-once supersede <old> --by <new>`,
the PostToolUse nudge after a `say-once add`, the one-time Stop ask, the cue tuning and the
SKILL.md lines. Block health and the SessionStart nudge are cut, as revision 2 item 9 says; the
state key `tidied` is not used. Only `tidy_pending` is written, and only a rule id.

One blocker: an existing S1 test fails because `tidy.py` now exists (below). It is outside this
slice's boundary, so I did not touch it.

## Blocker: `test_dispatcher.FailOpen.test_missing_modules_are_skipped`

- `tests/test_dispatcher.py` line 190 asserts `main._load("tidy")` is `None`, which held only
  while no `tidy.py` existed. Every slice that creates a listed module breaks it; `tidy` is the
  first.
- The file is outside the boundary ("Do not edit any other file"), so it stays red: 1 failure in
  the whole suite, in both normal and no-git runs and under Python 3.9.
- Suggested repair for the task author: load a name that is never a module (for example patch
  `main.MODULES` or call `_load("no_such_module")`). That keeps the test's intent and does not
  weaken it.

## Gates

1. Level 1: 196 tests in 9.0 s, 1 failure (the blocker above). Baseline on main was 171 tests in
   7.9 s; `tests/test_tidy.py` alone runs in about 0.95 s (25 tests; three subprocess tests, the
   rest in-process), under the 1.5 s budget.
   - `SAY_ONCE_TEST_NO_GIT=1`: 196 tests, the same 1 failure, 1 skipped (an S1 git test).
2. Python 3.9: `tests/run-py39` ran in docker: 196 tests, the same 1 failure, 3 skipped (S1's
   git/make tests). `ast.parse(feature_version=(3, 9))` passes on `tidy.py` and `remember.py`.
3. `claude plugin validate solution`: passed, with S1's existing warning about files in `bin/`.
4. `./check`: only the README FAIL; secret scan PASS.
5. Secret search over `git diff main...HEAD` (token prefixes, PEM headers, URL credentials,
   bearer values, `name = value` assignments): no secret. The only match is the test line
   `token = gh_token()`, a function call that builds the fake token at runtime.
6. E2E, run once at the end (`SAY_ONCE_E2E=1`, haiku, about 25 s): OK.
   - Rules after session 2: the npm rule ("Use npm for installs, not other package
     managers, ...") is `superseded`; one active rule, "Use pnpm for installs, not npm or other
     package managers, ...".
   - CLAUDE.md on disk: the block holds one line, the pnpm rule, and no npm line.
     `say-once block` agrees. `say-once tidy` afterwards: "nothing to tidy".
   - The hand-written line "Use npm for installs." was gone from CLAUDE.md at the end. The run
     does not show in which session Claude removed it, nor whether it used `supersede` or
     `add --supersedes`; the final answer says "The old npm rule is retired".
   - Cleanup: the sample, its transcript folder and its data folder are gone (checked by path).

## Mutations (each predicted, run, reverted; tree compared to a scratch copy)

- Scrub removed from `Quoter.__call__` (`clean = text`). Predicted: only the attack test fails.
  Result: only `Attack.test_secret_on_a_repeated_claude_md_line` failed. Reverted; `cmp` against
  the saved copy is identical. The attack plants a fake token on two CLAUDE.md lines that
  repeat or contradict a rule, so they are printed by `tidy`, by the PostToolUse hook and by Stop.
- The reset in `on_UserPromptSubmit` removed. Predicted: only `test_one_stop_block_per_turn`
  fails. Result: only it failed. Reverted, identical.

## One Stop block per turn: the mechanism

- Modules run in `MODULES` order, so `remember.on_Stop` has already cleared `pending` when
  `tidy.on_Stop` runs: tidy cannot see whether remember blocked. Instead, `tidy_pending` is set
  only in the PostToolUse of a save, where remember has just cleared `pending`, and
  `tidy.on_UserPromptSubmit` clears `tidy_pending` on every new prompt. Only a prompt sets
  `pending`, so when `tidy_pending` is still set at Stop, remember does not block this turn.
- `stop_hook_active` true: tidy does not block and clears the key.
- At Stop the checks are run again for the saved id; if Claude already settled it (the old
  rule superseded), there is no block.
- Cost: a contradiction left from a turn that ended without a Stop is dropped at the next
  prompt. The PostToolUse hint was already given by then.
- Test: a save with a contradiction, then a strong-cue prompt, then Stop. Only remember's
  `STOP_BLOCK` comes out.

## Disagreements between the task and the code or itself

- **"let's keep it" (revision 2 item 5 vs S1's tests).** The revision lists "it" among the words
  that make "let's keep" weak, and also says every S1 cue test must still pass. S1's
  `test_strong_cues` holds "Let’s keep it" as strong. I kept the S1 test green: "let's keep" is
  weak before "going", "trying", "looking", "it going" and "it up", and strong otherwise.
  This is a judgement call the task author may overrule.
- **Question rule within the list-only boundary.** "A cue inside a question counts as weak" is
  built inside `_WEAK_CUES` and `_STRONG_CUES` only, as the boundary asks: every strong cue gets a
  lookahead that the sentence holding it does not end in "?", and each strong cue is also listed
  plainly as a weak cue. `cue_strength` is unchanged. Its separate path ("always/never" plus
  "because") still counts in a question.
- **`add`'s own overlap message still says "retire it with `say-once forget <id>`".** It is in
  `remember.cmd_add`, outside the boundary. The tidy report, the nudge and SKILL.md point at
  `supersede`. The task author may want that string changed in a later slice.
- **Near-duplicate rule.** Item 1 says "contained in the other's with Jaccard ≥ 0.6";
  revision item 7 says "Jaccard ≥ 0.6". I used Jaccard ≥ 0.6 on the content-word sets, which
  includes every contained pair at that threshold.
- **Contradictions with CLAUDE.md lines are checked against global rules only.** A scoped rule
  does not replace an always-on line. Repeats are checked against every active rule.
- **Fails-only rules.** A rule's `fails` prefixes are read as negated mentions ("not npm test").
  That makes the critique's case ("Use make test" with `--fails "npm test"` against "use npm") a
  contradiction. It is tested on a record built through the store, with no S3 code.
- `supersede` prints the block when either rule is global, or when the old one is in the block
  on disk; otherwise it says CLAUDE.md does not change. It uses `remember._block_report`, a
  private helper, so the printed block matches `add` exactly.

## For the owner to try (level 3)

`scripts/make-sample ~/say-once-sample && ./try-plugin ~/say-once-sample`:
1. "From now on we use npm for installs, because the lockfile is package-lock.json."
2. Restart: "We switched: from now on use pnpm, not npm, because we moved to pnpm-lock.yaml."
   Expect a hint naming `say-once supersede <old> --by <new>`, or a Stop ask if it was missed.
3. Accept the CLAUDE.md edit: one pnpm line, no npm line.
4. `say-once tidy` says "nothing to tidy".

Not seen by me: the interactive run above. Only the `claude -p` e2e was run.

## Revision 4

- `tests/test_dispatcher.py`: `FailOpen.test_missing_modules_are_skipped` now loads
  `no_such_module` instead of `tidy`. The intent, that a missing module is skipped, is unchanged.
  The blocker above is resolved.
- `remember.cmd_add`'s overlap message now reads: "If the new rule replaces one, run `say-once
  supersede <old id> --by <new id>`; if one is simply wrong, `say-once forget <id>`:". Only that
  string changed. No S1 test asserted the old wording, so no test string was updated.
- Gates rerun, all green: whole suite 196 tests OK in 8.9 s; `SAY_ONCE_TEST_NO_GIT=1` OK (1
  skipped); `tests/run-py39` OK in docker (3 skipped); the 3.9 parse passes on `remember.py`;
  `claude plugin validate solution` passes with the existing `bin/` warning; `./check` shows only
  the README FAIL, secret scan PASS. The secret search over `git diff main...HEAD` still finds
  only `token = gh_token()`. The e2e was not rerun, as the revision says.
