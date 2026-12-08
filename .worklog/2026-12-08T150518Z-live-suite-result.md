**Their words:**

(none since the last entry)

**What I did:**

The live-suite agent corrected itself: on Opus all 15 modules passed on the first run; on Sonnet 14 of 15, the only failure the known test_s3_failures (first run and re-run), which also fails on main. It had already deleted its logs, so this rests on its report. I checked that no e2e or claude -p process is left, and removed the landed ruff lane's scratch folder. The suite ran on 897d65a; the later commits change only docs, one unit test and the plan audit.

**Files changed:** none (this entry only).

**Where it stands:** not finished: waiting on #126's CI; then the owner decides the merge.
