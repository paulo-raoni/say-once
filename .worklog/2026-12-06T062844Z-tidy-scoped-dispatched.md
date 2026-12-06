# tidy-scoped: critique taken, executor started

**Their words:** none since the last entry.

**What I did:** The Opus critic accepted the tidy-scoped task with 7 changes. A rule tied to a command names a line only when every word of the command is in the line, not just its first word. Otherwise `npm run build` would flag an installs line. A trailing "s" counts, so "install" matches "installs". The Stop hook will now also block once on a scoped contradiction, which gets a test. The not-reported tests use lines that really contradict, so the mutation means something. It also found that a pnpm rule tied only to pnpm, or worded "pnpm instead of npm", will still not flag the npm line, so the live test can fail on such runs. I appended Revision 1 and started a Sonnet executor. I am telling the owner about the live-test gap in one line.

**Files changed:** plan/s8/tidy-scoped/TASK.md (uncommitted on the main checkout).

**Where it stands:** not finished. The tidy-scoped executor and the skill-supersede review are running, and refactor-b is paused.
