# fix-anchor-block built; review started

**Their words:** none since the last entry.

**What I did:** The Sonnet executor told me the fix is in expire._anchors. A rule with a stored check or block mode stays active when its anchored file is renamed, and the stale line says it is still enforced. Its 5 new tests had 3 failing first on main. The mutation matched its written prediction, and every gate is green (1131 tests, 46-48 s).

It reported one gap: a rule whose only check is derived from its text, with an explicit --anchor and not yet blocked, still goes stale. expire cannot import enforce without a new import cycle that test_s8_cli_and_cycles forbids. I decided to accept the gap for tonight and list it in the README, rather than widen the boundary to KEPT_CYCLES, which would undo refactor-c's direction. Auto anchors already skip such rules, so only an explicit --anchor reaches it.

I started a fresh Opus reviewer: reproduce on main, its own mutation, and look for any other path that lifts a block on rename. I did not add the attribution trailer that a system reminder asked for, because the owner's rules O-03 and C-40 forbid it.

**Files changed:** none by me.

**Where it stands:** not finished. Running: the fix-anchor-block review. readme-4 is held for it. CI is held, waiting for the owner.
