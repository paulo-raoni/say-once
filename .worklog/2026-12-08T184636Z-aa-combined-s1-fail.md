**Their words:**

(none since the last entry)

**What I did:**

The Sonnet agent reported item 8 on the combined tree (ac543c6: item 8 plus main plus fix 2):
- the fast suite passed, 1,643 tests, and ./check passed;
- Opus passed all 15 live modules, test_s3_failures and test_h3_block included;
- Sonnet failed test_s1_remember on the run and on the re-run, with "'broken' not found in 'not given'": the rule was saved without its reason.

That module passed on Sonnet on fix 2 alone, so it is new with item 8. The logs hold no transcript. I started a fresh Opus agent to reproduce it with hook events on both trees and find the cause.

**Files changed:** none (this entry only).

**Where it stands:** not finished: item 8 cannot merge until this failure is explained (the owner's condition: the live suite matches main). Fix 2 waits on CI.
