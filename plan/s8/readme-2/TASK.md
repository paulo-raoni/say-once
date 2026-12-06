# S8 lane "readme-2": the README's re-review leftovers

Read this file first; it is the only source of truth for this lane. Planner: Opus 5.5, on main at
1239404.

## Source

The re-review in `plan/s8/readme/audit.md`, under "Re-review after the fix round", findings R1 to
R4. PR #59 landed with these four open. The critique is spared (C-74): this lane changes one file,
uses no outside tool, and changes nothing other code uses. The code review still applies.

## Setup

- **Branch:** `docs/s8-readme-2`, in worktree `.worktrees/readme-2`, from main at 1239404.
- **Audit:** `plan/s8/readme-2/audit.md`, committed. Record the model in it.
- **Owns:** `README.md` only. Never use `git stash`.

## What to change

1. **R1.** The limit saying a quoted `> '/dev/null'` "counts as a write, so such a read is refused
   once" is false. Reword it to the truth the re-review gives: the read is not refused, but the
   backstop's after-tool scan still runs, because only an unquoted `/dev/null` is recognised. It
   costs time, not a refusal. Before writing, probe it yourself with `solution/bin/say-once hook
   PreToolUse` and `PostToolUse` on a scratch project.
2. **R2.** Line 55 "SessionStart says 'say-once is off'" becomes "or Claude says say-once is off".
   Check the line's whole sentence still reads true.
3. **R3.** Move the NUL-byte limit from "Reminders and blocks" to "The guard and the shell".
4. **R4.**
   - Fix the punctuation of the line with two quoted parentheses (about line 603).
   - Rewrite the data-folder line (about line 338) so the lock files do not seem to hold the ids and
     counters.

Change nothing else.

## Gates

- `./check` all PASS.
- `git diff 1239404 --stat` shows only README.md and the audit.
- Conventional Commits, with no attribution lines. Leave a clean tree.
