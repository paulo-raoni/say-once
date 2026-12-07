**Their words:**
(none since the last entry; only helper-agent reports and CI results arrived)

**What I did:**
- Guard-unquote:
  - An Opus re-review said land: 41 commands through the real hook, none refused on main and allowed on the branch.
  - I opened PR #96. CI failed once on macOS py3.9, on the known timing test (1.06 s against 1.0 s).
  - I timed that test locally on main and on the branch (0.45 s both), reran the job, and it passed.
  - I merged #96, confirmed MERGED, and removed its worktree and branches.
- Guard-holes:
  - An Opus critique came back "accept with changes", reproducing each hole through the real hook and naming the function at fault.
  - I wrote Revision 1, adding globs as case 7, and recorded the decision in plan/status.md.
  - I created its worktree from the new main, and a Sonnet executor is building it.
- Merged main into feat/win-native (suite green, 1389 tests), pushed, and started CI.

**Files changed:** plan/status.md, plan/s8/guard-holes/TASK.md (uncommitted in the main checkout); #96 merged (guard.py, tests/test_s8_guard_unquote.py, its audit); the merge commit on feat/win-native.

**Where it stands:** Not finished. Guard-holes is being built, and the Windows CI is running.
