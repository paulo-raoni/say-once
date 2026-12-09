**Their words:**
(none since the last entry; only a helper-agent report arrived)

**What I did:**
- The video executor reported the raw material built (commit 1c621a3 on docs/s8-video-raw, not pushed), in ~/say-once-demo/raw/:
  - a 2:50.8 1080p video;
  - seven clips with frozen 1 s ends;
  - seven 1080p stills, including the four asked for;
  - a narration script of 400 words, about 2:40, timed to the new take;
  - the tapes at 1920x1080, with slash commands typed while hidden;
  - 1,413 tests pass and ./check passes.
  It cut the end holds from 4 s to 2.5 s because the first build ran 3:05. It noted that scene 4's caption says "refused next session" while Claude runs the command after the one refusal. The placeholder is untouched.
- I checked that no demo, vhs or Chromium process is left. I looked at a 12-frame sheet of the 1080p video and at the rules and CLAUDE.md stills: they read right.
- I started a fresh Opus reviewer to check every frame, the clips, the stills and each narration row.

**Files changed:** none by me.

**Where it stands:** Not finished. The frame review is running; then the PR for the tapes and narration.
