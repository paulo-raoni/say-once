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
