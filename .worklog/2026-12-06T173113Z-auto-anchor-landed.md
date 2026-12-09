# auto-anchor landed; splitter notes and README follow-up started

**Their words:** none since the last entry.

**What I did:**
- The auto-anchor review said land. Traversal, symlinks, secret-shaped paths, links, supersede and no-git all held, its mutation matched, and the live s1 test passed. I pushed it, opened PR #73, merged it with a merge commit, and removed its worktree and branches. ./check and the suite pass on main (f142be5).
- Every item in the owner's order has now landed: secret, ImportError, Marta, git-tag, status, renamed-file rules. Grading finding 3 (strikes on CLAUDE.md command rules) was already fixed by PR #55, fix-flag-rules, with the `-n` and `git -C` limits in the README; I will tell the owner.
- Wrote two small lanes:
  - splitter-notes: remove the "N of 5" comments, since the shared lexer is not trivial. An Opus critic is checking it first.
  - readme-4: describe auto anchoring and fix the "Not built" line. Spared the critique under C-74. A Sonnet executor is running.

**Files changed:** none by me in code. Tasks: plan/s8/splitter-notes/TASK.md and plan/s8/readme-4/TASK.md (uncommitted).

**Where it stands:** not finished. Running: the splitter-notes critique and readme-4. CI is held, waiting for the owner.
