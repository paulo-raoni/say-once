# S8 lane "win-w5b": the two failures only Windows CI shows

Read this file first; it is the only source of truth. Planner: Opus 5.5.

Source: `plan/s8/windows/PLAN.md` (row W5) and the W5 branch CI run 47760200109 (dispatch on
`feat/win-native`). Windows CI, all five Python versions, shows 17 failing tests. 14 are owner
questions (listed in `plan/s8/win-w5/audit.md`, section "still failing"). Three more appear on CI
and not in the local Windows loop:
- `test_packaging.MakeSample.test_refusals`, three subtests with error (targets
  `D:\a\say-once\say-once\sample`, `...\Temp\say-once-sample-*\claude-1000\s\scratchpad\x`,
  `...\Temp\say-once-sample-*\.artifact-work\x`);
- `test_backstop.Rules.test_above_the_project_after_bash_context_then_one_block`.
Read the job logs yourself: `gh run view 47760200109 --json jobs`, then
`gh api repos/paulo-raoni/say-once/actions/jobs/<id>/logs` (grep around each test name).

## Setup
Branch `feat/win-native`, worktree `.worktrees/win-native`, at 93420a2 or later. Audit
`plan/s8/win-w5b/audit.md`, committed, model recorded. Owns what the cause needs, product or test,
within the rules below. Never `git stash`. Do not push.

## Change
For each: the cause from the log, then product bug a Windows user would hit, test-only, or owner
question. Fix product bugs and test-only causes; POSIX behaviour byte-for-byte unchanged; never
skip, loosen or remove an assertion (an owner question goes in the audit, not in code). Reproduce
locally where the cause allows (on Linux with the ntpath flavour, or in the Windows loop exactly as in
W5's audit: HOME and USERPROFILE inside the clone, `CLAUDE_PROJECT_DIR` not set, PATH explicit, no
WindowsApps, never the owner's Claude files, never Claude Code; clone and `say-once-*` temp folders
deleted after, shown gone). Mutation, prediction first, for each fix.

## Gates
`python3 -B tests/run_parallel.py`, `SAY_ONCE_TEST_NO_GIT=1`, `tests/run-py39`, `./check`.
Conventional Commits, no attribution, clean tree. Aim for 2 hours.
