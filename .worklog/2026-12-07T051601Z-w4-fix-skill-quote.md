**Their words:**
(none since the last entry; only helper-agent reports and CI results arrived)

**What I did:**
- W4 (Windows paths) on feat/win-native:
  - The Sonnet build reported the CI-style Windows failures down from 108 to 29.
  - The Opus landing review found that Windows kept `cache\v=<random>` where Linux redacts it. I wrote Revision 2 to fail closed.
  - A Sonnet fix round fixed it, with a test that runs on every OS. It also ran the normaliser mutation on the Windows side, as predicted.
  - An Opus re-review is now probing the scrubber for any other Windows-only keep.
- Wrote a one-file slice from the W4 review's third finding (the skill now quotes `--path '<glob>'`), spared the critique as C-74 allows.
  - A Sonnet agent built it; I read the diff.
  - I opened PR #94, saw CI green on Ubuntu and macOS, merged it, confirmed MERGED, and removed its worktree and branches.

**Files changed:** plan/s8/win-w4/TASK.md, plan/s8/skill-quote/TASK.md (uncommitted in the main checkout); the merged #94 (SKILL.md, tests/test_s8_skill_quote.py, its audit).

**Where it stands:** Not finished. The W4 re-review is running.
