# Status command planned and in critique

**Their words:** none since the last entry.

**What I did:** I wrote the status-command task from usability item 2. It is read-only and shows: plugin on, the Python path and version, the root, the data folder, and the counts of active, scoped, blocked and retired rules. It adds a missing-Python message only if the wrapper's never-fail rule allows it, a `/say-once:status` command file, and the README step 1 change. It has unit, CLI, read-only and mutation tests. I created its worktree and started an Opus critic to settle which module owns the command. The CI run is still in progress.

**Files changed:** plan/s8/status-cmd/TASK.md (uncommitted).

**Where it stands:** not finished. Running: the git-tag fix round, CI run 47676887234 and the status critique. It is 17:08 UTC (18:08 CET).
