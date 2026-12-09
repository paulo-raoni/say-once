**Their words:**
(none since the last entry; only a helper-agent report arrived)

**What I did:**
- The addendum-checks executor reported (Claude Code 2.1.339; plan/s8/addendum-2/checks.md):
  - README line 20 installs as written on an empty config, and so does the two-step form;
  - 1,513 tests in 69 modules; CI 14 jobs, the latest main run green;
  - hook medians 107-125 ms, slowest 148 ms;
  - compaction passed live (`claude -p --resume ... "/compact"` cleared the shown marks and the next Write was reminded again);
  - B1 passed on Sonnet (project-wide rule, in CLAUDE.md, used). On Opus it was saved keyword-only and not in CLAUDE.md; it came back only because Opus ran `say-once list` itself;
  - `claude plugin validate --strict` fails on two warnings: files in bin/ (a layout change, for claude.ai publishing only) and ICON_MISSING (a square PNG). LICENSE and the MIT field exist.
  It reported cleaning up everything it made.
- Decisions:
  - Line 20 stays.
  - B1 counts as a failure for item 9, since on Opus the plugin did not bring the rule back.
  - The bin/ layout is left for the owner.
  - The icon is the owner's to supply, as branding.
- Created docs/s8-addendum-readme with plan/s8/addendum-2/TASK.md and started a Sonnet executor:
  - the repo name in the first line and in the install lines;
  - a "Measured" section with only these numbers;
  - the video column: job 6 shown, the others "not shown" with their test;
  - "not yet in a live session" removed, with the live compaction check added to verified.md.

**Files changed:** plan/s8/addendum-2/TASK.md (main checkout, untracked; copied into the worktree).

**Where it stands:** Not finished. The docs lane and the overnight checks are running; the code lanes (ruff, 8, 9, 10, code quality) follow the overnight checks.
