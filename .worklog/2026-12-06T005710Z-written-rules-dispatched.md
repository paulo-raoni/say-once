# Written-rules critiqued, revised and dispatched

**Their words:** none since the last entry.

**What I did:**
- The written-rules critic (Opus) answered "accept with changes", sixteen findings. The main one: keep strikes and block mode for written rules in the project, under .say-once/written/, not in a per-machine ledger, because saved rules keep theirs in the project and the owner said everything it keeps goes into the project. It said the change to `say-once add` is needed, or saving a copy would lift a blocked written rule.
- I accepted all sixteen and appended revision 2; store.py's watcher is added to the lane, called out.
- I landed the plan files through PR #37 with a merge commit, created .worktrees/written-rules and started a Sonnet executor there.

**Files changed:** plan/s8/written-rules/TASK.md, plan/s8/job6/TASK.md, plan/waiting-for-paulo.md (landed in PR #37)

**Where it stands:** not finished: written-rules building; redteam-fix and jobs-2-3 in review; decisions waits.
