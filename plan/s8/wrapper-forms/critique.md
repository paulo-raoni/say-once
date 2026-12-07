# Critique: wrapper forms (TASK.md)

Model: Opus 5.5 (fresh context, did not write the task). Date: 2026-12-07.
Method: read `enforce.py`, `guard.py`, `scope.py` on origin/main (484691c); read the README lane's
audit from `.worktrees/readme-final` (branch not pushed); ran every listed form through the real
PreToolUse hook (`solution/bin/say-once hook PreToolUse`, subprocess, JSON on stdin) on a
`git archive` copy of origin/main, once with a written rule blocked (the `Lifting` setup of
`tests/test_written_rules.py`) and once in a plain project with `notes.txt` holding a token. The
scratch copy was removed afterwards.

## Verdict: accept with changes

The line-guard half is accurate and is the real job. The secret-check half overstates what is open
(one listed form is already closed) and leaves two decisions to the executor that the task should
make. Fix findings 1 to 6 in the task before dispatch; the rest are advice.

## Findings

1. **One claim is false: `bash -e -c` and options before `-c` are already read by the secret check
   on main.** `guard._nested_commands` (guard.py:1453) scans every word after the shell for
   `_SHELL_C`, so `bash -e -c`, `bash +e -c` and `bash -o pipefail -c` with
   `cat notes.txt >> CLAUDE.md` inside are all refused on main (checked through the hook).
   `plan/status.md` "Known Bash forms" is stale on this point. Drop it from "Why" and item 3, or turn
   it into a regression test only; "watched failing on main first" cannot hold for it.

2. **The secret-check forms that really pass on main** (checked through the hook, `notes.txt` holds
   a token): `timeout 5 bash -c '...'`, `nice -n 5 bash -c '...'`, `timeout 5 cp notes.txt
   CLAUDE.md`, `timeout -s KILL 5 cp ...`, `echo '...' | sh`, `echo '...' | bash`, `bash <<< '...'`,
   `bash <<'E'` heredoc, `sh <<E` heredoc. `nice -n 5` passes because `_command_words`
   (guard.py:274) skips `-n` and then takes `5` as the program: the shared reader must take the
   value of `nice -n`, `timeout -s/-k`, `sudo -u` etc. Also open and not in the task: `find ...
   -exec cp {} CLAUDE.md \;` and `xargs -a list cat >> CLAUDE.md`; leave them out, but say so
   in the limits line rather than letting the docs imply `find -exec` is closed.

3. **Line-guard claims are true; the table on main.** `_line_guard` is at enforce.py:723 and reads
   segments from `scope.split_segments` via `_segments` (enforce.py:389), which strips no wrapper.
   Refused on main: plain `mv`, `git mv`, `\rm`, `(rm CLAUDE.md)`. Allowed on main (all confirmed):
   `bash -c`, `sh -c`, `bash -e -c`, `bash -o pipefail -c`, `eval`, `timeout 5`, `sudo`,
   `sudo -u root`, `env FOO=1`, `nice -n 5`, `nohup`, `command`, `exec`, `time`, `xargs rm CLAUDE.md`,
   `echo CLAUDE.md | xargs rm`, `git -C . rm`, `find -delete`, `find -exec rm {} +`,
   `rsync /dev/null CLAUDE.md`, `rsync --remove-source-files CLAUDE.md x`, `| sh`, `bash <<<`,
   heredoc to bash, `{ rm CLAUDE.md; }`, `! rm CLAUDE.md`. All benign twins in item 4 are allowed
   on main.

4. **Decide the pipe and heredoc forms for the line guard too.** Item 2 says the line guard reads
   "every form the shared reader yields", item 3 adds `| sh`, `bash <<<` and heredocs to the secret
   check only. As written, `echo 'rm CLAUDE.md' | sh` and `bash <<< 'rm CLAUDE.md'` stay open for
   the line guard. Either put the three forms in the shared reader (both checks gain them) or state
   that the line guard leaves them and keep them in the limits line. Note that
   `scope.split_segments` drops heredoc bodies, so the line guard must get them from the raw text
   via the shared reader, not from its segments. Recommendation: in the shared reader, bounded as
   in finding 7; it is the same code either way.

5. **Name the store guard's position.** guard.py's `_command_words` already serves the store guard
   (guard.py:324, 700, 1091). If the shared reader replaces it, as "no copy of the logic in two
   places" implies, the store guard changes too: on main `timeout 5 rm -rf .say-once`,
   `nice -n 5 rm -rf .say-once` and `bash <<< "rm -rf .say-once"` pass it (checked), while
   `bash -c`, `sudo` and `| sh` are refused. Say in the task that the store guard gains the new
   prefixes through the same reader (stricter only, nearly free), test it, and update the limits line
   at `docs/limits.md` "The guard and the shell" (`timeout 5 rm -rf .say-once`). Silently changing it
   is the worse outcome.

6. **docs/limits.md collides with the README lane.** `docs/s8-readme-final` (unpushed, in
   `.worktrees/readme-final`) rewrites exactly the two limits lines this task must change (the
   line-guard line, adding `eval` and `timeout`, and the "guard reads a file" line, dropping
   `bash -c`). Two lanes in flight on one file break C-49. Order them: land the README lane first and
   branch this one from that main, or have this lane leave `docs/limits.md` alone and land its lines
   after. "Read the README branch's version first" does not avoid the conflict.

7. **Bounds that keep benign commands allowed** (to write into the task, each with a twin test):
   - Prefixes: strip `sudo` (with `_SUDO_ARG_OPTIONS` values), `env` (`-u NAME`, `-i`, `NAME=v`;
     `-C dir` changes cwd, so apply it or treat the call as touching its operands anyway),
     `timeout` (`-s SIG`, `-k DUR`, `--signal=`, `--foreground`, `--preserve-status`, then the
     duration), `nice` (`-n N`, `-N`, `--adjustment=N`), `nohup`, `command`, `exec`, and keep
     `time` (already in `_PREFIX_WORDS`; dropping it would loosen the store guard). `command -v X`
     is a lookup; stripping it can refuse `command -v rm CLAUDE.md`, harmless and rare, accept it.
     None of these cause a false positive on ordinary commands, because the line guard refuses
     only a call that names the blocked file's path.
   - `xargs`: fixed arguments only (`xargs rm CLAUDE.md`); `echo CLAUDE.md | xargs rm` and
     `xargs -I{} rm {}` stay open and go in the limits line. Reuse `_XARGS_FLAGS`/`_XARGS_VALUED`.
   - `git`: parse the global options `-C dir` (apply it to cwd), `-c k=v`, `--git-dir=`,
     `--work-tree=` before the subcommand; `_shell_removals` today takes `.` from `git -C .` as the
     subcommand.
   - `find`: refuse only when `-delete`, `-exec/-execdir rm|mv|unlink|shred` is present, a start
     path is the file's folder or above it, and a `-name`/`-iname`/`-path`/`-wholename` pattern
     fnmatch-matches the file. A find with no name predicate passes (`find . -type f -empty
     -delete`, `find . -mtime +30 -delete`, which do not touch a non-empty CLAUDE.md) and is
     named in the limits line. Twin: `find . -name '*.tmp' -delete`.
   - `rsync`: refuse when the file is the last operand (destination) or is a named source with
     `--remove-source-files`; a folder that contains it is not followed (same as `rm -r` today).
     Twin: `rsync -a CLAUDE.md /tmp/backup/`.
   - `| sh` / `| bash`: read the piped text only when the producer is a literal `echo`/`printf`
     (or `cat` of a heredoc); an unknown producer (`curl ... | sh`) is never refused for that
     reason. Gate the read on the whole command naming an instruction file or `.say-once`, as
     `_substitutions` does, so commands that name neither pay nothing.
   - `eval "$(ssh-agent -s)"`: the eval text holds no protected name; allowed (checked on main).

8. **Where the reader lives: guard.py is feasible and does not couple badly.** guard.py imports only
   `secrets`; enforce.py does not import guard today, and importing it creates no cycle. Both callers
   can feed it plain unquoted word lists (`scope.split_segments` tokens on one side,
   `unquote(w[0])` words on the other): one function that strips prefixes, one that returns the inner
   texts of `-c`/`eval`/here-string/heredoc/literal pipe. Each caller re-parses an inner text with its
   own splitter and its own depth bound (3). Apply it inside `_line_guard` only, not in
   `enforce._segments`, which also feeds saved-rule checks (enforce.py:553); changing `_segments`
   would change strikes and reminders for saved rules, which is outside this slice.

9. **Nothing material is built beyond the exit**, once finding 1 is dropped. `rsync
   --remove-source-files` and `nice` are thin; keep them. Do not add `stdbuf`, `ionice`, `doas`,
   `watch` or `sudo -e`; list them in the limits line if at all.

10. **Time: about 4 hours is tight but doable if ordered.** Line guard first (reader for prefixes and
    `-c`/`eval`, git globals, find, rsync, tests through the hook): about 2 hours. Secret check and
    store guard through the same reader plus here-string, heredoc and literal pipe: about 1.5 hours.
    Docs, timing, mutation: 30 to 60 minutes. Write the cut line into the task: if time runs out,
    land the line-guard part and record the pipe and heredoc forms as open. Note that
    `plan/status.md` marks the secret-check forms "for a follow-up slice after the freeze only if
    the owner treats them as fixes"; that is session text, not an owner decision (O-10), so it does
    not forbid them, but the owner should know the slice takes them before the freeze.

11. **Mutation prediction must count #97's tests.** Neutering the shared reader's option skip before
    `-c` will now also fail the existing #97 tests for `bash -ec`/`bash -e -c` reading in guard.py,
    not just the new ones. The written prediction should name both sets; otherwise "too many
    failures" will be misread.

12. **Smaller points.** `git rm src/old.js` and `echo hi | sh` twins are fine. Add the twins
    `rsync -a CLAUDE.md /tmp/backup/`, `find . -name CLAUDE.md` (no action),
    `find . -name CLAUDE.md -exec cat {} +`, `sudo cat CLAUDE.md`, `git -C . status`, all allowed on
    main. `{ rm CLAUDE.md; }` and `! rm CLAUDE.md` also pass the line guard on main and are not in
    the task: leave them, and keep them in the limits line.
