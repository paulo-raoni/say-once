# Owner's answers: macOS now, test setting, native Windows attempt, 8b reconsider

**Their words:**
[pasted: the owner's answers, drafted by the planning session and reviewed, about 35 lines. In short:
- macOS: fix now, after first checking that the plugin never compares a resolved path with an unresolved one (if it does, fix the plugin with a test);
- the no-Python tests get a test-only search-path setting, named and commented in the wrapper, with nothing skipped;
- native Windows: an attempt on its own branch after the macOS fix lands, in the order msvcrt, hook launching (verified from the docs), entry point, Python lookup and paths, then the rest. Done means the Windows CI column is green plus the owner's live check (steps in plan/look.md). Decision point Tuesday 12:00 CET. Write the plan and the 15-25 h breakdown into plan/ and show the owner first;
- 8b: explain in two lines why the fix round still said fix, and do a second round if it is under 1.5 h, file-disjoint from the macOS fix and can land before 23:00 CET;
- then land CI with its badge once Ubuntu (including 3.9 on 24.04) and macOS are green.]

**What I did:**
- I read the 8b re-review. It said "land part A only" because two holes remain:
  - the rejected-alternative cut runs past commas, so "Use X, not Y, and only after approval" erases the condition (a one-character fix);
  - condition synonyms not in the word list slip through (a known limit at best).
- I started an Opus investigator, read-only, to check whether the plugin mixes resolved and unresolved paths, reproduced with a symlinked project on Linux. It writes plan/s8/macos/investigation.md and lists the files a fix touches. That list decides whether 8b is file-disjoint from the macOS fix (8b touches scope.py).
- I started a docs researcher on how Claude Code on native Windows runs plugin hooks, for the Windows plan.
- I checked that this machine has Windows Python 3.13, py.exe and Git for Windows reachable from WSL.

**Files changed:** none.

**Where it stands:** not finished. Running: the macOS path investigation and the Windows hooks research. Next: the macOS task, the 8b second round if it is disjoint, and the Windows plan for the owner to see before it starts.
