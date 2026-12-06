# decisions fixed, re-review started

**Their words:** none since the last entry.

**What I did:**
- The Sonnet executor reported the decisions fix round done: partial clones are recognised by either git setting, and anything but a clean "not partial" answer keeps the hash redacted; a new test makes a real partial clone with the no-lazy-fetch setting removed. 792 fast tests, no-git, Python 3.9, validate and ./check green. It said a stray bytecode folder in solution/ made one packaging test fail once, and it removed it.
- I sent the same Opus reviewer back for a re-review, asking it also to find out whether the lane writes bytecode into solution/.

**Files changed:** none by me

**Where it stands:** not finished: decisions in re-review; jobs-2-3 still in review.
