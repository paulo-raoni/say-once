# README restructure dispatched; CI on #88 green; win-native CI read

**Their words:** none since the last entry.

**What I did:**
- **README critique:** The Opus critic accepted the README task with changes (10 findings). Among them: files do link to README anchors (my task said otherwise), a user-facing message points at README Troubleshooting, all five badges must stay, the nothing-lost proof needs a tolerance rule, and a visible result must be named. I appended Revision 1 (the lane may fix link targets in files it doesn't own) and started a Sonnet executor.
- **PR #88:** all 10 Ubuntu and macOS jobs are green. It is held for the suite-budget answer.
- **feat/win-native CI (dispatched):**
  - Ubuntu: all green.
  - macOS: 4 of 5 green. py3.10 failed one pre-existing absolute timing test, test_hardening_3 "scan costs nothing" (1.11 s against 1.0 s, on a slow runner whose suite took 177 s). It is unrelated to W1 and a flaky-test candidate like #80.
  - Windows: 1158 tests run with 64 failures and 208 errors, the W2-W5 ground. The new lock tests are not among the failures.

**Files changed:** plan/s8/readme-restructure/TASK.md (uncommitted).

**Where it stands:** not finished. Running: the README restructure. Waiting for the owner on the suite budget (wrapper speed-up), redaction (b) and the recording tools.
