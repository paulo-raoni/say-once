# Permissions landed; perf fix round in re-review

**Their words:** none since the last entry.

**What I did:** The fresh Opus reviewer of the permissions lane said land. It reports that all eight shell-trickery attacks were denied live. Its own mutation, removing the person-only flag on unblock, was caught as it predicted, and the gates and live tests passed on both models. I pushed the branch, opened PR #43, and merged it with a merge commit. I fast-forwarded main to 5c70c55 and copied the lane's live-verification section into plan/s8/permission-check.md. I removed the worktree and both branches. The reviewer also found that the pre-approved `say-once add --supersedes` retires a rule with no prompt. I parked that question for the owner in plan/waiting-for-paulo.md, recommending keep and saying it in the README. The perf executor told me its fix round is done: sort, sed and file are off the read-only list, the `>&` check is stricter, and the new attacks are tests. I sent it back to the same reviewer for a re-review.

**Files changed:** plan/s8/permission-check.md, plan/waiting-for-paulo.md (uncommitted on the main checkout).

**Where it stands:** not finished. The perf re-review is running.
