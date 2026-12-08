**Their words:**

(none since the last entry)

**What I did:**

The Sonnet executor reported fix 2 Revision 9 committed (e1a7f7f). It found two causes:
- on Windows the guard read `~` from USERPROFILE, while Git Bash uses HOME;
- the curl and tar patterns needed a word before the option, a bug on every system that another rule had hidden on Linux.

It added a test where HOME and USERPROFILE differ, and reported 1,576 tests passing. I pushed it to #132.

To save time against 21:00 UTC, I made two detached worktrees that no one writes to:
- `w2-live` at e1a7f7f;
- `aa-live`, item 8's branch merged locally with main and e1a7f7f (ac543c6). It merged cleanly, docs/limits.md included.

I started four things:
- the full live suite on each tree;
- the fast suite and ./check on the combined tree;
- a fresh Opus review of e1a7f7f;
- a wait on CI.

**Files changed:** none in this entry (commit e1a7f7f pushed as fix/s8-self-unblock, PR #132; new detached worktrees .worktrees/w2-live and .worktrees/aa-live).

**Where it stands:** not finished: fix 2 merges after its review, CI and live suite; item 8 then merges main for real and needs its CI, with the combined live suite as evidence.
