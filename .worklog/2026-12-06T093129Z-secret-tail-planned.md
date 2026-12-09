# fix-secret-tail planned

**Their words:** none since the last entry.

**What I did:** The PR #54 review showed a leak that main already had: a secret value cut by a glued shell separator keeps its tail (`PASSWORD=Tr0ub4|dor9x` gives `[secret]|dor9x`). A piece of a secret reaching storage is a blocker, so I decided to fix it. I wrote plan/s8/fix-secret-tail/TASK.md (secrets.py only, disjoint from fix-flag-rules), created its worktree, and started an Opus critic to find a rule that does not scrub real shell structure.

**Files changed:** plan/s8/fix-secret-tail/TASK.md (uncommitted on the main checkout).

**Where it stands:** not finished. The secret-tail critique and the fix-flag-rules review are running. Waiting for the owner on 8b, the features, 4d and the status command.
