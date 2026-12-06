# timing-baseline fix round done; re-review started

**Their words:** none since the last entry.

**What I did:** The Sonnet executor told me it rebuilt test_chains on the reviewer's interleaved design (k small calls against one large call, a limit of 2.5x, stopping at the first passing round, up to 5). It reported that both plants went red with thin margins (2.87 and 2.85), 10 quiet runs had a worst of 1.55, and 5 runs with one pinned busy loop had a worst of 1.67. The suite took 49.4 s. I asked the same Opus reviewer to re-review under its harsher three-loop load and with its own stronger plant.

**Files changed:** none by me.

**Where it stands:** not finished. Running: the timing-baseline re-review. Waiting for the owner on the fail-open build, the redaction scope and the README limit line.
