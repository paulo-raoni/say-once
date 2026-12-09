**Their words:**
(none since the last entry; only helper-agent reports and CI results arrived)

**What I did:**
- Windows branch CI after merging main: 1389 tests, 11 failing, each one waiting on the owner's three Windows questions. I updated plan/status.md to say so.
- Guard-holes:
  - The Sonnet executor closed all seven cases.
  - The Opus landing review confirmed each refusal is a real leak in bash, found no command main refuses and the branch allows, and asked for a fix round: a destination in `$'...'` with a non-ASCII name, `bash -c --`, and glob timing.
  - I wrote Revision 2, recorded the Bash forms still open (caught afterwards by the backstop) in plan/status.md, and started a Sonnet fix round.

**Files changed:** plan/status.md, plan/s8/guard-holes/TASK.md (uncommitted in the main checkout).

**Where it stands:** Not finished. The guard-holes fix round is running.
