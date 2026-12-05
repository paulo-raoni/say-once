# Audit: readme-3

Model: Claude Sonnet 5.5. Every probe ran through `solution/bin/say-once hook PreToolUse` in a scratch git project, against main 8ca61c2 code.

## Changes (README.md only)
1. Guard opening line: "refuses any command that could change `.say-once/`" became "refuses the common ways to change `.say-once/`". Reason: allowed probes below.
2. Example "a commit message that quotes `rm -rf $(echo .say-once)`" became "holds `$(rm -rf .say-once)`". The old example is ALLOWED by the guard (the substitution only holds `echo .say-once`, a reader); the new one is refused.
3. Known limits: added `eval`/`source`, globs, planted program on PATH, and the wrapper/grouping forms; said nothing undoes a deletion in `.say-once/`.

## Sentences checked and probes
- File tools write `.say-once/rules/x.md` (Write): refused. Bash write `echo hi > .say-once/x`, `rm -rf .say-once`, `cd`, `chmod`, `touch`, `tee`, `sed -i`: refused.
- python3 -c, node -e, perl -e, ruby -e naming `.say-once`: refused.
- `find .say-once -exec cat {} \;`: allowed; `-exec rm`, `-delete`, `-exec sh -c`: refused.
- `find .say-once | xargs rm`: refused (also after a heredoc and after a comment); `| xargs cat` and `cat .say-once/x | grep a | wc -l`: allowed; `| tee`, `| sh`: refused.
- `$(...)`, backticks, `<(...)`, `( ... )` writers refused, including inside a commit message (`git commit -m "$(rm -rf .say-once)"`, `"x (rm -rf .say-once) y"`). `git commit -m "rm -rf $(echo .say-once)"`: allowed (the README example was wrong).
- Instruction files: Write to CLAUDE.md without a secret allowed, with a token refused; `echo a > CLAUDE.md` allowed; `echo $HOME > CLAUDE.md`, `cat .env > CLAUDE.md`, token write: refused; `echo <token>; cat CLAUDE.md`: refused.
- Known limits already true: `echo <token> | base64 | sh` allowed.
- Allowed, now stated: `timeout 5 rm -rf .say-once`, `! rm -rf .say-once`, `coproc rm -rf .say-once`, `{ rm -rf .say-once; }`, `${ rm -rf .say-once; }`, `rm -rf .say-once*`, `eval "rm -rf .say-o""nce"`, `bash -c "rm -rf .say-o""nce"`, `source ./x.sh`, `planted-cleanup`.
- Untouched, not probed: scrubber, backstop and store watcher sentences (outside guard.py).

## Gates
`./check` passes. Secret search over the diff: only prose, no secret (the check's no-secrets gate passed).

## Landing review

Reviewer model: Claude Opus 5.5. Read TASK.md, this audit and `git diff main...HEAD` (e42619e).
Every probe below ran through `solution/bin/say-once hook PreToolUse` with a full payload
(session_id, hook_event_name, cwd, tool_name, tool_input) in a scratch git project, 68 probes.

Verdict: **rework**.

Findings:
1. Understated limit (blocking). The new sentence "a disguised command (`bash -c` or `eval` with a
   built string, ...)" implies a plain `eval` is refused. It is not: `eval rm -rf .say-once`,
   `eval 'rm -rf .say-once'` and `eval "rm -rf .say-once"` are all allowed (only a redirect into
   the store, `eval "echo hi > .say-once/x"`, is refused). A plain `bash -c "rm -rf .say-once"` and
   `sh -c '...'` are refused, so "with a built string" is right for `bash -c` only. Suggested
   wording: "`eval` with any string, `bash -c` with a built string". The audit missed it because it
   probed `eval` only with a built string.
2. New commit-message example confirmed: `git commit -m "$(rm -rf .say-once)"` and
   `git commit -m 'x $(rm -rf .say-once) y'` refused; the old example `rm -rf $(echo .say-once)` is
   allowed, so the old sentence was false and the change is right.
3. Every listed allowed form confirmed allowed: `timeout 5`, `!`, `coproc`, `{ ...; }`,
   `${ ...; }`, `rm -rf .say-once*`, built-string `eval` and `bash -c`, `source ./x.sh`, a bare
   planted program, `base64 | sh`.
4. Opening line "refuses the common ways" is fair: `nohup`, `sudo`, `env`, `time` wrappers,
   `./.say-once`, quoted `".say-once"`, `rules/*`, `sed -i`, `tee`, `find -delete`/`-exec rm`/
   `-exec sh -c`, pipes to `sh`/`tee`/`xargs rm` (also after a heredoc and a comment), `$(...)`,
   backticks, `<(...)`, `( ... )` and the four one-liner languages are all refused.
5. Untouched guard sentences spot-checked true: instruction-file writes (Write with/without a token,
   `echo a`, `$HOME`, `cat .env`, `env >>`, token write, token plus a mere name of CLAUDE.md,
   CLAUDE.local.md, `.claude/rules`); `find -exec cat/grep` and `xargs cat` allowed.
6. "Nothing undoes a deletion in `.say-once/`" holds for the plugin (the store watcher only rescans
   and drops; nothing restores). Nit, not blocking: a committed store can still be restored with git.
7. Nit, not blocking: "does not spell `.say-once` as a plain word: a glob such as `rm -rf .say-once*`"
   reads oddly, since the glob does spell it; "does not name `.say-once` exactly" would be plainer.
8. Readability: plain words and the same voice; the limits paragraph grew by five lines, acceptable.
9. Gates: `./check` passes ("All good."); a secret search over the added lines of the diff found
   nothing.

## Fix round

README only: `eval` limit now says "any string" (probed: `eval rm -rf .say-once` and `eval "rm -rf .say-once"` allowed, `bash -c "rm -rf .say-once"` refused); the glob example sits under "does not name `.say-once` exactly"; the deletion limit notes git can restore a committed store. `./check` passes; no secrets in the diff.

## Landing review, fix round

Reviewer model: Claude Opus 5.5. Read `git diff 972a50c f185e69`. Probes ran through
`solution/bin/say-once hook PreToolUse` with full payloads in a scratch git project.

Verdict: **land**.

Findings:
1. The `eval` wording is now true. `eval rm -rf .say-once`, `eval "rm -rf .say-once"`,
   `eval 'rm -rf .say-once'`, `eval "touch .say-once/x"`, `eval "chmod 777 .say-once"` and an eval'd
   python one-liner are all allowed. A plain `bash -c "rm -rf .say-once"` is refused and a built
   `bash -c` string is allowed, so "`bash -c` with a built string" is right. Nit, not blocking: an
   eval'd redirect into the store (`eval "echo hi > .say-once/x"`) is still refused, so "any
   string" is a little broad. It does not claim a protection that is missing.
2. The glob wording is true and plainer: `rm -rf .say-once*` and `rm -rf .say-onc?` are allowed
   and do not name `.say-once` exactly.
3. The deletion line is true: nothing in the plugin restores a deleted file. Git can bring back a
   committed store, though the person has to run it, because the guard refuses Claude's own
   `git checkout -- .say-once` and `git restore .say-once`.
4. Only the three README lines and this audit changed (8 insertions, 4 deletions). Nit, not
   blocking: README lines 220 and 225 now run past 100 characters (113 and 109). Other lines in
   the file already do.
5. Gates: `./check` passes ("All good."). A secret search over the added lines of the diff found
   nothing.
