# README lane dispatched; my approval note was wrong

**Their words:** none since the last entry.

**What I did:** The Opus critic accepted the README task with changes, 11 findings. The most important: the first-use approval note I wrote into the task was false. The live runs show `say-once add` goes through with no prompt, and "forget, supersede and unblock always ask" is wrong for typed commands, `add --supersedes` and auto mode. I had also told the owner earlier that the skill is approved once in Manual mode, which this contradicts. The critic also asked to:
- describe landed features the README lacks;
- keep every pending decision out;
- state that SessionStart is still above 200 ms;
- tie each claim to code, a test or a plan record, in a table in the audit.

I appended Revision 1 and started a Sonnet executor.

**Files changed:** plan/s8/readme/TASK.md (uncommitted on the main checkout).

**Where it stands:** not finished. The README executor is running. Waiting for the owner on the nested-secret second round, 8b, the features, 4d and the status command.
