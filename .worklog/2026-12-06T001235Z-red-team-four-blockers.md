# Red team found four blockers

**Their words:** none since the last entry.

**What I did:**
- The Opus red team reported on current main (its report is plan/s8/red-team.md, not yet committed). It said it found four blockers: an instruction file that is a link, written under its other name; a linked .claude/rules folder that is never checked; cp, cat >> or ln -s from a file holding a .env value; and .env files with names the loader does not read. It said A1 and the store hold, and that it ran 16 live sessions, 8 on each model, and cleaned up after itself.
- I started an Opus planner to write the fix lane's task file for the four blockers.
- I parked one question for the owner in plan/waiting-for-paulo.md: a plain .env word under a key that does not look secret.

**Files changed:** plan/waiting-for-paulo.md (not committed yet)

**Where it stands:** not finished: waiting on two planners.
