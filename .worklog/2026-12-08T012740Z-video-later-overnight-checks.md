**Their words:**
[pasted: the owner's note, drafted by a planning session and agreed by them, about 15 lines.
1. say-once.mp4 is a first cut (5/10); a separate session makes say-once-v2.mp4 outside the repo, due Tuesday 16:00 BRT. Don't touch the video files. In the Extensions table, leave "In the video" out or mark each cell "to confirm"; the owner will name the scenes later, with the link.
2. After the freeze, run the post-freeze checks overnight under the delegation rule: the full live suite on both models, the Python 3.9 run, CI on main and ./check. Fixes only. Results in plan/status.md by Tuesday morning BRT.
3. In docs/verified.md, record the Claude Code version for each check, including the in-session install on 2.1.339.
#85 stays last.]

**What I did:**
- Chose "to confirm" over removing the column, so the later fill-in is a cell edit. Wrote Revision 3 of the README-extensions task: "to confirm" in every video cell, and a Claude Code version per check in docs/verified.md, taken only from repo records ("version not recorded" otherwise). Sent it to the executor; PR #120 waits for it.
- Wrote plan/s8/post-freeze/TASK.md: a detached worktree of main after the freeze, ./check and the fast suite, tests/run-py39, CI on main, then the live suite on Sonnet and then Opus. Each failure is re-run once and triaged; no fixes in that task. It keeps the owner's config rules. I set a background wait until 03:01 UTC to start it.
- I don't touch the video files.

**Files changed:** plan/s8/readme-extensions/TASK.md (Revision 3, committed on docs/s8-readme-extensions); plan/s8/post-freeze/TASK.md (main checkout, untracked).

**Where it stands:** Not finished. Revision 3 is in progress; the overnight checks start at 03:01 UTC; results go in plan/status.md by Tuesday morning BRT.
