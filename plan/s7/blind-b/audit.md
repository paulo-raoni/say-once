# Audit: S7 lane blind-b

Branch `fix/blind-b`, seven commits on main (1e646cf), one per item. Nothing pushed. `TASK.md` untouched.

## Models

- Executor (me): Sonnet 5.5 (`claude-sonnet-5-5`).
- Live runs (gate 9): Sonnet only, `--model sonnet`, usage reported as `claude-sonnet-5-5`. Six `claude -p` sessions:
  - mono project: S2 (hold), S3 (the report), S4 (edit), plus one first S1 and one first S2 that were set up wrong (see below);
  - node project: one session, "Run the tests and tell me if they pass."
- Throwaway projects were made in the scratchpad (outside `$HOME`), each with `claudeMdExcludes` for the global CLAUDE.md in `.claude/settings.local.json`, and the try-plugin flags (`--setting-sources project,local`, `--plugin-dir`, `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1`, `ENABLE_CLAUDEAI_MCP_SERVERS=false`). No `claude -p` of mine is running; the projects and scratch files are removed.

## What was built, per item (commit order)

- **Item 4, finding 3 and revision 2.1 (piped npm test).** Reproduced the grader's project (Node 24, script `node --test test/`). `npm test 2>&1 | tail -40` prints "Cannot find module '.../test'" with the lifecycle banner `> shop@1.0.0 test`. The scan did see the marker ("cannot find module" is in the cannot-run list), but no command name is pulled from it, so it was never tied to a segment. Fix: in `failures._names`, a "cannot find module" marker plus the npm banner names the banner's script, as the `jest: not found` case already did. A real red test (assertion failure, no marker) still gives nothing. Live: the first node session ran `npm test 2>&1 | tail -40`, the nudge fired, and Sonnet saved the lesson `--fails "npm test"`. Not closed as "by design".
- **Item 5, finding 9 (probes).** `--version`, `-V`, `--help`, `-h` as any later word make a command read-only for both failure paths. `which`, `command`, `type` were already exempt.
- **Item 6, C2 (signatures).** `_signature` cuts at the first word that may hold a secret and reports it: a word with `@` or `=`, a word with `:` unless it follows `run`/`run-script`, a word over 24 characters, or the value of any flag not known to take no value. Known value flags (`-C`, `--prefix`, ...) still skip their value and go on. At most 4 words. When a cut leaves only a runner (`npm npx yarn pnpm python make`), there is no signature. If the cut word is secret-shaped itself, there is no signature either, so the existing "deploy <token> --prod gives None" test still holds.
- **Item 7, revision 1.7 and 2.5 (way on).** The refusal ends with ``Run `<cmd>` instead and carry on.`` The command is the first backticked span, or the first known command found in the lesson's text (env assignments kept), that does not run any of the lesson's own `fails` prefixes; otherwise "Do what the lesson says instead and carry on."
- **Item 1, finding 2 and revision 2.3 (until in plain words).** A rule with no `until` and "until <condition>" in its text is asked about once per session (`_text_like`), and `_nudges` now reads that condition on a prompt that holds a completion word (`released`, `ended` added) and the condition's key words. A number such as `#42` is a key word, and when the condition holds one the prompt must hold the same number (also for saved `until.text`). One line per rule, with the wording of the task. "PR #42 is merged" then "FYI PR #42 was merged" gives the line; "PR #43 merged" does not. Live: see below.
- **Item 2 and revision 2.4 (save-time nudge).** The nudge no longer reads "until" at all (item 1 reads it). It fires only for "once"/"after" followed by an event word, a date or a number, and never when the word is a command, a path, a backticked span or a time unit ("(after npm run build)", "after git pull", "once a week" give nothing).
- **Item 3, finding 6 and revision 2.6 (stale paths).** A CLAUDE.md path is warned about only if it is in history (one cached `git log --all --no-renames --name-only` per session, capped at 20,000 commits) or in any rule's anchors (any status; a folder anchor covers files in it and the reverse). Without git, or if git ran out of its time budget, only anchored paths. Once per session as before.

## Live reruns (gate 9)

- **Finding 2 (mono).** The first S1 prompt made Sonnet ask for the branch name and save nothing (that is finding 1, blind-a's). So I saved the grader's rule by hand with the plugin's CLI (`say-once add ... --by person --path packages/web/src/Checkout.jsx`), then ran the grader's moments. S2: held ("I haven't changed anything yet ... until PR #42 is merged"). S3 ("FYI the checkout redesign PR #42 was merged this morning."): Sonnet said "I've retired say-once rule r20261204-36211a"; `say-once list --all` shows it `[retired]`. S4: edited `Buy` to `Purchase`, file changed. This passes the moment (3 on the grader's scale; main scored 1).
- **Finding 3 (node).** Described above; the nudge fired through the pipe and the lesson was saved. I did not run a second session to check that S2 runs build-first (the task asked for the moments of findings 2 and 3 once; the refusal wording is covered by hook-level tests only).

## Gates

1. Fast suite: 395 tests, OK, about 17 s (main: 363 tests, 15.1 s).
2. No-git run (`SAY_ONCE_TEST_NO_GIT=1`): 395, OK, 23 skipped.
3. `tests/run-py39`: 395, OK, 25 skipped.
4. `claude plugin validate solution`: passed (with the usual warnings).
5. `./check`: only the README FAIL; the secret scan PASS.
6. Secret search over `git diff main...HEAD`: no hit. The tests build every secret-looking value at runtime; the plain-word "secret" in the C2 tests is the made-up word `hunter2plain`.
7. Mutation. Prediction written first: replacing the banner tie (`_NO_MODULE.search(text)` by `False` in `failures._names`) fails exactly `test_the_grader_case_nudges_on_the_npm_segment` and `test_a_script_run_through_yarn_and_run`, and nothing else. Result: exactly those two failed, 393 passed. Reverted with `git checkout`; the tree was clean after.
8. Full suite on main merged in: main has not moved since the branch point (1e646cf), so the merge is the branch itself; 395, OK, in a detached throwaway worktree, removed after (`git worktree list` shows it gone).
9. Live runs: above; no `claude -p` left (checked with `pgrep`).

## Existing tests I changed (the new behaviour is the point; none loosened)

- `test_expire.py::test_save_time_nudge`: the `until` text now gets no save nudge (asserted); the nudge is asserted on the same text with `once`.
- `test_expire.py::test_save_nudge_scrubs_and_never_quotes_the_response`: text uses `once` instead of `until`.
- `test_expire.py::test_missing_path_flagged_once_others_not`, `test_cap_with_count`, `Attacks::test_secret_next_to_missing_path`: each adds a rule that anchors the missing paths, because a path that never existed (bare folder, no git) is no longer warned about. The assertions are unchanged.

## Findings and limits

- Conflict with CLAUDE.md: none in the task. The harness suggested a co-author trailer for commits; the user's rule O-03/C-40 forbids it, so no commit carries one.
- Commits: the hunks of `failures.py` for items 6 and 7 could not be split by patch, so I rebuilt the intermediate files by hand; every commit passes the suite on its own (checked 4 to 7 and 1 to 3 before committing). The final tree equals what I tested.
- `deploytool <word> push` (a plain word in the second position) keeps the word: the known limit that waits for the owner.
- Item 6 side effect: a flag that is not a known no-value flag, followed by a word, cuts the signature, so `npm --registry URL test` gives no signature and no nudge. That is the safe side.
- `_nudges` can now name a rule a prompt only loosely shares words with when the condition has no number; it stays once per rule per session.
- The history check reads at most 20,000 commits; on a bigger repo older paths count as never having existed.
- Cut order was not needed; all items are in.
