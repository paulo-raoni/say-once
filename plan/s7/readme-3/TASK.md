# S7 lane "readme-3": the README's guard sentences say only what holds

Read this file first. It is the only source of truth for this lane.

## Setup

- **Branch:** `docs/readme-guard`, in the worktree `.worktrees/readme-3`, made from main 8ca61c2.
  This file is copied to the worktree root as `TASK.md`.
- **Audit:** `plan/s7/readme-3/audit.md`, committed. Record the model you ran on.
- **Forbidden:** `git stash`.
- **Scratch files:** only in `/tmp/claude-1000/s/822785692779/scratchpad/readme-3-exec/`. Delete it
  at the end.
- **Spared a critique:** this slice changes one file, uses no outside tool, changes nothing other
  code uses, and claims nothing about code outside the README. The code review still applies.

## Boundary

Edit only `README.md`. No code or test changes.

## What to do

1. **Find every sentence in `README.md` about what the guard refuses or allows:** writes to
   `.say-once/`, instruction files, `.env`, `find`, pipes, substitutions and the known limits.
2. **Check each against the code in `solution/lib/say_once/guard.py` on main.** Run probes through
   the real hook: `solution/bin/say-once hook` with a PreToolUse payload.
3. **Rewrite any sentence broader than the code to say what holds.** One known case is the opening
   guard line, "refuses any command that could change `.say-once/`", which is too broad. These are
   allowed:
   - `timeout 5 rm -rf .say-once`;
   - `! rm -rf .say-once`;
   - `coproc rm -rf .say-once`;
   - `{ rm -rf .say-once; }`;
   - bash 5.3's `${ cmd; }`;
   - globs such as `rm -rf .say-once*`;
   - a program planted where PATH reaches;
   - `eval`, `source` and `bash -c` with built strings.
4. **State these as known limits, in plain words and briefly.** Keep the README's voice. Change
   nothing that is already true.
5. **In the audit,** list each sentence checked, the probe that confirmed it, and each change made.

## Gates

- `./check` passes.
- A secret search over the diff.
- Every probe you cite in the audit was run.

## Finish

Make one `docs(readme)` commit with a body that says why. No attribution or trailer line. Push
nothing. Leave a clean tree, with `TASK.md` untouched.

---

## Revision 1: fix round from the landing review (verdict "rework")

The review is `## Landing review` in your audit (commit 972a50c). Make README edits only:

1. **The `eval` limit:** say "`eval` with any string, `bash -c` with a built string", since a plain
   `eval rm -rf .say-once` is allowed. Probe it first.
2. **The nits:**
   - "nothing in the plugin undoes a deletion in `.say-once/`; git can bring back a committed
     store";
   - put the glob example under "does not name `.say-once` exactly".

Gates: the same as before. Add one `docs(readme)` commit and a `## Fix round` line in the audit.
