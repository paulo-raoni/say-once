# fix-anchor-block landed; readme-4 fix round sent

**Their words:** none since the last entry.

**What I did:**
- The Opus review of fix-anchor-block said land. It reproduced on origin/main that a rename silently lifted a two-strike block (the write was allowed after), and showed the branch keeps the rule active and refuses the write. The accepted gap is exactly as narrow as claimed, and no other path lifts a block on rename. Its own mutation, on a different line, matched its prediction. The suite passed in 49.3 s.
- I pushed it, opened PR #75, merged it with a merge commit, and removed its worktree and branches. ./check passes on main (8f2d214).
- I appended Revision 1 to readme-4 (merge main in; the five wording fixes, including the accepted limit) and resumed its executor for the one fix round.

**Files changed:** plan/s8/readme-4/TASK.md (uncommitted). Code: solution/lib/say_once/expire.py and tests/test_s8_fix_anchor_block.py (PR #75, the executor's change).

**Where it stands:** not finished. Running: the readme-4 fix round. CI is held, waiting for the owner on macOS.
