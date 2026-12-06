# S8 readme-2 audit

Executor model: Sonnet 5.5. Branch `docs/s8-readme-2`.

## Changes (README.md only)

- R1: probed `say-once hook PreToolUse` and `PostToolUse` on a scratch project with a scoped rule.
  `cat generated/a.txt > '/dev/null'` got the rule's context and no refusal. Reworded the limit: not
  refused, the backstop's after-tool scan still runs because only an unquoted `/dev/null` is
  recognised; it costs time, not a refusal.
- R2: "or SessionStart says ..." became "or Claude says say-once is off". The rest of the sentence
  still reads true.
- R3: moved the NUL-byte limit to the top of "The guard and the shell".
- R4: rejoined the data-folder sentence so lock files and the ids/counters are separate; fixed the
  two quoted parentheses in the "Without Python 3.9+" line by merging them with a semicolon.

## Gates

- `./check`: all PASS.
- Diff stat vs 1239404: README.md and this audit only (to be confirmed at commit).
