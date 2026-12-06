# Audit: S8 4a, lane "perf"

Executor model: Sonnet 5.5 (claude-sonnet-5-5). Branch `perf/s8-hook-walks`, one commit on main 78cda12
(`693c3ba`), plus this file. Nothing pushed.

## Gates

- `python3 -B -m unittest discover -s tests`: 894 tests OK (skipped 1), 39 s.
- `SAY_ONCE_TEST_NO_GIT=1 ...`: OK (skipped 74). `tests/run-py39`: OK. `claude plugin validate solution`: passed
  (with warnings it already had). `./check`: all PASS.
- No existing test changed. New tests: `tests/test_s8_perf.py`, 14 tests.

## Walk counts per event (dispatcher probe, `main.dispatch`, CLAUDE_PLUGIN_DATA set)

env = `.env` walks, walk = instruction-file walks. Same table with and without a CLAUDE.md except where noted.

| event | before env/walk | after env/walk |
|---|---|---|
| SessionStart | 1/1 | 1/1 |
| UserPromptSubmit, no rules | 1/0 | 0/0 |
| UserPromptSubmit, 3 rules (prompt fires no cue) | 1/0 | 0/0 |
| PreToolUse Read / Bash, no rules | 1/0 | 0/0 |
| PreToolUse Edit, no rules | 1/1 | 0/1 (guard's own walk, out of scope) |
| PreToolUse, 3 rules (a rule matches) | 1/0 (Edit 1/1) | 1/0 (Edit 1/1): a rule is shown, so the values are needed |
| PostToolUse Read, no rules / 3 rules | 0/0 / 1/0 | 0/0 / 1/0 (the 1 is `store.watch` rescanning rules: store.py, not owned) |
| PostToolUse Edit | 0/1 | 0/1 (guard's target lookup; Write/Edit unchanged) |
| PostToolUse and Failure, `npm run build` | 0/1 | 0/1 |
| PostToolUse, `git status` / `ls -la` | 0/1 | 0/0 |
| Stop | 0/1 | 0/1 |

With a CLAUDE.md the env count is the same as without (written's ledger signature matched in the probe). A
project whose instruction file changes still pays one env walk when written's ledger refreshes; not removed.

## Timing on microsoft/TypeScript (shallow clone, 69,823 files), median ms of 5, WSL2

Before = main checkout `solution/` at 78cda12 (clean). After = worktree `solution/`. Back to back, same clone.
Run-to-run noise on this machine is large (the same 0/0 row varies 100 to 190 ms), so read the counts above for the
fix and the times for the direction. Rows with a drop that the counts explain: UserPromptSubmit no rules,
PreToolUse Read/Bash no rules, PostToolUse `git status`.

| event / tool | before no rules | before 3 rules | after no rules | after 3 rules |
|---|---|---|---|---|
| SessionStart | 342 | 258 | 270 | 265 |
| UserPromptSubmit | 182 | 181 | 105 | 192 |
| PreToolUse Read | 179 | 181 | 108 | 109 |
| PreToolUse Edit | 261 | 254 | 187 | 193 |
| PreToolUse Bash (`npm run build`) | 175 | 173 | 107 | 176 |
| PostToolUse Read | 102 | 103 | 103 | 117 |
| PostToolUse Edit | 200 | 192 | 190 | 187 |
| PostToolUse Bash `git status` (scratch row) | 220 | 189 | 104 | 109 |
| PostToolUse Bash (`npm run build`) | 185 | 185 | 188 | 180 |
| PostToolUseFailure Bash | 188 | 185 | 194 | 180 |
| Stop | 190 | 189 | 201 | 182 |

Target under 200 ms: before, over the line in this run: SessionStart (342, 258), PreToolUse Edit (261, 254), and in places PostToolUse Edit (200) and `git status` (220). After, SessionStart (270, 265) is the only row clearly over; Stop no rules (201) is at the line within noise. Every other row is under 200.
The `git status` row comes from a scratch copy of time-hooks.py.

Memory: `/usr/bin/time -v` maximum resident set size of the whole time-hooks run (its hook children included):
38,224 KB before, 38,044 KB after. `free -m` every 2 s: lowest available memory 3,933 MB before, 4,077 MB after
(never near 1 GB). The sampler loop was stopped and checked by command line.

## Behaviour that changes (owner-ordered)

- `.env` files are read from the same folders the backstop walks. Now not read: under `.tox`, `.worktrees`, `dist`,
  `build`, `target`. Now read (they were skipped): under `third_party`, `vendored`, `site-packages`,
  `bower_components`. Instruction-file coverage is unchanged (the shared set is today's `backstop.SKIP_DIRS`).
- The `.env` walk stops after 5,000 folders (`MAX_FOLDERS`), silently; the backstop's `_cap_note` already warns.
  Both walks prune top-down and sorted, so they see the same folders. `_ENV_SKIP_DIRS` is gone;
  `backstop.SKIP_DIRS` and `MAX_FOLDERS` are names bound to `secrets.SKIP_DIRS` / `secrets.MAX_FOLDERS`.
- PostToolUse and PostToolUseFailure skip the backstop walk after a Bash command judged read-only.

## Why no output changes (lazy `.env` values)

Every string a hook emits passes `main.build_output`, which loads `secrets.output_env_values(root)` whenever an
answer holds text. Values are cached per process and cleared per dispatch, so loading later in the same hook gives
the same values. Changes: `scope.field_scrubber` loads on its first call; `expire._store` no longer passes
`env_values` (Store loads them when it saves); `written._scan` callers load them only when `_candidates(root)` is
non-empty. Not edited: `enforce.py`, `guard.py`, `store.py`.

## The read-only filter (`backstop.command_is_read_only`)

Walks unless all hold: no backtick, `$(`, `<(`, `>(`, parentheses, braces, heredoc `<<` or continued line; after
removing redirects to `/dev/null` and to a file descriptor no `>` remains; `guard._Bash(...).could_write()` is false;
every segment of `guard._Parsed` starts (unquoted, no path, no VAR= prefix) with a listed program used read-only. No
new splitter.

- ls, cat, head, tail, wc, grep, pwd, which, stat, echo, printf: write nothing (a redirect is rejected above).
- rg: `--pre` and `--hostname-bin` run a program, so they walk. file: `-C`/`--compile` writes a file, so it walks.
- git: only `status|log|diff|show` as the first argument (so `-c alias...` walks), no `--output*`, `--ext-diff`,
  `--textconv`; `branch` only with listing flags (`-a -r -v -vv --list -l --show-current --all --remotes
  --verbose`, `--sort=`, `--format=`), so `-D -d -m` and any branch name walk.
- find: `-delete -exec -execdir -ok -okdir -fprint* -fls` walk.
- sed: only `-n -E -r --quiet --silent --regexp-extended` and one script of the form `[addr]p|d|q|=` or
  `s/a/b/[gpiI0-9]`; `-i`, `-e`, `-f`, `-s`, and any `w`, `e` script walk.
- sort: `-o`, `--output`, `--compress-program` walk.
- Everything else walks: npm, make, pytest, `./x.sh`, xargs, env, sudo, interpreters, unknown words, `cd`.
- Not covered by the argument: a shell alias or function named like a listed program. `git status` refreshes `.git/index`
  (inside `.git`, which no walk reads).

Stop is not weakened and not made equal: a weak hit written by a command the filter misjudged is reported at the next
walking PostToolUse, or never (critique finding 3); the allow-list is why this is believed rare. Tested: a strong hit
written while `ls -la` skipped the walk is blocked at Stop.

## Tests: watched failing on main

Run against main's `solution/` (a scratch copy of `tests/` next to a symlink to main): 8 of 14 fail on main:
zero env walks on PreToolUse Read/Edit/Bash with no rules, UserPromptSubmit with no store, PreToolUse with a
non-matching rule, zero backstop walks for the read-only list, `build/.env` not read, the shared set and the
cap (two errors: no `secrets.SKIP_DIRS` on main), and the Stop test (it also asserts the skip). Pass on main as
guards: the one-walk tests for writers, other tools keep walking, `build/.env` not stamped (the backstop skipped
`build` already), both scrub tests.

## Mutations (prediction first)

1. Remove only the `>` check (`if False and ">" in ...`). Predicted: only `test_commands_that_can_write_walk_once`
   fails, on `ls >& f` (the parser ignores the target of `>&`, so `could_write` does not see it). Result: that one
   test failed on `ls >& f`. Reverted (diff against the saved file empty).
2. Remove the `>` check, the segment redirect check and the `could_write()` call (the whole redirection check).
   Predicted: the same test fails, first on `echo x > CLAUDE.md`. Result: as predicted. Reverted, diff empty. Finding:
   the redirect rules are redundant by design (three layers), so removing one layer alone fails only for `>&`.
3. `command_is_read_only` returns True always. Predicted: the writer-walks test fails; the Stop test stays green.
   Result: as predicted. Reverted.
4. `field_scrubber` loads `[]`. Predicted: the scrub test (rule text with an env value) fails. Result: it STAYED
   GREEN, because `build_output` scrubs the same value afterwards (the point of "why no output changes"). That test
   cannot see the scope change; I added `test_the_field_scrubber_reads_the_values_on_first_use_only` (laziness and
   scrubbing on the function itself). With the mutation again it fails; reverted, diff empty.

## Not done or to confirm

- Not done in this lane (out of the Owns list): the env walk still runs at PreToolUse/PostToolUse when a rule exists
  (`store.watch` rescan, and a rule being shown); guard's PreToolUse Edit walk; SessionStart's two walks.
- Only the owner can confirm: the read-only list's arguments (the words above), and that the extra `.env` locations
  read are acceptable.
- Timing noise is large; a quiet machine would give tighter numbers.
