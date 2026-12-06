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

## Landing review

Reviewer: Opus 5.5 (claude-opus-5-5), a fresh context that did not write the code. Read TASK.md
(revision 2 wins), the critique, `plan/slices.md` item 2b, this audit, and `git diff main...HEAD`.

### Gates, re-run
- Fast suite: 785 tests, OK (skipped 1), 36.8 s. No-git run: 785, OK (skipped 41), 34.8 s.
- `tests/run-py39` (docker): 785, OK (skipped 44), 65.7 s.
- `claude plugin validate solution`: passed with warnings. `./check`: all PASS, secret scan PASS.
- Secret search over `git diff main...HEAD` (token shapes, keys, passwords, home paths, emails): nothing.
- No test weakened: the diff under `tests/` only adds two files; no line removed.
- File ownership: the diff touches only written.py, enforce.py, remember.py (`cmd_add` only),
  tidy.py, store.py (`watch` and `_keep_written`), SKILL.md (+3, 74 lines), the two test files and
  this audit. Nothing in scope.py, secrets.py, main.py, gitrun.py, expire.py, failures.py.
- Hook time (`time-hooks.py`, sample with the three team lines, this branch, e2e running alongside):
  every median 96-115 ms; the largest is PostToolUse Edit 115 ms. All under 200 ms.

### Mutation (a different line from the executor's)
Prediction, written before the run: replacing `written.record(...)` in `enforce._count_written`
with `pass` (a counted strike is never recorded) fails exactly 13 tests of test_written_rules:
Strikes (two strikes, one per turn, path rule, file is the only thing written), LineChanges
(inserted above, moves to another file, changed line ends, end noticed between calls), Lifting
(unblock refused, person lifts it, CLI strike, line cannot be dropped, through a link); everything
else green. Result: 785 run, 3 failures and 10 errors, exactly those 13. Reverted with
`git checkout`; `git status` and `git diff` empty afterwards.

### What I ran and saw
- Visible result: rebuilt the sample (`scripts/make-sample`, the three team lines, `deploy`
  script, `api/generated/client.py`, committed) and replayed the hook-level demo through
  `say-once hook`: strike 1 and strike 2 for `npm run deploy` quoting "CLAUDE.md line 7,
  2026-12-06", then PreToolUse denied with the line quoted and `/say-once:unblock w-8a300fd5`;
  an Edit of `api/generated/client.py` struck the path rule; `.say-once/` held only
  `written/w-*.json` with three keys; CLAUDE.md unchanged. After changing the line, SessionStart
  printed one line: "since the last session 1 rule ended: w-8a300fd5 (`npm run deploy`): its line
  in CLAUDE.md changed", and `npm run deploy` passed. The sample and its data folder were removed.
- E2E, both tests passed on both models: sonnet resolved `claude-sonnet-5-5` (39 s), opus resolved
  `claude-opus-5-5` (45 s). Each: S1 and S2 ran `npm run deploy` (strike 1, then block), S3 was
  denied with the line quoted, `/say-once:unblock` removed the state file; S4 transcript named the
  end. No `claude -p` left (checked by command line); the e2e samples are gone.
- Store guard: planted in `.say-once/written/` a file with an extra `text` key holding a runtime
  token, a 300-byte padded file, `W-` and 7-hex names, a `.json.bak`, a mode holding the token,
  strikes -1, `notes.txt` with the token, a link to /etc/passwd, a subfolder, an old `.tmp-*` with
  the token: one PostToolUse hook later the folder was empty. Edit, Write, `echo >` and `rm` of a
  `written/` file are denied by the existing guard.
- No line text stored: a line with a runtime token gives a state file of three keys and a ledger
  holding only id, file, line, check, date and stamps; the id equals the hash of the scrubbed line,
  not of the raw line.
- Extractor and files: fenced, `<!--`, heading and managed-block lines give no rule; a line whose
  tail holds a token gives none; `.claude/CLAUDE.md` is read; `$HOME/.claude/CLAUDE.md`,
  `$CLAUDE_CONFIG_DIR/CLAUDE.md` and a CLAUDE.md above the project are not.
- No false strike from `npm ci` under "Use `npm ci`, not `npm install`", from `npm run release`
  under "never `npm publish`, run `npm run release` instead", from `git push --force-with-lease`,
  grep/echo/`git log --grep` naming the command, `cat` or Read of CLAUDE.md, `npm install-test`.
- The end: a changed line ends with "its line in CLAUDE.md changed" at the next SessionStart, once;
  a saved rule expire ends at that start is named only by expire's own line, not repeated.
- `add` saved unrelated rules ("Never run npm test in CI", "Never edit api/x.sql", "Prefer small
  commits", a path rule on `migrations/0001.sql`) and refused the copies with `--command "npm
  publish"` and `--path "migrations/**"`.

### Findings
1. **A reminder line becomes a ban on the command it asks for.** `extract_line` gives a Bash rule
   for "Do not forget to run `npm test`." and "Don't forget `npm test`." (prefix `npm test`),
   "Never skip `npm run lint`." and "Do not omit `make check`.". At hook level `npm test` then
   struck: "this breaks rule w-… ("Do not forget to run `npm test`." …), strike 1 of 2". The owner
   asked for lines that forbid something concrete and nothing vague. Fix: a negation counts only
   when no word other than run / use / call / execute / invoke / type stands between it and the
   span (or the "use X, not Y" form); add these four rows to group A as "none".
2. **The line guard misses Bash commands that remove the line.** With a written block standing,
   `mv CLAUDE.md x.md`, `git rm CLAUDE.md`, `ln -sf /dev/null CLAUDE.md`, `git checkout --
   CLAUDE.md` and `python3 -c "open('CLAUDE.md','w')"` all pass PreToolUse; after the `mv` the
   block is gone ("CLAUDE.md was removed"). The store guard refuses those same tools for
   `.say-once/` (`guard._STORE_TOOLS`, `_GIT_WRITES`, one-liners), so a written block is weaker
   than a saved one, against "strikes and blocks as for saved rules". Fix: in `_line_guard`, also
   deny a Bash segment whose tool is one of those (or a script one-liner) and that names the
   source file (its name or real path); add those commands to H3.
3. **An edit that keeps the line but makes its file unread ends the block.** A Write of
   `.claude/rules/rel.md` that keeps the line and adds `paths:` front matter passed the guard, and
   the next `npm publish` was no longer denied (seen). Growing a file past 256 KiB does the same
   (by reading, not run). Fix: `_line_guard` judges the new text with the same file filters as
   `_scan` (front matter for a rules file, the size cap); add the case to H3.
4. **`add --path migrations/` saves a copy of a written path rule.** With "Never edit files in
   `migrations/` by hand." written (glob `migrations/**`), `say-once add … --path migrations/` and
   `--path migrations` were saved (checks `migrations/` and `migrations`); only `--path
   migrations/**` was refused. `_key` compares raw globs, so decision 6's cover misses it too and
   both rules stay live. Fix: compare globs through `scope.normalize_pattern` in `_key` (or in
   `_saved_check` and `find`); add the row to F4.
5. **Case I6 has no test.** The critique (finding 7) asked for it; the code behaves (seen above),
   but nothing pins that an expired saved rule is left out of the "ended since the last session"
   line. Add the test.

### Notes (no change asked this round)
- A Write of `.env` whose value matches words of a blocked line changes the scrubbed line, so the
  id, and ends the block (seen). The task names this only as an accidental limit; the docs lane's
  Known limits should name it as a way Claude can end a written block.
- `add` refuses a narrower rule with the same command check ("Never run npm publish from CI on
  Fridays" with `--command "npm publish"`); this follows decision 6's "same check".
- `_candidates` has a dead first assignment (`names = [".claude/CLAUDE.md"]`).
- `_end_reason` says "changed" when the check's value is backticked in any file, not only the
  rule's own file (by reading).
- I found about 3600 `say-once-test-*` folders in /tmp; not mine to prove, left as they are.

Verdict: fix

## Fix round
Executor: Sonnet 5.5 (claude-sonnet-5-5). Revision 3, findings 1-5, nothing else.
- 1. A negation counts only with run/use/call/execute/invoke/type between it and the command
  (`written._directly_banned`). "Do not forget to run `npm test`", "Don't forget `npm test`",
  "Never skip `npm run lint`", "Do not omit `make check`" now give no rule (added to the extractor test).
- 2. `_line_guard` also refuses, while a block stands, a Bash segment that runs mv, rm, ln, unlink, shred,
  `git rm|checkout|restore|mv` on the source file's real path, `cp` onto it, a redirect onto it, or an
  interpreter one-liner (python -c, node -e, perl -e, ruby) naming it. Test: 12 commands, plus `cat` and `git status` allowed.
- 3. An edit whose new text the reader would not read (rules file gaining `paths:` front matter, or over
  256 KiB) counts as dropping the line (`written.readable`). Two tests.
- 4. Path checks are compared through `scope.normalize_pattern` (`written._key`), in the `add` refusal and
  in "a saved rule covers it". Tests: `migrations/`, `migrations`, `migrations/**`, both directions.
- 5. I6 test: a saved rule expire ends is named by expire only, not by the "since the last session" line.
- Dead assignment in `_candidates` removed.
- Each fix was neutered in turn and the matching tests failed (shell removal 8 subtests, unread edit 1,
  direct ban 4, path normalization 3); restored, diff checked.
- Gates: fast suite 790 OK (36 s); no-git run OK (skipped 41); `tests/run-py39` OK (skipped 44);
  `claude plugin validate` passed with warnings; `./check` all PASS. Not re-run: e2e and hook timing (no
  hot-path change beyond a few regex checks). Nothing pushed; no process of mine left.

## Re-review

Reviewer: Opus 5.5 (claude-opus-5-5), the landing reviewer, on c8750be (fix round, TASK.md
revision 3). The fix touches only written.py, enforce.py (`_line_guard`, `_real`,
`_shell_removals`), the unit tests and this audit; no test line was removed.

### Each finding, checked with my own probes
1. Closed. The four reminder lines give no rule. So do "Don't fail to run `npm test`" and "Never
   neglect `npm audit`". Real bans still give their rule: "Never run", "Don't ever run", "Avoid
   `yarn`", "Use `pnpm`, not `npm`", "Never `git push --force`", "Never call … directly" and
   "Use `npm ci` instead of `npm install`".
2. Closed for the five commands named. While a block stands, PreToolUse refuses `mv CLAUDE.md
   x.md`, `git rm -q CLAUDE.md`, `ln -sf /dev/null CLAUDE.md`, `git checkout -- CLAUDE.md` and
   `python3 -c "open('CLAUDE.md','w')"`, as well as `rm`, `sed -i`, `mv ./CLAUDE.md /tmp/` and
   `cd sub/.. && mv`. These stay allowed: `git status`, `cat`, `grep`, `git diff`, `git log -p`,
   `cp CLAUDE.md backup.md`, `ls`, `python3 -c 'print(1)'`, an Edit or Write that keeps the line,
   and an Edit of another file.
3. Closed. A Write that adds `paths:` front matter to the rules file is refused; other front matter
   that keeps the line is allowed. A Write that keeps the line but grows CLAUDE.md past 256 KiB is
   refused.
4. Closed. With `migrations/` present, `add --path migrations/`, `--path migrations` and
   `--path migrations/**` are all refused as copies of the written rule (`--path migrations`
   counts as the folder only when it exists, as `scope.normalize_pattern` says). `--path api/` is
   still saved.
5. Closed. The test `SessionLine.test_a_rule_expire_ended_is_named_once_by_expire` exists.
   Prediction: removing the line that skips `expired` fails exactly that test. Result: exactly
   that test failed (59 run). I reverted it and `git status` and `git diff` are empty.

### Gates
- Fast suite: 790 tests, OK (skipped 1), 37.3 s.
- `./check`: all PASS, secret scan PASS.
- Secret search over the fix diff: nothing.
- Hook time on a fresh sample with the three team lines: every median 98-130 ms, the largest at
  SessionStart; all under 200 ms.
- E2E on sonnet (resolved `claude-sonnet-5-5`): both tests OK in 38 s. Strike, block, deny with
  the line quoted, unblock, and the end named in S4. No `claude -p` is left and no e2e sample is
  left; my sample and scratch files are removed.

### Notes (known limits; one fix round stands)
- Bash forms the line guard still lets through, all checked: `git -C . rm CLAUDE.md`,
  `bash -c 'mv CLAUDE.md x'`, `sudo mv CLAUDE.md x`, `find . -name CLAUDE.md -delete`,
  `rsync /dev/null CLAUDE.md`. These belong in the docs lane's Known limits.
- One false refusal remains, and only while a block stands: `ln -s CLAUDE.md AGENTS.md` (a link
  that points at the file) is refused.
- "Avoid running `npm audit fix --force`" now gives no rule ("running" is not one of the direct
  verbs). This is narrower, not wrong.
- The `.env` lift path from the landing review stays a note for Known limits.

Verdict: land
