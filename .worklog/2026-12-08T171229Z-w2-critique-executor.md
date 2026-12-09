**Their words:**

(none since the last entry)

**What I did:**

The fresh Opus critic of the W2/W5 task said "accept with changes". Its must-change items:
- exempt say-once's own entry point, so the person's and the skill's calls never trip the new guard;
- do not guard the plugin root when it sits inside the project (plugin development with --plugin-dir or ./try-plugin);
- also refuse `hook <EventName>` whatever the program is called, and the Python-import form;
- no data guard when the data folder is unset, and the root taken from the code's own path;
- an honest limits line (only the named forms are refused).
It found no conflict with #126. I wrote these into Revision 1 of the task and started a Sonnet executor on it.

**Files changed:** plan/s8/rt-self-unblock/TASK.md and critique.md (uncommitted, main checkout) and their worktree copies.

**Where it stands:** not finished: W1 and W2 executors running; #130 checks running.
