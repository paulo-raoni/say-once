**Their words:**
(none since the last entry; only a helper-agent report arrived)

**What I did:**
- The Opus critique of the README-short task said "accept with changes" (15 findings).
  - Troubleshooting already lives in docs/limits.md, and the README must keep a heading named "Troubleshooting", because the wrapper's message and a test point to it.
  - #106 is still open and fixes only part of the guard limit.
  - It gave a home for each moved part and named the three limits a user will hit.
- I wrote Revision 1 with those decisions. The guard line leaves the README and the wrapper lines in limits.md stay untouched. The "keep only rules in .say-once/" line becomes advice, with the deletion fact kept word for word in docs. The test count moves to verified.md. Branches are still brought up to date by merging main.
- I started a Sonnet executor on it.

**Files changed:** plan/s8/readme-short/TASK.md (Revision 1), and the same section in the worktree copy.

**Where it stands:** Not finished. The README rewrite is in progress; CI runs on #103, #106, #108, #109 and Windows.
