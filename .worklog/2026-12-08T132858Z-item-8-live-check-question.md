**Their words:**

(none since the last entry)

**What I did:**

The Sonnet executor on item 8 reported: it merged main into the branch (kept both item 9's and item 8's changes, ./check passed), switched the skill to the full path, and ran the live check (3 Sonnet runs, 1 Opus). It reported that after the skill loaded, every say-once command went out by full path with no prompt, but in 2 of 4 runs Claude first sent the bare form, before loading the skill, because the session-start hint still says bare `say-once add`. It reverted the skill change and committed nothing. Under the pass rule I wrote, that is a fail. I asked the owner whether to extend B to the session-start hint and rerun, or drop item 8.

**Files changed:** none (this entry only; the lane's audit note is uncommitted in its worktree).

**Where it stands:** waiting for the owner on item 8. Ruff review and the item 8 plan review still running.
