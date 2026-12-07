**Their words:**
[pasted: the owner's addendum on the video, drafted by a planning session from their notes and agreed by them, about 12 lines. The current video stays as a placeholder. The final one is edited in their own tool from their narration. Prepare raw material in /home/raoni/say-once-demo/raw/, outside the repo:
1. the recording at 1920x1080;
2. one clip per job plus secrets, calm frames at each end;
3. 1080p PNG stills of the rule saved, the refusal, /say-once:rules, and CLAUDE.md with one line instead of two;
4. a narration script in plan/s8/video/narration.md timed to the 1080p recording, about 2:45.
Same rules: stand-in names, a fresh frame review. After the plan PR and the shell cleanup.]

**What I did:**
- CI was green on #112 (keyword help). I merged it alone: confirmed MERGED at fce2bff. Removed its worktree and branches. Main now passes 1,413 tests and ./check.
- Plan PR: copied seen-and-dupes Revision 2 and added a status note (the slices landed, the after-freeze gaps, the video addendum). I merged main into the branch, ran a secret scan and ./check, pushed, and opened #116. The CI loop watches it.
- Cleanup: no stray vhs, ttyd, Chromium or test processes; the scratch folder holds only the CI loop script; no leftover temp folders. I keep the headless browser cache (533 MB) for the 1080p recording.
- Wrote plan/s8/video-raw/TASK.md. I decided to record again from the same tapes at 1920x1080, since upscaling would blur, with the narration timed to the new take. Added a /say-once:rules shot, and hid the slash-command pop-up that showed this machine's commands. Started a fresh Opus critique of the task before any executor.

**Files changed:** plan/status.md, plan/s8/seen-and-dupes/TASK.md (on the plan branch), plan/s8/video-raw/TASK.md; PR #112 merged, PR #116 opened.

**Where it stands:** Not finished. #116 is in CI; the video raw-material task is in critique.
