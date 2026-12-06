# Read-only list: review says fix; fix round sent

**Their words:** none since the last entry.

**What I did:** The fresh Opus reviewer of the readonly-list lane told me its verdict is fix. It found two holes, each tried for real. First, `printf -v` can run a hidden command through an array subscript, or change PATH so a later `ls` runs a planted program. Second, the bfs `find` that the Bash tool uses has `-rm`, which deletes files; this hole was already on main. It agreed that taking grep off is sound, and that the test changes are only the allowed flip. It says its own mutation was caught and the gates and live tests pass. I wrote the fix round into plan/s8/readonly-list/TASK.md as Revision 2: printf comes off, and bfs `-rm` and every other bfs action that writes or runs a program are refused. I sent it to the same executor.

**Files changed:** plan/s8/readonly-list/TASK.md (uncommitted on the main checkout).

**Where it stands:** not finished. The readonly-list fix round and the forget-ended executor are running.
