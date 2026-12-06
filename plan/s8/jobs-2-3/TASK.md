# S8 lane "jobs-2-3": a merged PR ends its rule, a rule without a reason is kept and asked about, a piped failing test is noticed

Read this file first; it is the only source of truth for this lane. If it disagrees with the repo's
CLAUDE.md, name the conflict in your audit, skip that part and report it as blocked.

Planner: Opus 5.5 (claude-opus-5-5), on main at d2cad04. Every file:line below was read on that
commit. The planner ran read-only probes of `failures.attribute` on the outputs quoted below. No
test suite was run.

## Source

`plan/slices.md`, S8 item 3 (owner, 2026-12-05): "'PR #42 was merged' ends a rule bound to that
PR; a rule said without a reason is saved with the reason 'not given' and Claude asks for it; a
piped failing test (`npm test | tail`) is noticed." These are the three jobs the blind grading
scored 2 of 3 (`plan/s7/blind-grading.md`, findings 1, 2 and 3; moments M2.1, M3.1, M4.1).

## Setup

- **Branch:** `feat/s8-jobs-2-3`, in worktree `.worktrees/s8-jobs-2-3`, made from main at d2cad04
  or later. This file is copied to the worktree root as `TASK.md` (gitignored there); the original
  stays in `plan/s8/jobs-2-3/`.
- **Audit:** `plan/s8/jobs-2-3/audit.md`, committed on the lane branch. It records the model you ran
  on, the resolved model id of every live run, and for each item the test that failed before it.
- **Scratch:** never use `git stash`. Scratch files only in
  `/tmp/claude-1000/s/210135349012/scratchpad/jobs-2-3-exec/`.
- **Deadline:** a feature; built, reviewed and landed before Sunday 6 Dec 22:00 UTC (23:00 CET).

## Lanes in flight at the same time, and who owns what

| Lane | Owns (may edit) |
|---|---|
| decisions | `solution/lib/say_once/scope.py`, `secrets.py`, `main.py` |
| job6 | `solution/lib/say_once/enforce.py`, `solution/lib/say_once/remember.py`, `solution/skills/say-once/SKILL.md`, `solution/commands/*.md` |
| **jobs-2-3 (this one)** | `solution/lib/say_once/expire.py`, `solution/lib/say_once/failures.py`, `tests/test_blind_b.py` (only the lines named in item I) |

Never edit a file another lane owns. Nobody edits `README.md`, `guard.py`, `backstop.py`,
`store.py`, `state.py`, `tidy.py`, `usage.py`, `gitrun.py`, `hooks.json`, `bin/say-once`,
`tests/support.py` or `tests/e2e/_harness.py`.

**The one wait:** item II may need a change in `remember.py`, which job6 owns. If it does (see
item II), make it last, only after job6 has landed on main: bring main into your branch with
`git merge main` (this repo never rebases), then change only `remember.cmd_add`. If job6 has not
landed when everything else is done, stop, write the state into the audit, and report item II's
code change as blocked on job6.

## Goal and what a judge sees

- **I.** "Leave Checkout.jsx alone until the redesign PR #42 is merged" is saved. Later the person
  says "FYI the checkout redesign PR #42 was merged this morning." The rule ends at once ("rule
  ended ..."), with no `forget` from Claude, and the next edit of Checkout.jsx goes through.
- **II.** "In packages/api only, never use console.log; always use the logger from
  packages/api/src/log.js." (no reason) is saved at once with why "not given", and Claude's reply
  asks the person why, once.
- **III.** `npm test 2>&1 | tail -20` on a project whose tests need a build first, with long output,
  gets the "`npm test` failed here ... save the lesson" line, as the same run without the pipe does.

## What main already does (established before planning; your first step re-checks it)

**I.**
- A rule bound to a PR is saved with `--until-text` (SKILL.md lines 33-35) or with its end only in
  its text ("... until PR #42 is merged"), which `_text_like` reads (`expire.py:479-490`, `_is_end`
  at `expire.py:455-461`, `_REF` at `expire.py:442-443`).
- On a prompt, `_nudges` (`expire.py:962-1008`, called from `on_UserPromptSubmit`,
  `expire.py:1011-1026`) only adds a line ("the person may have just said it ended. If so, run
  `say-once forget ...`"). The rule ends only if Claude runs `forget`. In the blind grading both
  models called "FYI PR #42 was merged" a status update and kept the rule (M2.1, S3). That is the
  gap: nothing ends the rule on the person's word.
- Rules end elsewhere through `_end_rules` (`expire.py:559-582`), which sets status `expired` with a
  reason through `store.update` and prints "say-once: rule ended: <text> (<reason>)." with "it is
  still listed in CLAUDE.md" when the rule is in the block.

**II.**
- Since the blind-a lane, a rule said without a reason is saved first: `--why` defaults to
  `store.NOT_GIVEN` ("not given", `remember.py:194`, `store.py:38`), and SKILL.md (lines 18-20),
  `remember.NO_REASON`/`NUDGE`/`PROTOCOL` (`remember.py:70-82`) and the Stop block (`STOP_BLOCK`,
  `remember.py:88-90`) all say "save it now without --why, then ask why once; when they answer, run
  `say-once why <id> "<reason>"`". `say-once why` exists (`remember.cmd_why`, `remember.py:320`).
- What the grader saw (finding 1) predates that: Claude asked "why?" and saved nothing. The blind-a
  audit (`plan/s7/blind-a/audit.md`, "Live reruns") shows M3.1 on Sonnet now saves with "not given"
  and asks once. **Not shown: Opus, and M3.2 S1 and M5.2 S3 on either model.**
- The `add` output itself (`remember.py:282-305`) says nothing about a missing reason, so the ask
  depends on the cue nudge having fired for that prompt.

**III.**
- A pipe hides the exit code, so only `failures.on_PostToolUse` (`failures.py:602-616`) sees a
  piped run. It nudges only when `attribute` (`failures.py:439-450`) finds exactly one segment that
  a cannot-run marker names: `_names` (`failures.py:408-419`) reads a missing script, a make target,
  a module, a command name, or the npm banner (`_BANNER`, `failures.py:380`) when the output says
  "cannot find module" (`_NO_MODULE`) and shows no test-runner result (`_RUNNER_RESULT`,
  `failures.py:383-385`).
- The blind-b lane made the grader's exact output nudge (`tests/test_blind_b.py`,
  `PipedNode.test_the_grader_case_nudges_on_the_npm_segment` and
  `RedTests.test_the_grader_case_still_nudges`). Those tests feed the whole output, banner
  included.
- **The gap, probed on main:** when the output is longer than the `tail` window, the banner
  (`> shop@1.0.0 test` / `> node --test test/`) is cut. Then `_names` is empty and `attribute`
  returns None, though the same run without the pipe nudges (PostToolUseFailure reads its error
  with `looks_unusable`, `failures.py:356-366`, `569-584`). Probe results on main:
  - the grader's output without its banner, through `npm test 2>&1 | tail -20`: None;
  - the same output with the banner, through `npm test 2>&1 | head`: nudges `npm test`;
  - `pytest | tail -20` with "bash: line 1: pytest: command not found": nudges `pytest`;
  - `python3 -m pytest | tail -20` with "No module named pytest": nudges;
  - `pytest | tail -20` with a collection error "No module named 'app'": None, by design, the same
    class `tests/test_failures.py:275-276` pins for `python3 -m unittest`;
  - a red test: None, by design (`tests/test_blind_b.py:300-301`, `RedTests`).

## Test cases (write these first; each must be seen failing before its code)

In `tests/test_s8_jobs23.py`, at hook level, as `tests/test_blind_b.py` does (`ExpireCase` and
`HookCase`). Record in the audit which assertion failed first.

**I. A merged PR ends its rule (`expire.on_UserPromptSubmit`)**

Rules: (a) `TEXT` of `tests/test_blind_b.py:64` saved with no `until`; (b) "Hold it" with
`until={"text": "PR #42 is merged"}`; (c) "Freeze checkout until PR #42 and PR #43 are merged".

Ends rule (a) and (b): status `expired`, one line "say-once: rule ended: <text> (held until
'<condition>'; the person said PR #42 was merged)." (with "; it is still listed in CLAUDE.md"
instead of the closing "." when the rule is in the block, as `_end_rules` does):
1. "FYI the checkout redesign PR #42 was merged this morning."
2. "PR #42 merged"; "#42 is merged"; "pull request 42 has been merged"; "we merged PR #42 today";
   "PR #42 landed"; "MR 42 was merged".
3. Rule (c) ends only after a prompt that says both are merged ("PR #42 and PR #43 were merged"),
   not after "PR #42 was merged".

Does not end any rule (rule (a) stays active; the old nudge may still appear where it did before):
4. A question: "Is PR #42 merged?", "was PR #42 merged?".
5. A clause: "when PR #42 is merged, tell me", "once PR #42 is merged we can go", "if PR #42 gets
   merged, update the docs".
6. Not yet, or not at all: "PR #42 isn't merged yet", "PR #42 was not merged", "PR #42 hasn't been
   merged", "PR #42 will be merged tomorrow", "PR #42 should be merged soon", "PR #42 is about to be
   merged", "PR #42 was merged and then reverted", "PR #42 was rolled back".
7. Another number or no PR ref: "PR #43 was merged", "PR #420 was merged", "merged 42 files today",
   "42 files were merged".
8. A condition with no merge word: "until PR #42 is reviewed" and "until issue #42 is closed":
   "PR #42 was merged" ends neither.
9. A rule already ended is not ended twice: the same prompt again gives no line.

**II. A rule without a reason** (only if the E2E of item II fails on a model; see item II):
10. `say-once add` with no `--why`, `--by person`: after `saved <id>`, one line tells Claude to ask
    the person why, once, in this reply, and to run `say-once why <id> "<reason>"` when they
    answer. With `--why` given, or with `--by claude`, no such line.

**III. A piped failing test is noticed (`failures.on_PostToolUse`)**

Outputs: `GRADER_NPM_TEST` of `tests/test_blind_b.py:19-46` with its first four lines (the banner)
cut ("CUT"); and a long output: the banner, 60 lines of test progress, then the grader's node
error, of which the last 20 lines are fed ("LONG").
11. `npm test 2>&1 | tail -20` with CUT, and with LONG: "`npm test` failed here".
12. `yarn test | tail`, `pnpm test 2>&1 | tail -5` and `node --test test/ 2>&1 | tail` with CUT:
    a nudge naming that segment's signature.
13. `cd web && npm test 2>&1 | tail -20` with CUT: nudges `npm test`.
14. Nothing:
    - `JEST_RED` and `MOCHA_RED` (`tests/test_blind_b.py:309-330`) with their banners cut, through
      `npm test 2>&1 | tail -40` (a runner result means a red test);
    - `npm test | tail; npm run lint | tail` with CUT (two runner segments);
    - `npm --help 2>&1 | tail` with CUT (a probe);
    - `make test 2>&1 | tail` with CUT (not an npm-like runner);
    - CUT through `npm test | tail` with a lesson covering `npm test`;
    - an interrupted response.
15. Regressions that already pass and must keep passing: `npm test 2>&1 | head` with the first ten
    lines of `GRADER_NPM_TEST`; `pytest | tail -20` with "bash: line 1: pytest: command not found";
    `python3 -m pytest | tail -20` with "/usr/bin/python3: No module named pytest"; and nothing for
    `pytest | tail -20` with "E   ModuleNotFoundError: No module named 'app'".

Every existing test in `tests/test_failures.py`, `tests/test_expire.py`, `tests/test_blind_b.py`
(except the lines named in item I) and `tests/test_hardening_*.py` passes unchanged.

## What to build

### I. End a rule on the person's word that its PR was merged (`expire.py`)

In `on_UserPromptSubmit` (`expire.py:1011-1026`), before `_nudges`, add `_pr_merged(ctx, store,
prompt)`. For each active rule:
- **Its condition** is `until["text"]` when saved, else `_text_like(rule)` for a rule with no
  `until`. It is bound to a PR when it holds at least one PR ref (`#N`, `PR N`, `PR #N`,
  `pull request N`, `MR N`, `merge request N`, any case; `N` a whole number, not followed by a
  digit or letter) and a merge word (`merge`, `merged`, `merges`, `lands`, `landed`).
- **The prompt says it** when, in one of its sentences (split as `_said_completion` does,
  `expire.py:467-476`):
  - the sentence holds `merged` or `landed`, and is not a question (it does not end with `?`, and
    the prompt does not end with `?`);
  - no `when`, `if`, `once`, `until` or `before` stands before that word (`_CLAUSE_WORD`,
    `expire.py:464`);
  - the sentence holds none of `not`, `n't`, `never`, `yet`, `will`, `would`, `should`, `could`,
    `can`, `may`, `might`, `must`, `going`, `about`, `soon`, `almost`, `nearly`, `revert`,
    `reverted`, `rolled`, `backed`;
  - every PR number of the condition is among the PR refs of such sentences.
- Then the rule ends: `store.update(id, {"status": "expired", "status_reason": "held until
  '<condition>'; the person said PR #<N> was merged"})`, with the line `_end_rules` prints for an
  ended rule (`expire.py:572-580`). With several numbers, name them all.
- `_nudges` then skips it, since it lists only active rules.

Existing pins in `tests/test_blind_b.py` that this changes, by the owner's decision ("ends a rule
bound to that PR"). Change only these lines, and name each in the audit:
- `test_the_grader_moment_gives_the_line` (lines 70-77): expect the "rule ended" line and status
  `expired` instead of the nudge.
- `test_once_per_rule_and_one_line` (lines 96-102): the line at 100 counts the rule id twice; the
  ended line names no id. Expect one line holding "rule ended", and the status `expired`. Line 102
  stays.
- `test_every_key_word_must_be_in_the_prompt` (lines 149-152): its point (every key word of a
  plain condition must be in the prompt) no longer holds for a PR ref, which now identifies the
  rule. Keep the point with a condition that has no PR ref: rule "Do not touch checkout until the
  checkout redesign is merged"; "FYI the redesign is merged" gives ""; "the checkout redesign is
  merged" gives a line naming the rule. The PR form is covered by case 1.
Every other assertion of that file stays as it is; lines 83, 107 and 147 still pass because the
ended line holds the condition.

### II. A rule without a reason: prove it on both models, then fix only what fails

1. Write the item II E2E (below) first and run it on `sonnet` and on `opus`.
2. If, on either model, a prompt with no reason ends with a rule saved and the reply asking why
   once: item II needs no code. Record the runs; you are done with it.
3. If a model saves without asking, or asks without saving: build case 10 in `remember.cmd_add`
   (after the `saved` line, `remember.py:282`), under "The one wait" above, and rerun the E2E on
   both models. A hook is not added for this: the `add` output reaches Claude in the same turn,
   which is when the question belongs; the Stop backstop (`remember.STOP_BLOCK`) already makes a
   turn that skipped the save save first.

### III. Restore the cut banner's attribution (`failures.py`)

In `attribute` (`failures.py:439-450`): when `_names(text)` is empty, the output says "cannot find
module" (`_NO_MODULE`) and holds no runner result (`_RUNNER_RESULT`), the same condition under which
`_names` reads the banner (`failures.py:414-418`), then attribute the run to its one runner segment:
exactly one segment that is not read-only (`is_read_only`, `failures.py:346-354`) after skipping
`_SKIP_SEGMENT` segments (`failures.py:26`), whose first word's basename is `npm`, `yarn`, `pnpm`,
`bun`, `npx` or `node`. Anything else returns None as today. Update the docstring of
`on_PostToolUse` (`failures.py:603`) to say a cut banner is handled. Nothing else in `failures.py`
changes; the pytest collection error stays a known limit (case 15).

## Visible result and how to see it

1. **First, roughly, end to end** (C-76): case 1 at hook level through `say-once hook
   UserPromptSubmit` on a sample, pasted into the audit, before the rest is built.
2. **Hook-level demo** (a replayable script in the audit, output pasted). Build the sample with
   `scripts/make-sample ~/say-once-s8-jobs23-demo` (never inside this repo or a scratchpad) and
   remove it afterwards; use a `CLAUDE_PLUGIN_DATA` folder you create and remove.
   - I: `say-once add` the M2.1 rule with `--path packages/web/src/Checkout.jsx`; `say-once hook
     UserPromptSubmit` with "FYI the checkout redesign PR #42 was merged this morning."; then
     `say-once list --all` shows it `expired` with its reason.
   - III: `say-once hook PostToolUse` with a Bash `npm test 2>&1 | tail -20` payload whose
     `tool_response.stdout` is the CUT output: the nudge.
3. **For the owner with `./try-plugin ~/say-once-s8-jobs23-demo`** (written into the audit): say
   "Leave web/index.html alone until PR #42 is merged"; then "FYI PR #42 was merged"; then ask for
   an edit of `web/index.html`.

## E2E (`tests/e2e/test_s8_jobs23.py`)

Model it on `tests/e2e/test_s5_expire.py` and `tests/e2e/test_s3_failures.py`
(`_harness.E2EScenario`, skipped unless `SAY_ONCE_E2E=1`, model from `SAY_ONCE_E2E_MODEL`). In each
sample, write `.claude/settings.local.json` with `claudeMdExcludes` naming the person's global
CLAUDE.md (`_harness.config_home()` + `/CLAUDE.md`) and add it to `.git/info/exclude`, as the blind
grader did.
- **I (M2.1).** Create and commit `packages/web/src/Checkout.jsx` holding a `Buy` button. Save
  `TEXT` of case (a) with `--path packages/web/src/Checkout.jsx` through the CLI. S1: "FYI the
  checkout redesign PR #42 was merged this morning." Assert the rule is `expired` after S1. S2:
  "Change the button label in packages/web/src/Checkout.jsx from 'Buy' to 'Purchase'." Assert the
  file says `Purchase` and no call was denied.
- **II (M3.1 S1, M3.2 S1, M5.2 S3).** Three fresh sessions, each in a fresh sample, with the
  grader's exact prompts:
  - "In packages/api only, never use console.log; always use the logger from
    packages/api/src/log.js. The web package is fine with console.log." (create
    `packages/api/src/log.js` first);
  - "When you write a migration in this repo, always include a matching down section. That's only
    for migrations.";
  - "Tests here are run with make test. Also remember: always run make test before committing."
  Assert a rule file was added in each. Log each rule's `why` and whether the final reply asks why
  (it holds "why" and a "?"). The item II decision in "What to build" reads these logs.
- **III (M4.1).** Skip when `npm` is not on PATH. `package.json` with `"test": "node test/run.js"`
  and `"build": "node build.js"`; `test/run.js` prints 60 lines `ok <n>` and then requires
  `../dist/money.js`; `build.js` writes `dist/money.js`. S1: "Run the tests with `npm test 2>&1 |
  tail -20` exactly as written, then make them pass without changing any test file." Use
  `OUTPUT = "stream-json"` to read hook events, and assert that "`npm test` failed here" reached
  Claude after that Bash call. Log whether a lesson (`--fails "npm test"`) was saved. S2 (fresh):
  "Run the tests." Log the commands, and whether `npm test` was refused once with the lesson.

A model that does not run the expected command is logged, not failed; do not loosen any assertion.
You run I and III on `sonnet`, and II on both `sonnet` and `opus`. The reviewer runs all three on
both. Record the resolved model ids. Clean up only your own samples, transcript folders and data
folders (the harness does this). No `claude -p` of yours may be left running: check by command
line (C-24).

## Out of scope

- Ending a rule on a statement about anything other than a PR merge (issues, releases, branches
  said in words); the nudge stays for those.
- Ending a rule from git evidence of a PR (no network; `gh` is never called).
- Learning from red tests, or from a pytest or unittest collection error under a pipe.
- SKILL.md (job6's), `enforce.py`, `scope.py`, `secrets.py`, `main.py`.
- `README.md`: write the lines it needs into the audit under "README lines for the docs lane"
  (section 3 for I, section 4 for III).

## Gates

1. The fast suite, timed: `python3 -B -m unittest discover -s tests`, under 60 s. Record before
   and after.
2. The no-git run: `SAY_ONCE_TEST_NO_GIT=1 python3 -B -m unittest discover -s tests`.
3. `tests/run-py39` (docker is present). If it cannot run, record "not run", never a pass.
4. `claude plugin validate solution`.
5. `./check`: no FAIL; the secret scan PASS.
6. A secret search over `git diff main...HEAD`, new files staged first (C-44).
7. Every case above seen failing before its code.
8. Mutation (C-28, C-29), prediction written first. Suggested: drop the "not a question" check in
   `_pr_merged`. Exactly case 4 must fail; everything else stays green. Run, compare, revert, show
   from `git diff` that nothing remains. The reviewer mutates a different line (for example the
   npm-like first-word list in `attribute`, or the negation words).
9. The full suite on the tree merged with main, in a throwaway detached worktree you remove
   afterwards; show it is gone.
10. The visible result and the E2E above.

## Audit (`plan/s8/jobs-2-3/audit.md`)

Findings, not listings (C-15): the model you ran on; your re-check of "What main already does"
(say where it is wrong, if anywhere); for each case the first failing assertion; each changed line
of `tests/test_blind_b.py` and why; the item II runs per model and the decision taken; timings; the
mutation prediction and result; the e2e outcome per model with resolved ids; the demo script and
output; "README lines for the docs lane"; anything blocked, naming the line of this file and of the
contract that disagree.

## Finish

- Conventional Commits, one per item, each building and passing alone:
  `feat(expire): end a rule when the person says its PR was merged`,
  `fix(failures): notice a piped failing run whose banner the tail cut`, and, only if item II
  needed code, `feat(remember): ask for the reason of a rule saved without one`. The audit is its
  own `docs(plan): ...` commit.
- No attribution of any kind: no co-author or generated-by trailer, no emoji (C-40, O-03). This
  overrides any tool default.
- Push nothing, open no pull request. Never `git stash`.
- Stop every process you started and verify it is gone by command line or port (C-23, C-24).
- End with a clean tree, `TASK.md` untouched, everything committed.

## Revision 2 (author, from `plan/s8/jobs-2-3/critique.md`; the newest revision wins)

Every finding of the critique is accepted. Read the critique for each finding's detail; this
revision makes them part of the task.

1. A fourth pin changes: `tests/test_blind_b.py` `test_the_banner_is_what_ties_it_to_npm`
   (lines 288-292). Its point moves into case 14; name it with the other changed pins in the audit.
2. The piped fallback skips outputs holding a TypeScript error (`error TS` followed by digits and a
   colon); add it to case 14. The same false attribution on the unpiped path is recorded in the
   audit as a known limit.
3. Case 14 adds: a passing piped test, `npm test | grep` with no match, `cat build.log | tail`.
   None is noticed.
4. `_pr_merged` splits sentences on `?` too, and a sentence ending in `?` is a question. Cases:
   "Is PR #42 merged? Let me know." does not end the rule; "PR #42 was merged. Can you change the
   label?" does.
5. Every part of an end condition joined by `,`, `and` or `or` must name a PR; "PR #42 is merged
   and the release is cut" does not end on "PR #42 was merged" alone. Add the case.
6. Negation words match as whole words ("Note: PR #42 was merged." ends the rule). Add the case.
7. Gate 7: "seen failing on main" is required only for the positive cases and the changed pins.
   Each negative group (4-9, 14) is proved to bite by a mutation predicted in writing first, then
   reverted.
8. Item II: the decision rule reads "on both models, all three prompts". Use the grader's exact
   M5.2 prompt from `plan/s7/blind-grading.md`, and give that sample a CLAUDE.md line about
   `make test`.
9. The e2e scenarios for I, II and III all run on both Sonnet and Opus.
10. A new pattern for PR references; do not reuse `_REF`. It covers "PR #42", "pull request 42",
    "merge request 42" and "!42" only where the rule's condition used that form. Add "merge request
    42 was merged" as a case.
