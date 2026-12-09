**Their words:**
(none since the last entry; only helper-agent reports arrived)

**What I did:**
- Video: the edit executor reported Revision 5 done (all six timing and crop spots fixed, 2:31, ./check and 1,413 tests pass). I looked at a 25-frame sheet and two full-size crops myself:
  - the rule JSON frames who and when and the quote;
  - the refusal crop shows no stray marks;
  - the cards follow the order of the voice.
  The rebuild re-times and re-crops the same sources the clean full review saw. The key underscores still read faintly as spaces. Final path: ~/say-once-demo/final/say-once.mp4.
- Merged main into docs/s8-video-edit. Checks: no media file in the history, no attribution, ./check passes. The secret scan only found home paths in plan files, as on main already. Pushed it and opened PR #118 (docs only); the CI loop watches it.
- Own commands: the executor confirmed live on Linux that the hook gets only the typed line, and that the commands alone leave no "pending". The stale case blocks on main at hook level. Its fix: own commands clear "pending". 9 tests (5 failed before the fix); 1,422 tests pass, ./check passes, own_text unchanged.
  - It reported one leftover plugin data folder. I checked: that folder dates from 19:42 UTC, earlier than this run, so I left all of them alone.
- Started a fresh Opus reviewer with attacks and a mutation.

**Files changed:** none by me (PR #118 opened).

**Where it stands:** Not finished. The own-commands review and CI for #118 are running. The final video is ready for the owner. The install check waits on folder trust.
