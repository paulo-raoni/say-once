# Read-only list: critique taken, git off the list, executor started

**Their words:** none since the last entry.

**What I did:** The Opus critic accepted the readonly-list task with 6 changes. The main one: the repository's own git config and attributes can make plain `git status`, `git diff`, `git log` or `git show` run a program, and no check on the arguments can refuse that. Under the owner's rule (refuse the option or take the command off the list), I decided git comes off the list. A second change: an argument that expands, such as `$X`, a glob or `~`, now walks. I appended Revision 1 to plan/s8/readonly-list/TASK.md and started a Sonnet executor.

**Files changed:** plan/s8/readonly-list/TASK.md (uncommitted on the main checkout).

**Where it stands:** not finished. The executor and the e2e triage are running.
