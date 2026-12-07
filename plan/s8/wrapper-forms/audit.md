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
