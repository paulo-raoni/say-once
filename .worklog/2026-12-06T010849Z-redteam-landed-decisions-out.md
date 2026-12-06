# redteam-fix landed, decisions dispatched

**Their words:** none since the last entry.

**What I did:**
- The Opus reviewer re-reviewed redteam-fix and answered "land": all gates re-run and green, 84 of 84 ordinary attack forms refused (9 on main), 37 everyday commands allowed, hooks under 200 ms. It noted that grouped commands and `bash -c` copies are allowed, as on main, inside the known limits.
- I landed redteam-fix through PR #38 with a merge commit, fast-forwarded main, and removed the worktree and both branches.
- I added the review notes to plan/hardening.md and a dispatch revision to the decisions task, landed both through PR #39, created .worktrees/decisions and started a Sonnet executor there.

**Files changed:** plan/hardening.md, plan/s8/decisions/TASK.md, plan/s8/redteam-fix/TASK.md (landed in PR #39); the guard fix landed in PR #38

**Where it stands:** not finished: decisions and written-rules building; jobs-2-3 in review.
