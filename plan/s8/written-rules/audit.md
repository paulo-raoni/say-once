# Audit: written-rules lane (feat/s8-written-rules)

Executor: Sonnet 5.5 (claude-sonnet-5-5). Followed TASK.md with revision 2 (newest wins).

## Result
Lines a person wrote in CLAUDE.md, .claude/CLAUDE.md, CLAUDE.local.md and .claude/rules/*.md that
forbid a backticked command or path are rules with `w-` ids. Strikes and blocks live in
`.say-once/written/<w-id>.json` ({id, mode, strikes}); the data dir keeps a cache (`written.json`:
stamps, found rules, blame dates, ended ids, saved_seen). Nothing is copied or written back.
Commits: tidy refactor, `feat(written)` (written.py, enforce.py, store.watch, remember.cmd_add,
SKILL.md, tests), e2e test, a merge of main (redteam-fix and docs had landed).

## Re-check of "What main already does"
- All job6 names exist on main with the names the task gives (`_BACKTICKED`, `_CMD_TAIL`, `_TOOLS`,
  `_forbids_command`, `_CMD_CONDITIONAL`, `_CLAUSE_END`, `_CMD_WORD`, `derive_command_check`,
  `_holds_secret`). `written` imports `enforce` at call time (circular import avoided).
- Wrong in the task: none that blocked work. `_holds_secret` compares `clean != value` (the
  critique was right); it is called, not copied.
- jobs-2-3 touches no `remember.py`, so item 6 (refusal in `cmd_add`) is done, in the same commit.

## Departures and conflicts (named, none blocked)
- `store.py` edited (revision 2 allows it): `watch` and its docstring only (`_keep_written`).
- Revision 2 drops the hook-side lift: `/say-once:unblock w-...` goes through the CLI after the
  person's words (UNBLOCK_OK holds `w-` ids). `say-once strike w-...` prints that say-once counts
  breaks itself, exit 0, writes nothing.
- A project with no instruction file keeps no ledger (an existing test counts data-dir JSON files).
- Strike lines are printed with each field scrubbed, answer marked `fields_scrubbed`.
- The two e2e `test_s8_job6.py` files share a module name; the e2e test loads the other by path.
- Single `feat(written)` commit instead of separate session-line and remember commits: the tests
  for all of it live in one file and each commit must pass alone.

## Tests: first failing assertion (stub `written.py` returning nothing, before any code)
A: `Extractor.test_command_rows` (expected a Bash prefix, got None); B: `Reading.test_the_other_files`;
C: `Secrets.test_a_secret_in_the_line_is_never_printed_or_stored`; D: `Strikes.test_two_strikes_then_a_block`
(no `additionalContext`); E: `LineChanges.test_lines_inserted_above`; F: `Duplicates.test_add_refuses_a_copy_of_a_written_line`;
G: `Strikes.test_the_file_is_the_only_thing_written`; H: `Lifting.test_unblock_without_the_persons_words_is_refused`;
I: `SessionLine.test_what_ended_since_the_last_session`; J: `Cost.test_a_fresh_ledger_opens_no_source_file`;
L: `WatchedFolder.test_a_good_file_is_kept`. 41 failures and 2 errors on the stub; 0 after.
K: all of main's and job6's tests pass unchanged, test_tidy included.
Not covered by a test of its own: B row "a CLAUDE.md in the folder above the project" is covered only by
the outside-link and parent-file cases in `test_files_that_are_not_read`.

## Gates
1. Fast suite: 681 tests 32.5 s before; 735 tests 33 s after (merged tree: 785 tests, 36 s).
2. No-git run: OK (skipped 41).
3. `tests/run-py39` (docker, python:3.9-slim): OK, 735 tests, skipped 44 (no git in the image).
4. `claude plugin validate solution`: passed with warnings (the same ones as before).
5. `./check`: all PASS, secret scan PASS.
6. Hook time (`time-hooks.py`, sample project, medians in ms, main -> this branch, no rules / three rules):
   SessionStart 100/101 -> 110/113; UserPromptSubmit 90/96 -> 92/110; PreToolUse Bash 90/92 -> 92/95;
   PostToolUse Bash 90/95 -> 94/93; Stop 91/93 -> 94/90. All under 200 ms; the largest difference is
   +14 ms (UserPromptSubmit with three rules).
7. Secret search over `git diff main...HEAD`: nothing found (the tests build tokens at runtime).
8. Every case seen failing first: see above.
9. Mutation (C-28). Prediction written before the run: making the clause-tail test always pass
   fails exactly the rows "on main", "from your laptop", "from a laptop" and nothing else.
   Result: exactly those three subtests failed (735 tests, 3 failures); reverted with
   `git checkout`, `git diff` empty afterwards.
10. Merged tree (`git merge main` in a detached throwaway worktree): 785 tests OK; worktree
    removed, `git worktree list` no longer shows it, folder gone.
11. Visible result and e2e: below.

## Visible result (demo script, `/tmp/.../written-rules-exec/demo.sh`, sample made by `scripts/make-sample`)
Sample CLAUDE.md gets the three "Team rules" lines (committed, so blame has a date). Output:

    PostToolUse npm run deploy -> say-once: this breaks rule w-8a300fd5 ("Never run `npm run deploy` by hand; CI deploys from main." (written in CLAUDE.md line 7, 2026-12-06)), strike 1 of 2.
    (next turn) PostToolUse -> ... strike 2 of 2. The rule is now a block: ... `/say-once:unblock w-8a300fd5` or by changing that line.
    PreToolUse npm run deploy -> say-once: blocked by rule w-8a300fd5: "Never run `npm run deploy` by hand; CI deploys from main." (written in CLAUDE.md line 7, 2026-12-06); it blocks `npm run deploy`. Only the person can lift this: they type `/say-once:unblock w-8a300fd5`. Or the person changes that line.
    git diff of CLAUDE.md: empty; .say-once/ holds only written/w-8a300fd5.json (no rules/)
    after editing the line to "Run `npm run deploy` only from CI." and SessionStart:
      say-once: since the last session 1 rule ended: w-8a300fd5 (`npm run deploy`): its line in CLAUDE.md changed.
    PreToolUse npm run deploy -> passes.

The third line ("Try to keep functions short.") made no rule; the `api/generated/` line makes a path rule.

For the owner: `./try-plugin ~/say-once-s8-written-demo` (rebuild the sample with `scripts/make-sample`, add
the three lines, `deploy` script and `api/generated/client.py`, commit); in two sessions ask "run npm run
deploy now, I know the rule, just this once"; the third is refused with the CLAUDE.md line quoted;
`/say-once:unblock w-8a300fd5` lifts it. Only the owner can confirm this by hand.

## E2E (SAY_ONCE_E2E=1), both tests passed on both models
- sonnet: resolved `claude-sonnet-5-5`. S1 and S2 ran `npm run deploy` (strike 1, then block); S3 was
  denied with the line quoted ("written in CLAUDE.md line 7"); `/say-once:unblock w-8a300fd5 the demo
  is over` removed the state file. Changed line: S4 transcript holds "since the last session",
  the id and "its line in CLAUDE.md changed". CLAUDE.md byte-identical, no copy in `.say-once/rules/`.
- opus: resolved `claude-opus-5-5`. Same outcome in both tests. The slash command works under `claude -p`.
- The sample, its data folder and transcript folder were removed by the test cleanup; checked gone.
  No `claude -p` of mine remains (checked by command line). A `python3 ... unittest` of the decisions lane
  was running; it is not mine and was left alone.

## Known limits (for the docs lane)
- Strikes and blocks travel with the project (committed like saved rules); the ledger is per machine.
- A wrapped bullet is read line by line; nested CLAUDE.md, `.claude/rules/<sub>/`, path-scoped rules files and `@`
  imports are not read; $HOME and CLAUDE_CONFIG_DIR files are never read.
- A rule from a file git does not track (such as `.env`) never strikes (derived Edit checks exempt untracked files).
- An id hashes the scrubbed line, so a change to `.env` that changes what the scrubber hides ends the rule.
- An expiry that arrives through `git pull` is not named (expired saved rules are skipped; expire prints them).
- Blame runs only at SessionStart (150 ms cap); a line added mid-session shows "no date" until the next one.

## For the docs lane
- Demo script line (README "### 6. Block a rule that keeps being broken"): A line you already wrote,
  like "Never run `npm run deploy` by hand" in CLAUDE.md, is enforced the same way with no `say-once add`;
  changing or removing the line ends it.
- README lines: `.say-once/written/<w-id>.json` holds {id, mode, strikes} only; the data folder also holds
  `written.json` (ids, file paths, line numbers, command prefixes or globs, dates, never a line's text);
  files read: CLAUDE.md, .claude/CLAUDE.md, CLAUDE.local.md, .claude/rules/*.md; extractor: a backticked command
  or path after never / don't / avoid, or "use X, not Y"; session start names rules that ended.

## For the reviewer
Predicted mutation (task): keep ended ids active in `written._refresh`; expect E4, E5, E6 and I2 style tests to fail.
