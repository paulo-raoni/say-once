**Their words:**
[pasted: the owner's note, drafted by a planning session and agreed by them, about 15 lines. Add a release to the full-freeze checklist in plan/status.md as the last steps:
1. Now, in the background, a draft PR on its own branch: plugin.json version 1.0.0 and a short CHANGELOG.md for 1.0.0 (the six jobs, secret handling, the extensions, native Windows, what was verified with a link to docs/verified.md), true to what is merged; left as a draft, landing last.
2. Tuesday, after the video link is in: update the CHANGELOG to match main and merge it.
3. After that PR and #85 merge: an annotated tag v1.0.0 on main's final commit (push the tag only, never force) and the GitHub release v1.0.0 (CHANGELOG text, install line, video link). The owner sees and approves the release notes before publishing.
Nothing lands on main after the tag; if something must, tell the owner first.]

**What I did:**
- Edited the full-freeze checklist in plan/status.md (main checkout, uncommitted; it goes in with the overnight results):
  - step 1 now allows the release PR as a draft;
  - new steps: the release PR updated and merged after the video link; then #85; then tag and release, with the owner approving the notes; nothing after the tag.
  - I recorded one consequence: work-log entries written after #85 merges stay on the work-log branch.
- Wrote plan/s8/release/TASK.md, created branch chore/release-1.0.0 in .worktrees/release from main, and started a Sonnet executor. Every CHANGELOG line must cite its source in the merged docs, and the video is left out until the link exists. I skipped the pre-critique for this one, since the PR is updated and reviewed on Tuesday before it merges; I open it as a draft when the commit is in.

**Files changed:** plan/status.md, plan/s8/release/TASK.md (main checkout, uncommitted); TASK.md in the release worktree (gitignored).

**Where it stands:** Not finished. The release prep and the code-quality critique are running; the overnight checks start at 03:01 UTC.
