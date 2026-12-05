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
