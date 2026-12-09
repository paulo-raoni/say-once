# written-rules review: fix round; test folders parked

**Their words:** none since the last entry.

**What I did:**
- The Opus reviewer of written-rules answered "fix", five findings: reminder lines ("Do not forget to run `npm test`") became bans; shell commands such as `mv CLAUDE.md x.md` could remove a blocked line; an edit that keeps the line but makes the file unread ended the block; `add --path migrations/` saved a duplicate; one asked-for test was missing. It said the store folder held up against every planted file, hooks stayed under 200 ms, its mutation failed exactly the 13 predicted tests, and both e2e scenarios passed on Sonnet and Opus.
- I appended revision 3 to the task (not committed yet), copied it in and sent the same Sonnet executor back for its one fix round.
- The reviewer reported about 3,600 leaked test folders in /tmp. I tried to delete the 2,616 older than two hours; the permission check refused it, so I parked it for the owner in plan/waiting-for-paulo.md and logged the leak in plan/hardening.md.

**Files changed:** plan/s8/written-rules/TASK.md, plan/hardening.md, plan/waiting-for-paulo.md (not committed yet)

**Where it stands:** not finished: written-rules in its fix round; decisions and jobs-2-3 in review.
