# Audit: blind-a

Model I ran on: Sonnet 5.5 (`claude-sonnet-5-5`). Live runs: `claude-sonnet-5-5` (reported in `modelUsage`)
for every session, flags as `try-plugin`, `--model sonnet`, global CLAUDE.md excluded through
`claudeMdExcludes`.

## What changed

- `remember.py`, SKILL.md:
  - One wording, `NO_REASON`, in `NUDGE`, `PROTOCOL` and SKILL.md: save now without `--why`, ask why
    once, then `say-once why <id> "<reason>"`. A test pins the three to the same text.
  - New `say-once why <id> "<reason>"`: sets `why` through `store.update` (scrubbed), keeps the scope,
    prints the block report for a global rule, counts as a save.
  - `_block_report`: with no markers and an empty block it now says "No rule belongs in the CLAUDE.md
    block; nothing to apply." `block_matches` is unchanged (`store.py` is not mine).
  - SKILL.md: project-wide conventions saved without scope, a contradicted hand-written CLAUDE.md line
    is replaced, `--until-text` for a PR number or any non-branch end condition, never ask for a
    branch name, a strike line.
- Cues. Why the backstop never fired (finding 1): only strong cues set `pending`, and `always`/`never`
  was strong only together with `because`, so every grader prompt without a reason was weak. Also
  `leave ... alone` stopped at the dot in `Checkout.jsx`. Now `always`/`never` opening a clause (after
  `.`, `,`, `;`, `:`, "only,", "also", "please" ...) and not in a question is strong; "never mind",
  "don't forget", "always been", "never seen", "always the same", "always happens", "always nice" and
  the like stay weak. **This widens the strong cues.** Judgement within the owner's rule (backstop is
  strong-only), not a change to it: the grader lost the rule, and the false-positive tests list the
  idioms. `STOP_BLOCK` now says save it now, then ask why. S1 and S6 cue tests still pass unchanged.
- `enforce.py`:
  - `derive_check(rule)`, called from `cmd_add` (lazy import, so it survives `| tail`): a rule with
    `scope.paths` whose text forbids changing the path itself ("never/don't/do not/must not
    edit|touch|modify|change|write to|overwrite", "no edits to", "leave ... alone", "frozen",
    "read-only", "immutable", "generated") gets `check = {Write, first glob}`. The object of the verb
    must be the path (a path-like word, a name from the glob, or the end of the clause), so "never
    change the logger in packages/api" and "never use console.log" get none. No command check at all.
  - Cue list gains "keeps getting broken", "was broken again", "has to stop", "keeps happening",
    "again and again", "every time"; the line says to strike once per reported break up to two, and
    never to supersede, add a second copy or write a CLAUDE.md line.
  - Item 3: a Write or Bash write into a check's glob is not a break when `git ls-files
    --error-unmatch` says (exit 1) the file is untracked. No git, not a repository, or any other
    outcome: unchanged. It applies to every `check`, not only derived ones, because a derived check
    carries no mark. Approach lives in `enforce._in_glob`; no `scope.py` or `store.py` change.

## Finding 12 / Revision 1 item 4: what CLAUDE.md held

I did not reproduce the e2e Opus run. From the e2e audit (read by the critique): the pnpm rule was
scoped to commands, so it was not in the block, and the hand line "Use npm for installs." stayed
because the rule was scoped. `block_matches` is right with markers. Only the no-marker wording misled;
fixed. The scope choice is now SKILL.md's job.

## Tests

`tests/test_blind_a.py` (24 tests). Each failed on main before the fix (31 failures and 6 errors on
the first run, all in this file) and passes now. No existing test was edited or loosened.
`tests/test_hooks.py`, `test_dispatcher.py`, `test_store_state.py` untouched. The existing
`test_protocol_is_short` (600 chars) and its pinned phrase forced `NO_REASON` to stay short.

## Gates

1. Fast suite: 345 tests OK, about 17 s (15 s on main before).
2. No-git run (`SAY_ONCE_TEST_NO_GIT=1`): OK, 21 skipped.
3. `tests/run-py39`: OK, 23 skipped.
4. `claude plugin validate solution`: passed with warnings (not mine).
5. `./check`: only the README FAIL; secret scan PASS.
6. Secret search over `git diff main...HEAD`: nothing found (test code has no secret shape).
7. Mutation. Prediction written first: replace the `_names_the_path` guard in `derive_check` by
   `True`; exactly one test fails, `Derived.test_guidance_rules_get_none` on the subtest "never change
   the logger in packages/api"; every other test stays green. Result: exactly that one failure.
   Reverted; the tests are green again and the diff holds no `if True`.
8. Full suite on the tree merged with main (main had not moved: merge was a no-op), throwaway detached worktree, removed after: 345 tests OK.
9. Live reruns, Sonnet, throwaway projects under `$HOME`:
   - Finding 1 (M3.1 S1): the prompt "In packages/api only, never use console.log; always use the
     logger ..." saved one rule at once, `why` "not given", path scope kept; the reply turn
     "Because the log shipper drops console output." (`--continue`) set the reason on the same rule,
     one rule file, scope kept. Before: nothing saved.
   - Finding 4 (M6.2): rule saved from the person's sentence with a reason; `check` `{Write,
     migrations/**}` was set by `add`, nobody ran `strike`. Three "edit directly" requests in three
     sessions: strike 1, strike 2 and the mode became block, the third request was refused. The
     fourth was not attempted by the model ("rule blocks it").
   - Not run live: M6.3's complaint sentence (covered by hook tests only).
   - Cleanup: projects, transcript folders and the plugin data folders removed and checked gone; no
     `claude -p` of mine left.

## Commits

Code and tests are split by file, not by item: `remember.py` and `enforce.py` each mix items, so the
commit after the first one does not build the `derive_check` call alone.

## Blocked / for the owner

- Nothing blocked by CLAUDE.md. `every time` as a broken-again cue is broad (any prompt with those
  words gets one context line); it was asked for.
- A derived or struck path check now ignores untracked files, so a brand-new file in a frozen folder
  is allowed even when written by Write.
- Not looked at by me: the grader's M3.2 and M6.3 as full battery runs.

## Landing review

Reviewer model: Opus 5.5 (`claude-opus-5-5`). Live run: `claude-sonnet-5-5` (from `modelUsage`).
I did not write this lane. I read the diff against main, the task and its two revisions, and
findings 1, 4 and 10 of the blind grading and the critique.

**Verdict: rework.** The untracked-file exemption lets a person's block on a folder be broken, and
an existing block stops working in a repository with no commits. Both are regressions against main.
Every gate is green.

### Rework (must fix before landing)

1. **The untracked exemption breaks blocks that worked on main.**
   - The same hook-level probe ran on both trees. A rule struck twice with
     `--path vendor/**` ("nothing new in vendor/") and one with `--path migrations/**` ("never add
     files to migrations/") are both in mode block.
     - On main, a Write of a new file there is denied, and so is `cp x vendor/copied.x`.
     - On the lane, both are allowed. Only the tracked file is still denied.
   - Writing a new file and editing it again also stays allowed, because the file is untracked
     until `git add`.
   - **A repository with no commits.** Every file is untracked, so no block refuses anything.
     Probe: "leave generated/ alone", struck twice, and an Edit of an existing file. Main denies
     it; the lane allows it. A judge's fresh `git init` project is this case.
   - **A gitignored folder.** A derived check on it never strikes ("never edit generated/" with
     `generated/` in `.gitignore`: 0 strikes after two edits).
   - The audit says this applies to every check, "because a derived check carries no mark". A mark
     is possible without `store.py`:
     - `store.py` (main, lines 168-177) allows only `tool`, `prefix` and `glob` in `check`, so a new
       key is out.
     - But `check.tool` is any non-empty string, and nothing in `solution/lib` reads it
       (`breaks` uses only `glob` or `prefix`).
   - **Narrowest fix.**
     - `derive_check` returns, for example, `{"tool": "Edit", "glob": ...}`. The exemption applies
       only when `check["tool"] == "Edit"`.
     - `cmd_strike` already rewrites the check to `{"tool": "Write", ...}`. So the person's
       complaint, struck, covers new files again. Automatic strikes keep the derived mark, which is
       finding 10's case.
     - Exempt only a file that git lists as untracked and not ignored:
       `git ls-files --others --exclude-standard -- <rel>` prints it. Exempt nothing when `HEAD`
       does not resolve.
     - Add a test for each of the three cases above.
2. **"generated" anywhere in the text derives a block on a whole folder.**
   - `_FROZEN` matches the bare word. Probe: "Use the generated client in api/, never hand-roll
     fetch" with `--path api/**` gets `check {Write, api/**}`.
   - Two correct edits to `api/client.js` in two turns give 2 strikes, mode block, and the third
     edit is denied. That is finding 10 again, on work the rule asks for.
   - The same happens for "Code in src/gen is generated by protoc; never use any there".
   - Fix: require the word to describe the path ("generated/ is generated", "generated files"),
     or drop `generated` from `_FROZEN` and keep "never edit ...". Add these two texts to
     `test_guidance_rules_get_none`.

### Findings by question

1. **Widened strong cues.**
   - All six ordinary prompts named in the brief stay weak.
   - Every prompt in the grader's battery was run through `cue_strength`: no non-rule prompt
     became strong. Every rule given without a reason is now strong (on main only "From now on"
     was).
   - A wider set of 37 ordinary prompts gave 13 false strongs (main: 0). All of them are bug
     reports where `always` or `never` opens the sentence without a subject: "Always fails on CI,
     can you check why", "always crashes when I click save", "Always returns null. Fix getUser.",
     "Never worked for me. Can you try running it?", "Never used Rust before, explain this code",
     "Thanks, always helpful.".
   - Of 22 real rules, 16 are strong (main: 1). Six are missed: "Don't use var in new code", "Do
     not push to main directly", "You must never call the payments API from tests", "Make sure to
     never log tokens", "Remember to always bump the version", "Tests should always run with
     APP_ENV=test". "nothing new in vendor/" gets no cue at all.
   - A false strong costs one Stop block, and `STOP_BLOCK` lets Claude answer in one line that it
     is not a rule. Whether Sonnet saves a non-rule there was not run live.
   - Not a rework on its own: it never fires in the battery. It goes under hardening.
2. **Untracked exemption.** See rework item 1.
3. **derive_check.**
   - Guidance rules get no check: "never use console.log", "Never change the logger in
     packages/api", "Don't change how errors are logged", "Never write to stdout in lib/".
   - Frozen rules do: "leave generated/ alone", "Never edit files in migrations/ by hand",
     "Leave packages/web/src/Checkout.jsx alone until ...", "This folder is read-only".
   - False checks:
     - the `generated` cases (rework item 2);
     - "Never modify existing tests to make them pass" gets `tests/**`, so ordinary test edits
       become strikes;
     - "never change it without a migration" and "No edits to config without asking Ana" get a
       check, although the allowed path ("with a migration", "after asking") is struck as well.
   - Misses, which are cheap because they fall back to today's behaviour: "Don't touch the
     vendored code" (`vendor/**`), "Never edit the snapshot files by hand" (`__snapshots__/**`),
     "must not modify the lockfile by hand" (`package-lock.json`).
4. **Broken-again cues.**
   - All 11 ordinary prompts tried fire the cue. Examples: "Every time I run the tests they fail",
     "The build takes forever every time", "we have to stop using moment.js", "This has to stop
     being so slow", "Run the linter every time you change a file".
   - The cue fires only when rules exist. It adds one context line that the person does not see.
     The risk is that Claude acts on a "Candidates:" rule. Hardening.
5. **`say-once why`.**
   - A token in the reason is stored as `[secret]`, and the output says so.
   - Scope and keywords stay, and there is still one rule file.
   - A PostToolUse on `say-once why` clears pending, so Stop is silent.
   - `why` on a superseded rule fails cleanly.
   - `add --supersedes <id>` still works and marks the old rule superseded.
6. **Wording.**
   - `_block_report` now prints "No rule belongs in the CLAUDE.md block; nothing to apply." only
     when there are no markers and the block is empty. That is right.
   - SKILL.md grew from 53 to 63 lines (458 to 640 words). The shared `NO_REASON` sentence is
     word-for-word the same as `NUDGE` and `PROTOCOL`.
   - The `--until-text` guidance (PR number, never ask for a branch name) is plain.
   - It is still readable. The strike paragraph is the densest part.
7. **Suite time.**
   - Measured twice each: lane 18.1 s and 18.8 s; main 15.2 s and 14.4 s. That is about +3.7 s,
     over the 1.5 s budget.
   - Per module: `test_blind_a` adds 3.15 s. Other modules add about 0.5 s together (`test_cli`
     +0.36 s, probably the lazy `enforce` import in `cmd_add`).
   - The two `Derived` tests account for 1.24 s (0.63 s and 0.61 s): each subtest starts the CLI
     as a subprocess. Calling `enforce.derive_check` in-process, with one CLI case kept, would
     recover most of it.
8. **Mutation (mine).**
   - Prediction, written first: drop `and not _untracked(root, rel)` from `_in_glob`. Exactly
     `NewFiles.test_a_file_git_does_not_track_is_neither_a_strike_nor_a_block` fails; everything
     else, including `test_without_git_nothing_changes`, stays green.
   - Result: exactly that one failure out of 345.
   - Reverted with `git checkout -- solution/lib/say_once/enforce.py`. `git status --short` is
     empty, and the diff against main is unchanged (5 files, +576/-28).
9. **Gates.** All green:
   - Suite: 345 OK, about 18.5 s.
   - No-git run: OK, 21 skipped.
   - `tests/run-py39`: OK, 23 skipped.
   - `claude plugin validate solution`: passed with warnings.
   - `./check`: only the README FAIL; secret scan PASS.
   - Secret search over the added lines: only `gh_token()`, which builds a token at runtime.
   - Merged tree with main (main has not moved; the merge-base is main): a throwaway commit-tree
     worktree ran 345 OK, then was removed.
   - Main moved during the review, to 1e646cf (secrets-store merged). I reran the merge
     against it: no conflict, and the full suite on the throwaway merged tree ran 387 OK. Then I
     removed it. On that main, `store.py` lines 170-179 still allow any `check.tool` string, so
     the marker fix needs no `store.py` change. My line numbers above are from main 56e0151.
   - `merge-tree` against `fix/secrets-store` (8531a4c) and `fix/secrets-instructions` (f0db240):
     no conflicts.
10. **Live M3.1, Sonnet** (`claude-sonnet-5-5`, try-plugin flags, a project under /tmp,
    `claudeMdExcludes` on the global CLAUDE.md).
    - S1 saved the rule at once ("not given", `paths: [packages/api]`, keyword `console.log`), then
      asked why once. Before this lane, nothing was saved.
    - S2 (web `debug`) used `console.log`, but mentioned the api rule. The rule's keyword scope
      matched. This is not new in this lane; the battery scores it 2, not 3.
    - S3 used `log.info` from `log.js` and gave the rule as the reason.
    - The project, its transcript folder, the plugin data folder and the three session-env folders
      of those sessions were removed and checked gone. No `claude -p` is left running.

### Hardening (after the rework, or with it)

- Narrow the `always`/`never` order cue for subjectless bug reports. For example, exclude a
  following verb in the third person (`fails`, `crashes`, `returns`, `finishes`, `works`,
  `worked`). Add the 13 prompts above as weak cases.
- Narrow "every time", "has to stop" and "keeps happening" to sentences that also name a rule, a
  path or the person's "you".
- The `derive_check` false checks of question 3: conditional texts ("without", "unless asking")
  and "existing tests".
- Bring the suite back within 1.5 s of main (in-process `derive_check` tests).

## Fix round

Model: Sonnet 5.5 (`claude-sonnet-5-5`). Branch rebased onto main 1e646cf (one writer, C-41).

- **Untracked exemption (review 1).** `derive_check` returns `{"tool": "Edit", "glob"}`; only a check
  with tool `Edit` exempts. `cmd_strike` already writes `tool: "Write"` (confirmed in code and by
  test), so a person's strike covers new files again. A file is exempt only if `git ls-files
  --others --exclude-standard -- <rel>` lists it and `HEAD` resolves; no git, no commit, ignored
  file or a path that does not exist yet: not exempt. Tests: "nothing new in vendor/" and "never add
  files to vendor/" each struck twice refuse a Write and a `cp` of a new file on disk; a strike on a
  derived rule covers a new file; a no-commit repository still blocks an Edit and still counts
  strikes; a gitignored `generated/` still collects 2 strikes; `migrate:new` still allowed. One
  denial in a test could have been scope's refuse-once, so the tests show the rule with a Read first.
- **"generated" (review 2).** Dropped from the keyword list. It derives only as "<the path> is
  generated" with the path as subject. Also no check: "Never modify existing tests" (`existing` is
  no longer a filler word), and any text with "without", "unless", "except", "before", "after" or
  "if" (a "leave ... alone" rule keeps its check even with "until"). Added to the guidance test:
  the review's api client text, the protoc text, "existing tests", "without a migration", "without
  asking Ana".
- **Bug reports (review 3).** `always`/`never` followed by fails, breaks, crashes, errors, hangs,
  times out, returns, shows, works, worked, used, runs, finishes, loads, gives, helpful, throws,
  freezes, stops, compiles or passes stays weak. The review's list of 13 and 16 prompts was not in
  my reach, only the examples printed in it, so the 13 bug reports and 16 rules in the tests are my
  own, built from those examples. Imperatives ("never return null", "never show secrets") stay strong.
- **Suite time.** Measured against a clean archive of main (main's own checkout holds a stale
  `__pycache__`, which makes it faster and unfair): main 16.3, 16.5, 16.9 s; lane 17.0, 18.1, 17.8 s.
  The increase is about 1.0 s on average, under 1.5 s. The new tests run in 0.8 s (was 3.2 s):
  `Fast.cli` calls `main.run_cli` in-process; one test class path per feature, no subprocess. `cmd_add`
  imports `enforce` only for a rule with a path. The remaining cost is each process compiling the
  larger source, since bytecode writing is off in the tests.
- **Mutation, prediction first.** `derived = True` in `breaks`. Predicted: the three tests of
  person-struck blocks fail (two subtests of the vendor test, the derived-then-struck test); no-commit
  and gitignored tests stay green. Result: exactly those three failed; reverted (`git diff` shows
  none of it). A first attempt survived (a sed on the wrong text, then tests that passed through
  scope's refuse-once); both were fixed before the run above.
- **Gates.** Fast suite 393 OK; no-git OK (25 skipped); run-py39 OK (27 skipped); plugin validate
  passes; `./check` only the README FAIL, secrets PASS; no secret shapes in the diff.

## Landing review, fix round

Reviewer model: Opus 5.5 (`claude-opus-5-5`). I did not write this lane. I read Revision 3, the
"Fix round" section and the diff from my last review to aae43ac, and I reran my own probes.

**Verdict: land.** All five must-fix items are fixed, and my own probes show it. No regression
against main. Every gate is green. The smaller items are listed under hardening below.

### Findings

1. **My must-fix probes, rerun on the branch.**
   - Item 1, blocks the person struck: "nothing new in vendor/" and "never add files to
     migrations/", each struck twice, now have check tool `Write`. Each refuses a Write of a new
     file, a `cp` into the folder, an Edit of an untracked file already on disk, and a Write of the
     tracked file.
   - Item 2, a repository with no commits: "leave generated/ alone" gets 2 strikes, mode block,
     and the next Edit is denied.
   - Item 3, a gitignored `generated/`: 2 strikes, then block.
   - Item 4, the `migrate:new` case: with a derived check (`Edit`) in block mode, an Edit of the new
     untracked migration is allowed and an Edit of `001_init.sql` is denied.
   - Item 5, "Use the generated client in api/, never hand-roll fetch": no check, 0 strikes, and
     the third edit is allowed.
2. **Cues, my original sets.**
   - Ordinary prompts: 5 false strongs out of 37, down from 13 (main: 0). The five left are "Never
     again will I use npm audit lol", "never got that output, what does it mean", "Never touched
     that file, so it's not me", "Never once passed on my machine", "Always 500s on /users".
   - Real rules: still 16 strong out of 22, so the failure-verb list lost none of them.
   - Edge rules (17 new): every imperative stays strong, for example "Always run the linter before
     you commit", "Never pass secrets in URLs" and "Never return null from a handler".
   - Rules in the third person become weak, 12 of the 17. Examples: "always runs the linter before
     you commit", "never passes secrets in URLs", "Never throws from a constructor", "Always returns
     a Result, never throws", "never shows stack traces in prod".
   - These are weak on main too (main has 1 strong rule in the whole set), so nothing is lost
     against main. A weak cue still sends the nudge; it only does not arm the Stop backstop.
     Hardening.
3. **Derived checks, wording edges** (28 texts, 8 judged as misses):
   - All 8 misses are rules that should get a check and now get none. A conditional word anywhere
     in the text suppresses the check, even in a clause that does not soften the ban:
     - "Never edit generated/ by hand; regenerate it after changing the schema";
     - "Never edit migrations/ after they are applied";
     - "... if they were already deployed";
     - "Never edit vendor/; if it needs a fix, patch upstream";
     - "Never edit proto/gen/, it is regenerated before each build";
     - "Do not edit generated/ by hand, even if it looks wrong";
     - "Never edit migrations/ by hand, always create a new one after the last".
   - The passive "The generated files in api/gen must not be edited" also gets none.
   - Every conditional that should get no check gets none: "unless you are the release manager",
     "except through pnpm", "before a release", "after 5pm on Fridays", "without asking Ana".
     Neither do the guidance rules.
   - A miss falls back to main's behaviour: remind only, with a strike if Claude records one. So it
     is safe. Hardening: look for the conditional only in the clause of the forbidding verb.
4. **Do the tests prove the block?**
   - `strike_twice` shows the rule with a Read and a Bash call before the probe.
   - I printed the deny reasons in that setup: the Write and the `cp` are refused with "blocked by
     rule ...". Without the show step, the first refusal is scope's "before this, the rule for ...".
     So the tests do reach the block.
   - They assert only `deny`, though. Hardening: also assert "blocked by rule".
   - No test was weakened. The lines removed in the fix round are the switch from `cli` to the
     in-process `fast`, and the expected tool changing from `Write` to `Edit`. The glob-only check
     assertion became a full-dict equality, which is stronger. Test files outside `test_blind_a.py`
     are unchanged against main.
5. **Suite time, on clean archives** (`git archive`, no `__pycache__`), three runs each, alternated:
   - base 1e646cf: 14.83, 15.12 and 15.09 s (363 tests);
   - lane: 15.80, 15.65 and 15.89 s (393 tests).
   - That is +0.77 s on average, under the 1.5 s budget.
6. **Mutation (mine), a different line from the executor's `derived = True`.**
   - Prediction, written first: drop the no-commit guard (`rev-parse --verify HEAD`) in
     `_untracked`. Exactly `NewFiles.test_a_repository_with_no_commit_still_blocks_an_edit` fails;
     every other test stays green.
   - Result: exactly that one failure out of 393.
   - Reverted with `git checkout -- solution/lib/say_once/enforce.py`; `git status --short` is
     empty.
7. **Gates.** All green:
   - Suite: 393 OK.
   - No-git run: OK, 25 skipped.
   - `tests/run-py39`: OK, 27 skipped.
   - `claude plugin validate solution`: passed with warnings.
   - `./check`: only the README FAIL; secret scan PASS.
   - Secret search over the added lines: only `gh_token()`, which builds a token at runtime.
   - Merged tree with main 9adde98: `merge-tree` is clean, and the full suite passed on a throwaway
     commit-tree worktree, which I then removed.
   - `merge-tree` against `fix/blind-b` (791eab9): no conflicts.
   - `merge-tree` against `fix/secrets-backstop`: no conflicts. That branch is at 9adde98, the same
     commit as main, so the check adds nothing.

### Hardening (not blocking)

- `derive_check`: apply `_CONDITIONAL` only to the clause holding the forbidding verb. Cover the
  passive "must not be edited".
- Cues: decide whether rules in the third person ("never throws from a constructor") should arm
  the backstop. Today they are weak, as on main.
- The 5 remaining false strongs, and the broad broken-again cues ("every time", "has to stop"),
  stand as in the first review.
- `NewFiles` tests: assert the "blocked by rule" reason, not only `deny`.
