**Their words:**

[pasted: the owner's answer drafted by their planning session and approved by them, about 30 lines. #121: merge the final main into it, no rebase (the owner's own correction). docs/engineering.md: a new docs-only file after the freeze, one index of engineering decisions linked from docs/design.md "How it is built", with eight areas (testing, mutation, lint and types, CI, design, comments, performance, git), each checked against the repo. Fix the count drift in README "Measured", the docs/verified.md CI row (lint job) and plan/testing.md Level 2.]

**What I did:**

I wrote plan/s8/engineering-doc/TASK.md for the post-freeze docs lane. It carries the eight areas, tells the executor to check each claim against the repo and record any correction, and includes the three drift fixes. It starts after 22:00 UTC from the final main.

**Files changed:** plan/s8/engineering-doc/TASK.md (uncommitted, main checkout).

**Where it stands:** waiting: fix 2's live suite, then the merges under the gates; the docs lane after the freeze.
