# Audit: wrapper forms (branch fix/s8-wrapper-forms)

Executor: Sonnet. 2026-12-07. Two code commits (`fix(guard)`, `fix(enforce)`), tests in
`tests/test_s8_wrapper_forms.py` (18 tests, 74 forms and twins). Claims below; the diff wins.

## What was built
- One reader in `guard.py`: `strip_prefixes` (sudo, env, nice, nohup, command, exec, time,
  timeout, xargs, with the values of `-n`, `-s`, `-k`, `-u`, `-C`, the timeout duration),
  `shell_texts` (`bash|sh|zsh|dash|ksh [any options] -c [--] TEXT`, `eval ARGS`), `fed_texts`
  (here-string, heredoc to a shell or `cat <<E | sh`, literal `echo`/`printf` piped to a shell),
  `wrapped_texts` (all three). `_command_words` gained timeout and the option values, so the
  secret and store checks gain them too. `_nested_commands` now calls `shell_texts` (no second copy).
- `scope.split_pipeline` (new, public): a line's tokens with the separator kept, because the
  private `scope._tokens` is refused by `test_s8_cli_and_cycles`.
- `enforce._line_guard` reads Bash through `_bash_paths` (prefixes, inner texts, fed texts, depth 3
  = `guard.MAX_NESTING`), `_git_sub` (git -C/-c/--git-dir/--no-pager), `_find_removals`, rsync.
  `enforce._segments` is untouched.

## Visible result: the hook's answer, blocked line in CLAUDE.md (watched on main first)
All of these were ALLOWED on main (the 73 failing lines of the first run) and are DENIED on the branch:
| form | main | branch |
|---|---|---|
| `bash -c 'mv CLAUDE.md x'`, `sh -c`, `zsh -c`, `dash -c`, `bash -e -c`, `bash +e -c`, `bash -o pipefail -c`, `bash -lc`, `bash -c -- '...'`, nested `bash -c "sh -c '...'"` | allowed | denied |
| `eval 'rm CLAUDE.md'`, `eval rm CLAUDE.md` | allowed | denied |
| `timeout 5`, `timeout -s KILL 5`, `timeout --signal=KILL -k 2 5`, `sudo`, `sudo -u root`, `env FOO=1`, `env -i -u HOME`, `nice -n 5`, `nice -5`, `nohup`, `command`, `exec`, `time`, `xargs rm CLAUDE.md`, stacked prefixes | allowed (except `time`: see note) | denied |
| `git -C . rm`, `git -C . mv`, `git -c k=v rm`, `git --no-pager rm`, `git --git-dir=.git rm`, `git -C . restore` | allowed | denied |
| `find . -name CLAUDE.md -delete`, `-name 'CLAUDE*'`, `-iname`, `-path ./CLAUDE.md`, `-exec rm {} +`, `-exec mv`, `-execdir rm` | allowed | denied |
| `rsync /dev/null CLAUDE.md`, `rsync -a other.md CLAUDE.md`, `rsync --remove-source-files CLAUDE.md /tmp/x/` | allowed | denied |
| `echo '...' \| sh`, `\| bash`, `printf '...\n' \| sh`, `\| sudo bash`, `bash <<< '...'`, `sh <<< "..."`, `bash <<'E'`, `sh <<E`, `cat <<E \| bash`, `bash <<-E` | allowed | denied |
Secret check, `notes.txt` holding a token, copied into CLAUDE.md: `timeout 5 cp`, `timeout -s KILL 5 cp`,
`nice -n 5 cp`, `nice -n 5 bash -c`, `timeout 5 bash -c`, `sudo -u root cp`, `env -u X cp`,
`xargs -a notes.txt cat >> CLAUDE.md`, `echo '...' | sh|bash`, `printf ... | sh`, `bash <<<`, heredoc to
`bash`/`sh`, `cat <<E | sh`: allowed on main, denied on the branch.
Store guard: `timeout 5 rm -rf .say-once`, `nice -n 5 rm -rf .say-once`, `timeout -s KILL 5 mv`,
`bash <<< 'rm -rf .say-once'`, `echo '...' | sh`, bash heredoc, `eval 'rm -rf .say-once'`: allowed on
main (the `eval`, `nice`, `timeout`, here-string and heredoc ones; `bash -c`, `sudo`, `| sh` were
refused already), denied on the branch.
Regression only, already denied on main: `bash -e -c`, `bash +e -c`, `bash -o pipefail -c` in the secret
check (critique finding 1 holds). Note: the `time` prefix and `xargs rm CLAUDE.md` I did not
individually record failing on main; the run shows 73 failing lines in total.

## Benign twins (all allowed on main and on the branch, tested)
`bash -c 'npm test'`, `sudo apt-get update`, `timeout 60 npm test`, `git rm src/old.js`,
`find . -name '*.tmp' -delete`, `echo hi | sh`, `eval "$(ssh-agent -s)"`, `rsync -a CLAUDE.md /tmp/backup/`,
`find . -name CLAUDE.md`, `... -exec cat {} +`, `sudo cat CLAUDE.md`, `git -C . status`, `git -C sub rm
CLAUDE.md` (another folder's file), `bash -c 'cat CLAUDE.md'`, `timeout 5 cat CLAUDE.md`, `xargs rm old.txt`,
`nice -n 5 npm test`, `env FOO=1 npm test`, `curl -s example.com | sh`, `bash <<< 'echo hi'`, heredoc
`echo hi`, `cat <<E | bash` with `ls`, `git -C . log`, `rsync -a src/ /tmp/out/`, `find . -type f -empty
-delete`, `eval echo hi`; secret/store side: `timeout 5 cp other.txt CLAUDE.md`, `timeout 5 ls .say-once`,
`nice -n 5 cat .say-once/x`, `bash -e -c 'cat other.txt >> CLAUDE.md'`, `echo hi | sh -s`.
After the person types the unblock, `bash -c 'rm CLAUDE.md'` is allowed again (tested).

## Tests watched failing
First run on unmodified main source: 74 failures, 3 errors (the reader tests, no such function). After the
fix: 18 tests OK.
Mutation (guard.py `shell_texts`: only the word right after the shell is looked at for `-c`, so options
before `-c` are not skipped). Prediction written before: fails the new tests with options before `-c` in
the line guard and in the secret check, and the reader test; the prefix, git, find, rsync, fed-text and
benign tests stay green; critique said the #97 tests for `bash -e -c` would fail too.
Result: 7 failures, all in the new file (3 in `test_shell_dash_c`, 3 in
`test_options_before_dash_c_stay_read`, 1 in `Reader.test_shell_texts`). The #97 tests did NOT fail:
no #97 test exercises an option before `-c` apart from the glued `-lc`/`-ec`, which the mutation
leaves working. Finding: that case had no test on main; the new ones now cover it. Reverted with
`git checkout`; `git diff HEAD` empty afterwards.

## Gates
- `python3 -B tests/run_parallel.py`: 59 modules, 1357 tests, 0 failures, 24.6 s.
- `SAY_ONCE_TEST_NO_GIT=1`: 0 failures, 97 skipped, 24.2 s.
- `tests/run-py39` (docker): 0 failures, 102 skipped, 45.3 s.
- `./check`: All good.
- Timing, 10 KB commands through `solution/bin/say-once hook PreToolUse`, median of 7, main vs branch:
  plain 126 vs 124 ms, `bash -c` 117 vs 119, pipe plus heredoc 121 vs 125, names `.say-once` 120 vs 125.
  Within noise (other lanes were running).

## Left open, not done
- `docs/limits.md` not touched: no "README landed" line in TASK.md. The lines to change once it lands:
  the line-guard line (add `eval`, `timeout`, `sudo`, ... as read), the "guard reads a file" line (drop
  `bash -c`), the store line (`timeout 5 rm -rf .say-once` is now refused). Open forms to keep in it:
  `find ... -exec cp {} CLAUDE.md`, `find` with no `-name`/`-path` test, `find` with `!` negation,
  `echo CLAUDE.md | xargs rm`, `xargs -I{} rm {}`, `curl ... | sh`, `{ rm CLAUDE.md; }`, `! rm CLAUDE.md`,
  `rsync` into a folder holding the file, `stdbuf`, `ionice`, `doas`, `watch`, `sudo -e`, `$(...)`
  built paths.
- No form was stopped for refusing common benign commands.
- Conflict between task and contract: none found.
- Printf/echo text is read as a whole (`printf 'rm %s' CLAUDE.md` is read as `rm %s CLAUDE.md`, which
  is stricter, not exact).

## Landing review

Reviewer: Opus 5.5, fresh context, wrote none of this slice. 2026-12-07. Read TASK.md (Revision 1),
`critique.md`, this audit and `git diff origin/main..HEAD`. Method: about 300 commands through the
real PreToolUse hook (`solution/bin/say-once hook PreToolUse`, subprocess), once on a `git archive`
of origin/main and once on this branch, in three projects: a blocked CLAUDE.md line (the `Lifting`
setup, plus `sub/CLAUDE.md`, `sub_link -> project root`, `d/l -> d2`), and a plain project with a
token in `notes.txt` (secret check) and `.say-once/rules/` (store guard). Each attack form was then
run in real bash in a scratch git project, no hooks, with the fake token built at run time.

### Verdict: fix round

The line guard work is real and correct for the forms it names, and no new false positive was
found. Two things keep it from landing: a command of under 1 KB now makes the hook run for many
seconds (and 10 KB for minutes), on every Bash call in every project, and one store-guard form that
main refuses is now allowed.

### Findings

1. **Worst-case time is unbounded (blocker).** `fed_texts` takes a heredoc with no closing
   delimiter as running to the end of the command, does not skip lines it has already taken as a
   body, and each body is read again up to depth 3. `"ls\n" + "bash <<E\n" * N` through the hook,
   plain project (secret check, no gating): N=40 0.9 s, N=80 8.4 s; with a blocked line 1.5 s and
   12.4 s; at 10 KB (N=1100) the hook did not answer within 150 s on either setup; main answers in
   0.12 s. With a blocked line, `mv CLAUDE.md x\n` + the same ladder is refused by main at once and by
   the branch only after the long wait, and a hook killed for time lets the call through. The
   audit's timing used commands that do not hit this. Fix wanted: a heredoc body is the lines up to
   its delimiter, and those lines are not read again as top-level lines; bound the total work
   (each body read once, a cap on texts per call); add a test that the 10 KB ladder answers through
   the hook in well under a second.
2. **Store guard regression: `env -S rm -rf .say-once`.** Refused on main, allowed on the branch; in
   real bash it deletes the store. Cause: `_PREFIX_VALUED["env"]` holds `-S`/`--split-string`, so the
   reader skips `rm` as a value, then skips `-rf` as an option. `-S` takes the command itself. Fix
   wanted: drop `-S`/`--split-string` from the valued set and read their value as the start of the
   command (split on spaces); that also closes `env -S 'rm CLAUDE.md'` and `env -S 'rm -rf
   .say-once'`, open on main and the branch and both real deletions. Test all three.
3. **A NUL byte now fails open in more places.** `mv CLAUDE.md x; rsync a <NUL>`, `...; bash -c "rm
   <NUL>"`, `git -C <NUL> rm foo; mv CLAUDE.md x`, `find <NUL> -name x -delete; mv CLAUDE.md x`: main
   refuses, the branch allows, because `_real` raises on the NUL and `on_PreToolUse` returns None for
   the whole call. Main already fails open the same way for `mv CLAUDE.md x; rm <NUL>`. Likely not
   reachable (Python refuses a NUL in argv; how Claude Code spawns bash was not checked, it was not
   started). Fix wanted: `_real` never raises (a path it cannot resolve is kept as a hit, so the
   line guard fails closed), with a test for the `rm <NUL>` and `rsync` forms.
4. **Seven malformed git forms main refused are now allowed:** `git --git-dir rm CLAUDE.md`,
   `--work-tree`, `--namespace`, `--exec-path`, `--config-env`, `--super-prefix`, `git -c rm
   CLAUDE.md`. Real git does not remove the file with any of them (checked: file kept), so no code
   fix; say in this audit that "only stricter" holds in effect, not word for word.
5. **`git -C` through a link and `..` is missed.** `git -C d/l/.. rm CLAUDE.md` (`d/l` a link to
   `d2`) deletes the root CLAUDE.md in real git and is allowed on main and the branch: `_git_sub`
   applies `normpath` before the link is resolved. Fix wanted: join without `normpath` and let
   `_real` resolve it; test. `-C` to a link to the root itself is handled: `git -C sub_link rm`,
   `-C ./sub_link/`, `-C sub_link -C .`, `git -C sub rm ../CLAUDE.md` are refused and do delete in
   real git; `git -C sub rm CLAUDE.md` (another folder's file) stays allowed.
6. **Forms the task names that stay open.** The secret check does not read xargs's fixed arguments
   (`_Info` calls `_command_words` without `xargs=True`): `xargs cp notes.txt CLAUDE.md` copies the
   token in real bash and is allowed on both. `exec -a NAME` takes a value the reader does not skip:
   `exec -a foo rm CLAUDE.md` deletes and is allowed on both. Fix wanted: read xargs in the secret
   check (mind `_Info`'s raw-word alignment) and add `-a` for `exec`, or name both in the limits line.
7. **Audit nit.** `rsync /dev/null CLAUDE.md` does nothing in real rsync (it skips a non-regular
   file); keep it refused, but show `rsync -a other.md CLAUDE.md` as the example.

### Checked and fine
- Every form in the audit's table that I ran in real bash did what is feared (file gone or token
  copied), 41 line-guard forms, 13 secret forms, 9 store forms; `sudo` forms not run (no password).
- False positives: about 110 ordinary commands (sudo apt-get, timeout/env/nice npm test, xargs,
  find -delete/-exec, git rm/mv/-C/-c, rsync, curl|sh, echo|sh, heredocs to bash in CI-style
  scripts, eval "$(ssh-agent -s)") with a blocked line and in a plain project: none newly refused.
  Newly refused were only `find . -name '*.md' -delete -path './docs/*'` (really deletes CLAUDE.md)
  and `timeout 5 cp other.txt CLAUDE.md` with a blocked line (overwrites it, like plain `cp`).
- The unblock path is unchanged: `UNBLOCK_OK` is per rule id and read before any Bash parsing; the
  new reader only adds paths. Fuzzing `_bash_paths`, `fed_texts`, `wrapped_texts` and
  `bash_writes_store` with 60 000 random token strings raised nothing.
- `scope.split_pipeline` is additive; `_tokens` and `split_segments` are untouched; its one caller is
  `guard.fed_texts`.
- Mutation (reviewer, a different line from the executor's): `enforce._find_removals`, `acts =
  "-delete" in words or any(...)` to `acts = any(...)`. Predicted before: the 4 `-delete` subtests of
  `test_find_forms` fail, the 3 `-exec` ones and everything else stay green. Result: exactly those 4
  failures, 1357 tests otherwise green. Reverted with `git checkout`; `git status` empty and the line
  is back.
- `python3 -B tests/run_parallel.py`: 59 modules, 1357 tests, 0 failures, 24.4 s.

## Fix round

Executor: Sonnet, Revision 2 of TASK.md. Each item below is the landing review's finding of the same
number.

1. **Heredoc reader (blocker), closed.** `guard.fed_texts` now reads the input line by line once: a
   heredoc body is the lines up to its delimiter (an unclosed one runs to the end), and those lines
   are not read again as commands. A `guard.Budget` (64 texts, 64 KB, shared by every nesting level
   and by `shell_texts` results) bounds the whole command; past it the secret and store checks judge
   what they read, and `_line_guard` refuses a command that names a blocked file and was not fully
   read. Timings, in-process hook, blocked line set, ladder `ls` + `bash <<E` x N: old code N=40 1.14 s,
   N=80 and N=1100 did not finish (killed after 100+ s); new code 0.00 s (363 B), 0.00 s (723 B), 0.03 s
   (9.9 KB); with `mv CLAUDE.md x` first: 0.01 / 0.01 / 0.05 s, refused. Tests limit 1.0 s locally, 2.0 s
   when CI is set. (Through the subprocess hook in a plain project both old and new answer in 0.07 s:
   the slow path needs a session context.)
2. **`env -S`, closed.** `-S`/`--split-string` are no longer valued options; `_command_words` reads the
   value as the start of the command (also `-SSTR`, `--split-string=STR`, `-iS`). `env -S 'rm CLAUDE.md'`
   and `env -S 'rm -rf .say-once'` are refused; `env -S 'npm test'` allowed.
3. **NUL bytes, closed.** `enforce._real` never raises; a word it cannot resolve becomes `_UNRESOLVED`,
   which `_line_guard` treats as possibly the protected file. The review's four shapes (`rm`, `rsync`,
   `bash -c "rm ..."`, `git -C`, `find`) are refused behind `mv CLAUDE.md x`; `ls a<NUL>b` stays allowed.
4. **Also asked.**
   - `git -C d/l/..` through a link: closed. `_git_sub` joins without `normpath`, `_real` resolves links
     first; `git -C d/l rm CLAUDE.md` and `git -C d rm CLAUDE.md` (other folders) stay allowed.
   - `xargs cp SRC DEST` in the secret check: closed. `_Info` reads xargs's fixed arguments and
     `xargs -a FILE` counts as a source (the old `xargs -a notes.txt cat >> CLAUDE.md` test still holds).
   - `exec -a NAME cmd`: closed (`exec` valued option `-a`).
5. Finding 4 of the review (seven malformed git forms): no code change, as the review says; "only
   stricter" holds in effect. Finding 7: the example for `rsync` onto a blocked file is
   `rsync -a other.md CLAUDE.md`, not `rsync /dev/null CLAUDE.md`.

New tests: `FixRound` and `FixRoundHook` in `tests/test_s8_wrapper_forms.py`; 16 subtests fail on the
previous commit and pass now. Gates: `tests/run_parallel.py` 59 modules 1368 tests 0 failures;
`SAY_ONCE_TEST_NO_GIT=1` same, 0 failures; `tests/run-py39` 0 failures; `./check` all good.

## Re-review

Reviewer: Opus 5.5, fresh context, wrote none of this slice. 2026-12-07. Read TASK.md Revision 2, the
landing review, the fix round and `git diff 0917fc9..HEAD`. Method: about 230 commands through the
real PreToolUse hook, on a `git archive` of origin/main and of HEAD, in a plain project (token in
`notes.txt`, `.say-once/rules/`; subprocess hook) and a blocked-line project (in-process hook, as the
tests do). Each refused form, and each regression below, was then run in real bash in a scratch
project, no hooks, with the fake token built at run time.

### Verdict: not yet

The fix round closes everything the landing review asked for, fast, and adds no false positive. But
the new `Budget` makes the secret check judge less than main did: past the cap it stops reading
texts main read, and a token copy main refused is now allowed.

### Findings

1. **The cap lets a secret copy through that main refused (blocker).** In `_reading_verdict` the
   budget drops nested texts past 64 or past 64 KB, and nothing refuses when it is cut. Refused on
   main, allowed on the branch, and each copies the token into CLAUDE.md in real bash:
   - 70 distinct `bash -c 'true N'; ` then `bash -c 'cp notes.txt CLAUDE.md'`;
   - 70 distinct `eval true N; ` then `eval 'cat notes.txt >> CLAUDE.md'`;
   - one `bash -c 'true <66 000 x>; cp notes.txt CLAUDE.md'` (a single text over 64 KB is never
     read; 70 KB the same).
   Identical padding (`bash -c 'true'` x70) does not trigger it, because texts are deduplicated first.
   The same commands with the copy placed first (`bash -c 'cp ...'; ` + padding) stay refused.
   Fix wanted, as the brief says: when the budget is cut and the command could write an instruction
   file or touch `.say-once`, refuse (for the secret check, at least when the uncut text names a
   file a secret could reach, or simply on any cut). Add the three shapes above as tests.
2. **The store guard: no regression found.** `rm -rf .say-once` and a copy into `.say-once/rules/`
   past 70 distinct `bash -c`, heredocs, `echo | sh`, here-strings, 40 two-deep `bash -c`, and inside
   a 70 KB `bash -c`, stay refused on the branch (another path reads them). One cap bypass of the new
   reading: `eval 'rm -rf .say-once'` is refused alone on the branch (allowed on main) but allowed
   again after 70 distinct `eval true N;` (also allowed on main, so not a regression; the fix for 1
   closes it too).
3. **The line guard's cut fallback is a literal-name test.** Past the cap it refuses only when
   `claude.md` appears in the raw command, so `bash -c 'rm CLAUDE"".md'` and `bash -c 'rm CLAUDE\.md'`
   (refused alone on the branch) are allowed after 70 distinct `bash -c` pads, and a heredoc with
   `rm CLAUDE''.md` after 70 heredocs too. Main reads none of these wrappers, so not a regression; the
   fix for 1 should cover the line guard the same way (refuse on a cut when a blocked file could be
   named, not only when it is spelled whole).
4. **Two `env -S` shapes stay open (main too, real deletions):** `env -S '-i rm CLAUDE.md'` (the split
   words are not read again as env options) and `env -S "bash -c 'rm CLAUDE.md'"` (the split ignores
   quotes, so the `-c` text becomes `rm`). Not blocking; name them in the limits or close them.

### Checked and fine

- Hang shapes at 10 KB, plain and blocked, with and without `mv CLAUDE.md x` / `rm -rf .say-once`
  first: the unclosed ladder, nested unclosed heredocs, `$(bash <<F` inside heredocs, closed heredocs
  with `$(cat <<F ...)`, many `<<<` (also nested quoted), three-deep `bash -c`, `echo | sh` chains,
  `cat <<E | bash`, `<<-E`, mixed heredoc/here-string/eval lines, long pipes, `<<` repeated, nested
  `eval`. Branch: 0.03 to 0.08 s in-process, 0.11 to 0.18 s through the subprocess; every leading
  removal refused. Main answered these in the same time in this setup (its slow path needed the
  landing review's exact session shape).
- `env -S` (bare, quoted, glued, `--split-string=` and with a space, `-vS`, `-S 'FOO=1 ...'`), the
  four NUL shapes and `rm a<NUL>b`, `git -C d/l/..`, `d/l/../`, `-C d/l -C ..`, `xargs cp` (plain, `-n`,
  `-0`, `-t`, `--max-args=`, `-I{}`, `xargs sh -c`), `exec -a`, `exec -c -a`, `exec -l -a`: refused, for
  the line guard, the store guard and the secret check as each applies. Every one except `xargs -I{}`
  with empty input did the harm in real bash. Twins allowed: `env -S 'npm test'`, `env -S 'cat
  CLAUDE.md'`, `env -u X rm other.md`, `ls a<NUL>b`, `git -C d/l rm CLAUDE.md` (no harm in real git),
  `git -C d rm`, `git -C d/l/.. rm other.md`, `exec -a foo npm test`, `xargs cp other.txt CLAUDE.md`,
  `xargs cp notes.txt copy.txt`, `xargs rm old.txt`.
- False positives: 61 ordinary commands (npm, git incl. `-C` through the link, find -delete/-exec,
  rm -rf node_modules, pytest, docker, make, timeout/env/env -S/exec -a/nice/sudo prefixes, xargs,
  curl|sh, bash -c, eval "$(ssh-agent -s)", heredocs into bash/python/cat, loops, rsync, sed -i,
  reading `.say-once` and CLAUDE.md) in both projects: none refused on main or the branch.
- Mutation (a different line from the landing review's): `Budget.take`, `if self.texts <= 0 or
  len(text) > self.size:` to `if False:`. Predicted before: only
  `FixRound.test_a_cut_reader_refuses_a_command_naming_the_file` fails. Result: exactly that one,
  48 others green (`test_s8_wrapper_forms`, `test_s8_wrapper_speed`). Reverted with `git checkout`;
  `git status` empty, the line is back. No test covers the secret check under a cut (finding 1).
- `python3 -B tests/run_parallel.py`: 59 modules, 1368 tests, 0 failures, 24.3 s.

## Fix round 2

Executor: Sonnet, Revision 3 of TASK.md, after the re-review.

1. **Cap hit refuses (blocker), closed.** When the reader's budget is cut (more than 64 texts, or one
   text over 64 KB), `_reading_verdict` at depth 0 denies the command with "this command has too many
   nested commands (or one too long) to check for secrets. Split it into smaller commands". It applies
   whatever the command names. Tests (`FixRoundHook`): 70 distinct `bash -c` then the copy, 70 `eval`
   then the copy, one 66 KB `bash -c` ending in the copy, the `eval 'rm -rf .say-once'` pad, and 70
   `bash -c` then a benign `echo hi`: all refused with that message. Under the cap, 40 `bash -c 'echo N'`
   is allowed. The older `FixRound.test_a_cut_reader_refuses_a_command_naming_the_file` asserted that a
   cut command that does not name the file is allowed; Revision 3 decides the opposite, so that one line
   now asserts refused (a decision-driven change, not a loosening). Finding 3 (`CLAUDE"".md` past the
   cap) is covered by the same refusal.
2. **`env -S` shapes, closed.** After a split, the words are read again as `env` words, so
   `env -S '-i rm CLAUDE.md'` and `env -S '-i rm -rf .say-once'` are refused; quotes inside the string
   are honoured (`env -S "bash -c 'rm CLAUDE.md'"` refused, `env -S "bash -c 'echo hi'"` allowed).
3. **Mutation.** Neutered `if depth == 0 and budget.cut:` to `if False and ...`. Predicted first: only
   the new secret-check cut test (5 subtests) and the line-guard cut test's benign-command assertion
   fail; everything else green. Result: exactly those, 6 subtests in 2 tests. Reverted by editing the
   line back; the diff shows no `False and`.
4. Gates: `run_parallel` 59 modules 1371 tests 0 failures; `SAY_ONCE_TEST_NO_GIT=1` 0 failures;
   `tests/run-py39` 0 failures. Ladder timings unchanged from the Fix round (N=1100 in 0.03 to 0.05 s).

## Re-review 2

Reviewer: Opus 5.5, fresh context, wrote none of this slice. 2026-12-07. Read TASK.md Revision 3 and
the "README landed" line, "## Re-review" and "## Fix round 2", and `git diff 392ffc3..HEAD -- solution
tests docs`. The merge df9b95d brings only `docs/design.md` and `docs/limits.md` from main (its tree
for `solution/` and `tests/` equals 6806ffc); the slice's own change in the range is 6806ffc (guard.py,
the test file) and eaca81d (limits.md). Method: about 120 commands through the in-process PreToolUse
hook on a `git archive` of origin/main (a9862ca) and of HEAD (eaca81d), each in a plain project (token
in `notes.txt`, `.say-once/rules/`) and a blocked-line project.

### Verdict: land

Nothing main refuses is allowed on the branch. The cap refusal hits no plain heredoc file write, no
`python - <<EOF` script and no generated data, at any size tried (up to 120 KB).

### Findings

1. **Only stricter than main: confirmed.** Across every probe, no command refused on main is allowed
   on HEAD. The predecessor's shapes are all refused with the new message: 70 `bash -c` then the copy,
   70 `eval` then `cat >>`, one 66 KB and one 70 KB `bash -c` ending in the copy, the `eval 'rm -rf
   .say-once'` pad, 70 heredocs then a heredoc copy, and in the blocked project `CLAUDE"".md`,
   `CLAUDE\.md` and `CLAUDE''.md` (heredoc) past 70 pads.
2. **Cap boundaries are exact.** 64 nested texts are read (63 pads plus the copy: refused for the
   secret, as it should be; 64 benign: allowed); 65 are refused unread. A text of 65 536 bytes is read
   and 65 537 is refused. The same holds for a mix: 32 heredocs plus 32 `bash -c` is allowed, plus 33
   refused, and 40 heredocs plus 30 `bash -c` then a heredoc copy is refused.
3. **The size cap is the total, not per text (minor, docs).** `Budget.size` is shared, so two
   `bash -c` texts of 32 767 bytes each are refused, while two of 32 766 are allowed. Revision 3,
   Fix round 2 and the new limits.md line all say "one over 64 KB"; the code is stricter than that.
   Not blocking. The wording to fix later: "more than 64 inner commands, or more than 64 KB of them".
4. **What the cap newly refuses from ordinary commands.** No plain file write: `cat > f.py <<'EOF'`
   of Python source at 10, 30, 60, 70 and 120 KB, and `cat > run.sh <<'EOF'` of a shell script full of
   `bash -c`, `eval`, `sh -c`, pipes and inner heredocs at 10 to 70 KB, are all allowed (a body that
   no shell reads is never counted). Also allowed: `python3 - <<'EOF'` at 10 to 70 KB, `python3 -c`
   at 70 KB, CSV through a heredoc or `printf` at 70 KB, two 40 KB heredoc writes in one command, a
   `git commit -m "$(cat <<'EOF' ...)"`, a `for` loop of `bash -c`, `find -exec sh -c`. Newly refused,
   both by Revision 3's decision: (a) a script fed to a shell (`bash <<'EOF'`, `cat <<'EOF' | bash`,
   `bash -c '...'`) of more than 64 KB (60 KB still allowed); (b) a fed script with 64 or more
   `bash -c`/`eval`/`sh -c` lines of its own, which a 20 KB generated setup script reaches. Neither
   is a plain heredoc writing a source file, so no blocker.
5. **`env -S`: closed, twins allowed.** `env -S '-i rm CLAUDE.md'` and `env -S "bash -c 'rm
   CLAUDE.md'"` are refused in the blocked project, and `env -S '-i rm -rf .say-once'` and
   `env -S "bash -c 'rm -rf .say-once'"` by the store guard (all four allowed on main). Twins allowed:
   `env -S '-i rm other.md'`, `env -S "bash -c 'rm other.md'"`, `env -S "bash -c 'echo hi'"`,
   `env -S '-i npm test'`, `env -S '-i rm -rf build'`, `env -S "bash -c 'cp other.txt c.txt'"`.
6. **The changed assertion is in this slice's own file.** `tests/test_s8_wrapper_forms.py` is added
   by 66e60c2 on this branch and is not on origin/main. The one changed line
   (`self.allowed(many + "echo done\n")` to `self.refused(...)`) follows Revision 3's decision.
7. **docs/limits.md is true,** checked command by command: the line guard refuses `ln -s CLAUDE.md
   AGENTS.md`, and every form the new line names (`bash -c`, `eval`, `env -S`, `sudo`, `timeout`,
   `nice`, `exec`, `xargs rm CLAUDE.md`, here-string, heredoc, `echo ... | sh`, `git rm`, `git -C`,
   `find -delete`, `rsync`) is refused; `rm -rf .say-once<NUL>` is still allowed, as the NUL line
   says, and `rm CLAUDE<NUL>.md` refused; `timeout 5 rm -rf .say-once` is now refused, so dropping it
   from the groupings line is right, and `!`, `coproc`, `{ ...; }`, `${ ...; }`, `curl | sh` and
   `.say-once*` are still allowed, as listed. One gap not listed and open on main too:
   `echo CLAUDE.md | xargs rm` (names fed on standard input) is allowed. Minor; only finding 3 is a
   wording inaccuracy.

### Mutation

A different line from both earlier ones: in `_command_words`, `words = ["env"] + parts + words` to
`words = parts + words`, on the `git archive` copy of HEAD, not in the worktree. Predicted before:
exactly `FixRound.test_env_split_string` and `FixRoundHook.test_env_split_string_shapes` fail (the
`-i` shapes), the other 50 of `test_s8_wrapper_forms` and `test_s8_wrapper_speed` stay green. Result:
exactly those 2 failures, 52 run. Reverted; `diff` of the copy against `git show HEAD:` is empty and
the worktree status was empty throughout.

### Gates and processes

- `python3 -B tests/run_parallel.py`: 59 modules, 1371 tests, 0 failures, 0 errors, 2 skipped, 24.6 s.
- `pgrep -af say-once`: two shells in the main checkout, `gh pr checks` and `gh run watch` loops on
  CI runs, from another session (not this lane's executor); left running. `pgrep -af run_parallel`:
  none.

## Revision 4

- Change: `enforce._real` returns `_UNRESOLVED` for any word holding a NUL before `realpath` is called; `guard.resolved` returns the path as written on a NUL, explicitly, instead of relying on `realpath` raising. Merged `origin/main` first.
- Not changed, same reliance: `guard.Guard._candidates`, `guard` lines using `realpath` on joined words, `enforce._line_guard` Write/Edit `file_path` and `scope.relpath_of`. On 3.9.13 these return a NUL path that matches no protected file (no raise, no false match); only the Bash word path in `_real` fed an allow, so only it needed to fail closed.
- Check: new test `test_nul_path_refused_when_realpath_does_not_raise` (realpath and islink patched to the 3.9.13 behaviour). With the `_real` check disabled it fails ("allowed: 'rm \x00'"); restored, it passes. Mutation reverted.
- Gates: suite 1372 tests OK (2 skipped); `./check` all good.

## Revision 5

- Change: `enforce._real` also returns `_UNRESOLVED` when the folder (`cwd`, from `cd`, `pushd`, `git -C`) holds a NUL. All `_real` callers pass the joined folder through it; `guard` joins (`_candidates`, `_bases`) yield a NUL path that matches nothing and the verdict comes from `_real`.
- Test: the NUL test now emulates 3.9.13 faithfully (NUL path made absolute without raising, real `realpath` otherwise) and runs every listed input, plus `git -C \0 rm foo`, as refused on current Python and under the emulation; `ls a\0b` allowed in both.
- `guard.resolved` NUL check removed: no test could fail without it (mutation left all green), so no untested code.
- Mutation: with the cwd part of the check disabled, 8 emulated subtests fail (the git -C, cd and pushd forms); reverted, all pass.
- Gates: suite and `./check` green.
