# suite-speed: rework, held for the owner; README restructure task written

**Their words:** none since the last entry.

**What I did:**
- **suite-speed:** The Opus critic said rework. It measured the suite at 59.6 s idle on main, about 62 s once #88 and win-native land. About 37 s is 409 launches of the wrapper at about 90 ms each, nearly all of them checked cases. The task's levers save about 1 s: no test sleeps, setUp is 0.1 s, and trimming loops would weaken tests. Getting well under 60 s needs a faster wrapper launch (product code, bin/say-once, which the owner's Windows rule also reserves for the Windows branch). I put the lane on hold for the owner (Revision 1) and removed its unused worktree and branch.
- **README restructure:** I wrote plan/s8/readme-restructure/TASK.md:
  - README under 200 lines, with the details moved to docs/;
  - a nothing-lost proof;
  - the #86 and #87 facts updated;
  - the hero GIF left as a slot for the recording lane.

  I created its worktree and started a fresh Opus critique.

**Files changed:** plan/s8/suite-speed/TASK.md and plan/s8/readme-restructure/TASK.md (uncommitted).

**Where it stands:** not finished. PR #88 is held: landing it puts the suite over 60 s. Running: the README critique, and CI on #88 and feat/win-native. Waiting for the owner on three things: the suite budget, redaction (b), and the recording tools.
