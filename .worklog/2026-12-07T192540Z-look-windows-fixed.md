**Their words:**
(none since the last entry; only a helper-agent report arrived)

**What I did:**
- The Opus critique of the Windows checklist said "accept with changes". Six "You should see" lines were wrong:
  - the status line wording, and the rule that a "not seen" line should not stop the run;
  - `say-once add` may need no prompt; Claude creates CLAUDE.md with Write;
  - the secret case: say-once stores `[secret]`, or Claude declines; it never refuses the command;
  - `/plugin install` opens a details panel, and the reason main is off on Windows is its Python lookup and `fcntl`;
  - the one-line `/plugin` form must run after cleanup;
  - the data folder path.
- I rewrote plan/look-windows.md with its exact corrections. It is ready for you.
- I committed it locally on a new plan branch in a separate worktree, docs/s8-plan-6, with the grading-4, demo-video and README-short task files. I did not push yet, and the main checkout stays where the grader needs it.

**Files changed:** plan/look-windows.md; a local commit on docs/s8-plan-6.

**Where it stands:** Not finished. Grading 4, the video critique and Windows CI are running.
