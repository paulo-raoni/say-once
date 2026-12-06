# S8 lane "fix-anchor-block": a rename must never lift a block or switch off a check

Read this file first; it is the only source of truth. Planner: Opus 5.5, on main (read `git log -1`).
Source: the readme-4 landing review, finding 1 (`plan/s8/readme-4/audit.md` in the readme-4
worktree; quoted here because a worktree is a clean checkout): "after two strikes, a write into its
folder was refused. I then renamed the anchored file on main. At the next session start the rule was
marked stale and the write was allowed." The same happens to a rule saved with `--anchor` and
`--forbid`. PR #73 (auto anchors) widened it: a no-check rule gets auto anchors and can later be
struck into a block.

Recorded decisions this follows: two strikes become a block (ADR 0010), and only the person lifts a
block (unblock is person-only, PR #43; the refusal says "only the person can lift"). A rename is not
the person. So this lane keeps the block; it does not decide anything new.

Spared the design critique under C-74 (one plugin file, `expire.py`, plus a new test file; nothing
else uses the change). The code review applies.

## Setup
- Branch `fix/s8-anchor-block`, worktree `.worktrees/fix-anchor-block`, from main. Audit:
  `plan/s8/fix-anchor-block/audit.md`, committed, model recorded.
- Owns: `solution/lib/say_once/expire.py` (`_anchors` only) and a new test file. Never `git stash`.

## Change
In `expire._anchors`, an active rule whose anchored file is gone from the default branch is marked
stale **only when it carries no check and is not in block mode** (find how a rule "carries a check":
the same notion auto_anchors in remember.py uses, plus `mode == "block"`; record it). For a rule
that does carry a check or a block, keep it active and keep enforcing; print the stale line with one
more sentence saying the rule is still enforced until the person updates or retires it. The existing
"talks about ... ask the person" line stays for both.

Tests (fail-first on main for the first two):
- a rule struck twice into a block, anchored file renamed on the default branch: still active, a
  write in its scope still refused, the line says it is still enforced;
- a rule with `--anchor` and `--forbid`: same;
- a no-check rule: still goes stale as today (unchanged);
- the "active again" path unchanged.
Mutation: prediction written to a file first; drop the new condition, run, compare, revert.

## Gates
The suite (timed, budget 60 s), `SAY_ONCE_TEST_NO_GIT=1`, `tests/run-py39`, `claude plugin validate
solution`, `./check`, `git merge-tree` against `origin/main` clean. Conventional Commit, no
attribution, clean tree, no push. Aim for 35 minutes: the freeze is 22:00 UTC.
