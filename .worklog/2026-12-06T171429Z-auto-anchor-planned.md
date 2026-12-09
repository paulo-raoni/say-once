# Renamed-file rules (auto-anchor) planned and in critique

**Their words:** none since the last entry.

**What I did:** ImportError, Marta and git-tag have all landed (PRs #67, #64 and #68), which was the owner's condition for renamed-file rules. So I wrote the auto-anchor task: when `add` gets no `--anchor`, anchor up to 3 existing paths named in the text, so a rename gives the stale line. It starts only after the status lane lands, because both own remember.py. An Opus critic is checking it now. The second CI run's Ubuntu 3.11-3.13 jobs passed; 3.9 and 3.10 were still running.

**Files changed:** plan/s8/auto-anchor/TASK.md (uncommitted).

**Where it stands:** not finished. Running: the status review, the auto-anchor critique and CI run 47677649228.
