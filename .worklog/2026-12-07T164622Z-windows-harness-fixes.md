**Their words:**
(none since the last entry; only helper-agent reports and CI results arrived)

**What I did:**
- The Opus investigator reported that both Windows failure families are test-harness problems, not product bugs:
  - The fail-open tests: the test setup's `MSYS=noglob` breaks the quoting of the hook line under Git Bash. Claude Code does not set it.
  - The wrapper-entry tests: a fake Python script was run through bash, which ignores its shebang.
  Nothing a Windows user would see. It committed its findings to the W8 audit (not pushed).
- I wrote W8 Step 4 (the two test-only fixes it proposed) and sent it to the existing Windows executor.
- Removed the two saved Windows logs from scratch, and stopped the old single-PR watcher; the CI loop covers #103 to #107.

**Files changed:** the Windows worktree's TASK.md (Step 4); scratch logs removed.

**Where it stands:** Not finished. The Windows executor is applying Step 4; the CI loop is watching #103 to #107.
