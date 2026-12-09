# Owner's answers recorded; two small lanes and refactor-b planned

**Their words:** [pasted: the owner's answers, drafted by their planning session and agreed by them, about 20 lines. npm/pnpm: option (a), with the scoped case asserting what tidy reports, and the global CLAUDE.md excluded; tell them before changing tidy. Auto mode and unblock go in the README limits. add --supersedes stays, Claude must name the replaced rule (add one line to the skill if missing), and README limits. They will delete the /tmp folders themselves; fix the leak in a refactor lane. The README lane starts by 17:00 CET in its own worktree, and status lists it last. Then go on with the refactors.]

**What I did:**
- I recorded the answers in plan/slices.md, and the README start time in plan/status.md.
- I checked SKILL.md: lines 54-56 do not say Claude names the replaced rule.
- I wrote three tasks:
  - plan/s8/tidy-e2e/TASK.md: it checks tidy's report first and stops if tidy does not report the contradiction;
  - plan/s8/skill-supersede/TASK.md: one line, a test and a live case;
  - plan/s8/refactor-b/TASK.md: the shared helpers, keeping every differing output; one SKIP_DIRS only where nothing changes; the rule list cached per hook and dropped on every write.
- I created their worktrees. I started an Opus critic on the two small tasks and another on refactor-b.

**Files changed:** plan/slices.md, plan/status.md, and the three task files (uncommitted on the main checkout).

**Where it stands:** not finished. The critiques are running.
