**Their words:**
(none since the last entry)

**What I did:**
- All 15 CI jobs on #122 passed (my watcher's final listing failed on a flag only; I re-read the checks by hand). GitHub reported it mergeable. I merged it alone: confirmed MERGED at 90db307. I removed its worktree and branches.
- The fast-forward of the main checkout stopped on my untracked copies of the addendum plan files. Two were identical to the merged ones; the third was the older version without the correction note. I removed them and fast-forwarded to 90db307.
- Found my own mistake: writing the item 10 task had overwritten the tracked plan/s8/refusal-wording/TASK.md (from 3890c71, the grading-4 slices). I restored it with git checkout and moved the new task to plan/s8/refusal-wording-2/TASK.md, with its worktree and audit paths changed to match. Nothing had been committed or pushed with the overwrite.

**Files changed:** plan/s8/refusal-wording/TASK.md restored; plan/s8/refusal-wording-2/TASK.md (new, untracked); plan/s8/addendum-2/ local copies removed (the merged ones stand).

**Where it stands:** Not finished. Items 8 and 9 are being built; the overnight checks are running; item 10, ruff and code quality wait in order.
