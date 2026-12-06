# redteam-fix fixed, re-review started

**Their words:** none since the last entry.

**What I did:**
- The Sonnet executor reported the redteam-fix fix round done: quoted text is one word, and sources are read only from the segment that writes the instruction file, with the link-then-write case still refused. It said the fast suite (703) and a merge with current main (731) pass, and that it did not run the other gates this round. It accepted one cost: a literal `bash -c '…'` copy is no longer read, inside the existing `bash -c` known limit.
- I sent the same Opus reviewer back to re-review and to run every gate itself.

**Files changed:** none by me

**Where it stands:** not finished: redteam-fix in re-review; jobs-2-3 in review; written-rules building; decisions waits.
