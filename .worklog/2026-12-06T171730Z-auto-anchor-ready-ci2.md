# auto-anchor task ready; the second CI run has all Ubuntu green

**Their words:** none since the last entry.

**What I did:** The Opus critic accepted auto-anchor with changes, 10 findings. Among them:
- `_md_candidates` is private and cannot be reused;
- an anchor marks a rule stale only after a commit on the default branch;
- path traversal and symlinks need care, and files only should be anchored;
- the SessionStart cost and noise need watching.

I appended Revision 1. It starts once the status lane lands. The second CI run has all five Ubuntu jobs green, 3.9 on ubuntu-24.04 included. It failed overall only on macOS, as predicted. Windows is informational. I keep CI as a draft: the owner required Ubuntu and macOS to pass, and macOS waits on the owner's answer.

**Files changed:** plan/s8/auto-anchor/TASK.md (uncommitted).

**Where it stands:** not finished. Running: the status review. Waiting for the owner on the macOS timing and the skip question.
