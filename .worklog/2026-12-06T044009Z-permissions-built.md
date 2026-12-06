# Permissions lane built; one gap sent back before review

**Their words:** none since the last entry.

**What I did:** The Sonnet executor told me the permissions lane is built, with the gates green. It says the live runs passed 8 of 8 on Sonnet and on Opus. Its report: the skill's approved commands run, a chained command is refused, and Claude's own unblock from the skill is refused. The commands you type work, and on main the same save is refused. Its audit also found that Claude could reach /say-once:unblock and /say-once:forget through the Skill tool. If the person approved that one call, Claude could unblock without the person typing it. I added Revision 2 to plan/s8/permissions/TASK.md: mark those two commands as person-only (`disable-model-invocation`), with a test and a live case. I sent the executor back to do it.

**Files changed:** plan/s8/permissions/TASK.md (uncommitted on the main checkout).

**Where it stands:** not finished. The permissions executor is doing revision 2, and the perf reviewer is running.
