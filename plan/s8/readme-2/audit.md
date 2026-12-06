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

## Landing review

Reviewer: Opus 5.5 (claude-opus-5-5), a fresh context that did not write this lane. Diff 1239404..a286a0e.

### What I ran

- `git diff --name-only 1239404`: README.md and this audit only.
- The README diff has five hunks, one for each of R1 to R4 (R4 counts twice). No other sentence
  changed.
- `./check`: all PASS.
- R1 was probed with the hooks on this tree, in a scratch git project, with a rule
  `--path 'generated/**'` and a fresh session for each case.
  - PreToolUse on `cat generated/a.js > '/dev/null'`, `> "/dev/null"` and `> /dev/null` gave the
    rule as context only, with no refusal.
  - `backstop.command_is_read_only` returns False for both quoted forms and True for the unquoted
    one, so the after-tool scan still runs after a quoted form. The new sentence is true.
- R3: a NUL-terminated `rm -rf .say-once` is still allowed by PreToolUse. The moved line is true,
  and it now sits under "The guard and the shell".
- R2: line 55 now says Claude says say-once is off. That matches `bin/say-once`, which prints it as
  `additionalContext`.
- R4: the "Without Python 3.9+" line now reads as one parenthesis.

### Findings

1. **Low, lines 338-339 (R4): the rejoined data-folder sentence reads wrongly.** "The state holds
   ids, counters and hashes, at most 64 characters a value, and `storewatch.json`, the rule
   fingerprints" reads as if the session state held `storewatch.json`. In fact the folder holds it.
   Fix: "The state holds ids, counters and hashes, at most 64 characters a value. The folder also
   holds `storewatch.json`, the rule fingerprints, `usage.json` ...". Wording only: every fact in
   the sentence is true.

### Verdict

**Land.** R1 to R4 are fixed and true against the code, and the diff stays in scope. Finding 1 is
one wording slip with no false fact. It can go into the next README touch; it does not need its own
round.
