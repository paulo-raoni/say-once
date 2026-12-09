# refactor-c: critique said rework; narrowed and dispatched

**Their words:** none since the last entry.

**What I did:** The Opus critic said rework. There are 8 import cycles and 31 cross-module private names on today's main, not 2 and 19. Breaking the lazy cycles would change which modules a CLI command loads, and so what the secret filter treats as the plugin's own words: a behaviour change. I narrowed the lane. Parser moves to cli.py, which main imports at the top, so no module imports main. Private names are made public in place, except the splitters, which belong to 4d. The seven other cycles stay, documented, and a test fails on any new one. A load-set gate compares the modules each command loads, and an ast test is specified as the critique asked. I wrote it as Revision 1, started a Sonnet executor, and noted the narrowing for the owner in plan/waiting-for-paulo.md.

**Files changed:** plan/s8/refactor-c/TASK.md, plan/waiting-for-paulo.md (uncommitted on the main checkout).

**Where it stands:** not finished. The refactor-c executor is running.
