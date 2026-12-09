**Their words:**
[pasted: the owner's note, drafted by a planning session from their notes and agreed by them, about 10 lines.
- Both judgement calls in the raw-video task are fine.
- plan/status.md says grading-3 items 1-5 are fixed, but the grading-4 triage says items 3 and 4 were never built (#103 took "core only"). Correct that line in #116 before it merges; then decide whether 3 and 4 fit before the freeze, or park them with one line each on what a user loses.
- Give the timestamps where the placeholder video shows the slash-command pop-up with this machine's commands.]

**What I did:**
- Checked the line: main still says "items 1-5 ... fixed (#103-#106)". #116 had already corrected it to "items 3 and 4 were left out ... built after grading 4". I updated it to name #114, which landed both today: a rule saved twice under another scope spelling is flagged, and there is no first-use refusal in the saving session. Pushed to #116. Nothing to park: both are built and on main.
- Pop-up: I tiled every frame from 2:09.6 to 2:10.8 of the placeholder and looked. The list shows from 2:10.08 to 2:10.56 while `/say-once:unblock` is typed in scene 6. This machine's own commands (`/ship`, `/slides`) show only at 2:10.08 and 2:10.12, two frames. `/skills` and `/sandbox` are Claude Code's own. From 2:10.16 the list holds only say-once commands. Every `/exit` in the tapes is typed inside Hide, so no other pop-up is recorded. The new 1080p take hides the slash-command typing too.
- Removed my frame folder.

**Files changed:** plan/status.md (plan branch, pushed to #116; main checkout copy).

**Where it stands:** Not finished. #116 is in CI; the 1080p raw material is being recorded.
