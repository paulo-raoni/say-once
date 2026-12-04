**Their words:**

(no new message from the person; this entry follows the README task critique)

**What I did:**

- The README critic helper agent, on Opus, returned "accept with changes", with 13 findings. It told me my task had:
  - the wrong data folder for a marketplace install;
  - a misstated guard: CLAUDE.md writes are refused only when they carry a secret;
  - strike counts placed in the wrong place;
  - two command names that invite wrong descriptions;
  - a missing session-environment write;
  - no uninstall section.

  It also said that without Python the CLI exits 0 silently.
- I wrote revision 1 from all 13 findings. It describes main only, with no "coming" sentence, and puts a cheap haiku smoke in place of the gate that would have cost usage. I copied it into the worktree and started a Sonnet executor.
- I logged the silent no-Python exit and the unpruned session files in `plan/hardening.md`.

**Files changed:** plan/s7/readme/TASK.md, plan/hardening.md (uncommitted in main).

**Where it stands:** working alone.
- Building: readme and secrets-backstop.
- Fixing: blind-b.
