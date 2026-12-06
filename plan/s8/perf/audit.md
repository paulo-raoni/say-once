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

## Landing review

Reviewer model: Opus 5.5 (claude-opus-5-5), a fresh context that did not write the lane. Read: TASK.md with both
revisions, the critique, this audit, and `git diff 78cda12..HEAD`.

### What I ran and saw

- Scope: the diff touches only owned files (`secrets.py`, `scope.py`, `expire.py`, `backstop.py`, `written.py`,
  the new `tests/test_s8_perf.py`, this audit). No existing test changed. Build items 1-3 and both revisions are
  implemented as written: one skip set (`secrets.SKIP_DIRS`, today's backstop set), one cap, lazy
  `field_scrubber`, `written._env_values`, `expire._store` without eager values, and an allow-list built on
  `guard._Parsed` / `guard._Bash` with no new splitter. Revision 2's attack list is in `ATTACKS`.
- Lazy `.env` values: no output change found. `Store.env_values` loads on first use with the same
  `load_env_values` (same per-dispatch cache); `written._env_values` returns `[]` only when there is no
  candidate file, so there is nothing to scrub; every emitted string still passes `main.build_output`, which
  loads `output_env_values` whenever an answer holds text.
- Mutation (mine, a line the executor did not touch). Prediction written first: removing `"-delete"` from
  `backstop._FIND_ACTIONS` fails exactly one test, `test_s8_perf.BackstopWalk.test_commands_that_can_write_walk_once`,
  on `PostToolUse: find . -delete`; everything else stays green. Result: 894 run, exactly that failure with that
  message. Reverted with `git checkout`; `git status --short` empty afterwards.
- Gates: `python3 -B -m unittest discover -s tests` 894 OK (1 skipped), 39.7 s wall. No-git run OK (74 skipped).
  `tests/run-py39` OK (77 skipped). `claude plugin validate solution` passed with warnings. `./check` all PASS.
  `git merge-tree --write-tree origin/main HEAD` clean (origin/main is still 78cda12).
- Secrets: the diff holds no credential; the test value is a made-up plain phrase.
- End-to-end, all 23 tests on each model, run by module name (see finding 7 for why not `discover`):
  - Sonnet: 20 pass. `test_s1_remember` failed once because the model answered in Portuguese (the content was
    right) and passed on rerun. `test_s6_tidy.test_switch_from_npm_to_pnpm` and
    `test_s8_jobs23.MergedPrEndsTheRule` fail, and fail the same way on a clean export of main 78cda12: not
    this lane.
  - Opus: 22 pass. `test_s6_tidy.test_switch_from_npm_to_pnpm` fails, and fails on main too.

### Findings

1. **High: `sort` writes through an abbreviated long option.** `command_is_read_only` returns True for
   `sort --o=CLAUDE.md a.txt` and `sort --outp=CLAUDE.md a.txt`; GNU `getopt_long` accepts unique prefixes, and both
   commands wrote CLAUDE.md in a scratch folder. The same holds for `sort --comp=PROG a.txt` (runs PROG when sort
   spills to disk). The check only looks for `--output` / `--compress`. Per revision 1, take `sort` off the list
   (or walk on any `sort` long option).
2. **High: `sed -i` after the file, and abbreviated.** True for `sed s/a/b/ CLAUDE.md --in-pl` and
   `sed s/a/b/ CLAUDE.md --i`. GNU sed permutes options, so both edited CLAUDE.md in place. `_args_read_only`
   stops reading at the first file, and `guard._SED_INPLACE` matches only `--in-place` spelled out. Take `sed`
   off the list, or reject any word starting with `-` after the script.
3. **Medium: `>&` followed by a word that starts with a digit or `-`.** True for `ls >&1/../CLAUDE.md` (and
   `>&-/../CLAUDE.md`, `>&1"/../CLAUDE.md"`). Bash treats `>&WORD` as a file redirect of stdout and stderr when
   WORD is not only digits or `-`; with a folder named `1` it wrote CLAUDE.md. `_NULL_REDIRECT`'s
   `\d*>&(?:\d+|-)` has no end lookahead, so it strips `>&1` and leaves no `>`, and `guard._Parsed` drops the target
   of a `>&` token, so `could_write()` misses it too. Any folder whose name starts with a digit (`2024-notes/`)
   is enough. Fix: add `(?=$|[\s;&|])` after the fd number, and a test.
4. **Low: `file --comp`.** True for `file --comp -m x`; the abbreviation of `--compile` writes `x.mgc`. That
   cannot be an instruction file, but the audit says compile walks. Reject `--c*` or take `file` off.
5. **Low: git runs programs from config by default.** `git diff`, `git log -p` and `git show` run
   `diff.external` and textconv drivers without `--ext-diff` / `--textconv`, and `git status` runs
   `core.fsmonitor`. It needs an earlier write to `.git/config` (a Write there does not walk). Stop remains the
   backstop of record; say so in the audit's argument, or accept it in writing.
6. **Informational, pre-existing on main, outside this lane:** `guard.bash_writes_instruction` also returns
   False for findings 1-3 (`sort --o=CLAUDE.md`, `sed ... --in-pl`, `echo hi >&1/../CLAUDE.md`), so guard's
   PreToolUse secret-copy check misses them as well. A separate follow-up for guard.
7. **Informational, pre-existing:** `python3 -B -m unittest discover -s tests/e2e` (the form in the review brief)
   stops with an ImportError: `tests/test_s8_decisions.py` and `tests/e2e/test_s8_decisions.py` share a module
   name. Running modules by name, or `discover -s . -t .` from `tests/e2e`, works.
8. **Informational, pre-existing:** `test_s6_tidy.test_switch_from_npm_to_pnpm` (both models) and
   `test_s8_jobs23.MergedPrEndsTheRule` (Sonnet) fail on main 78cda12 too.

### Verdict

**Fix.** Findings 1-3 are commands that the allow-list calls read-only and that do write an instruction file, which
revision 1 says to take off the list. Add each as an attack test (watched failing first), then this lane can land.
Everything else (the walk counts, lazy loading, the shared skip set, gates, e2e) holds up.

## Fix round (Revision 3)

Model: Sonnet 5.5. Reviewer's commands added as attack tests (all eight were wrongly read-only before the fix;
checked against the previous commit):
`sort --o=CLAUDE.md x`, `sort --outp=CLAUDE.md x`, `sort --comp=PROG x`, `sed s/a/b/ CLAUDE.md --in-pl`,
`sed s/a/b/ CLAUDE.md --i`, `ls >&1/../CLAUDE.md`, `file --comp x`, `file -C x`. The test loop stops at its first
failure; on the old code the first (`sort --o=...`) failed in the real test, the rest were checked in a probe.

- `sort`, `sed` and `file` are off the list: they always walk. (GNU accepts unique prefixes of long options and
  reads options after file names.) The sed script whitelist is removed.
- `>&` is a no-write redirect only as `>&N` or `>&-` followed by the end of the word; `>&1/../x` is a write.
- Known limit (accepted): a git config driver, `core.fsmonitor` or an alias in `.git/config` can make a listed
  `git` command run a program; that needs an earlier write to `.git/config`, and Stop still catches the result.
- Gates again: unittest 894 OK; no-git OK; run-py39 OK; plugin validate passed; ./check all PASS.

## Re-review after the fix round

Reviewer model: Opus 5.5 (claude-opus-5-5), the same landing reviewer; I did not write the fix. Read
`git diff 45d71c6..HEAD` (3d07fb4) against Revision 3.

### Findings 1-5 against the diff

1. `sort`: off the list (`_CHECKED_PROGRAMS` is now `git`, `find`; its argument check is gone). The three
   commands are attack tests. Closed.
2. `sed`: off the list, and its script allow-list is gone. Both commands are attack tests. Closed.
3. `>&`: `_NULL_REDIRECT` now accepts `>&N` / `>&-` only when the end of the word follows. My probe: walks for
   `ls >&1/../CLAUDE.md`, `ls >&-/../CLAUDE.md`, `ls >&1"/../CLAUDE.md"`, `ls >&1-x` (bash writes a file `1-x`,
   confirmed), `ls 2>&1-`, `ls >&1>x`. It still skips `ls 2>&1|cat`, `ls >&-`, `ls >&1&`. Closed. Only the first
   form is a test; the other two pass in my probe (nit, finding R2).
4. `file`: off the list; `file --comp x` and `file -C x` are attack tests. Closed.
5. Git config drivers and fsmonitor: recorded as an accepted known limit in the fix-round section. Closed as
   decided by the author.

### Attack on the narrowed list

Remaining programs: ls, cat, head, tail, wc, grep, rg, pwd, which, stat, echo, printf, and git
(status/log/diff/show/branch) and find with checks. Probed, all correct: `git diff --ou=` (git: ambiguous),
`git log --outp=` and `git show --outpu=` (git rejects abbreviated long options here: "unrecognized argument",
checked for real), `git show --output=` walks, `find . -fprintf|-fls|-ok` walk, `find -D exec .` skips (a debug
option, reads only), `rg --pre=` and `--pre-glob` walk, `cat 0<>CLAUDE.md` walks, `ls >|/dev/null` walks,
`ls '>' x` walks, `exec >CLAUDE.md` on a second line or after `;` walks. No command I tried skips the walk and writes
a file.

### What I ran

- Prediction first: changing the `git branch` check in `_args_read_only` to `return True` fails exactly
  `test_commands_that_can_write_walk_once` on `PostToolUse: git branch -D x`, and nothing else. Result: 894 run,
  exactly that one failure. Reverted with `git checkout`; `git status --short` empty afterwards.
- Gates on 3d07fb4: unit suite OK (1 skipped), 38.8 s; no-git OK (74 skipped); `tests/run-py39` OK (77 skipped);
  `claude plugin validate solution` passed with warnings; `./check` all good.
- origin/main is 5c70c55. `git merge-tree --write-tree origin/main HEAD` clean. On that merge, in a scratch
  detached worktree: 902 tests OK (1 skipped) in 38.8 s, and the no-git run OK. Worktree removed; `git worktree list`
  no longer shows it.
- Live tests, Sonnet only (the fix touches only the filter, no hook output): `test_s1_remember`,
  `test_h1_hardening` (2), `test_h3_block`: 4 OK.
- Secrets: none in the fix diff.

### New findings

- R1. Low, not verified: `rg` is not installed here, so I could not show that rg rejects abbreviated long
  options (`--pr=PROG`). rg's argument parser is not known to accept them, but I did not confirm it.
- R2. Nit: two of the finding-3 forms (`>&-/../CLAUDE.md`, `>&1"/../CLAUDE.md"`) and a positive case for
  `>&N` (`ls 2>&1 | cat` stays read-only) are not in the tests. All three behave correctly today.

### Verdict

**Land.** Findings 1-4 are fixed and tested, 5 is recorded as an accepted limit, and R1-R2 do not block.
