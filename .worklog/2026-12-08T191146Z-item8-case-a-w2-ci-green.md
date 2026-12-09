**Their words:**

(none since the last entry)

**What I did:**

The Opus rerun agent finished item 8's live reruns with transcripts kept, on the combined tree (item 8 + main + fix 2).
- **test_h3_block:** 5 of 5 passed. Each add carried `--why` and got item 8's allow; no edit was denied or blocked.
- **test_s1_remember:** 4 of 5 passed. The failing run's transcript shows the only add Claude sent had no `--why`, while the hook gave `"permissionDecision": "allow", "permissionDecisionReason": "say-once own command that only reads or saves a rule"`. Claude's turn said it recorded the reason, but it put it only in the rule text.

That is case (a), model variance. I started a Sonnet executor to add the note to the test, comment only.

Fix 2's CI on 08d9a81 is 16/16 green, Windows included; its live suite is in its Opus half, and I started a wait for it.

**Files changed:** none in this entry.

**Where it stands:** not finished: fix 2 merges when its live suite matches main; then item 8 merges main, pushes, CI, and merges by 21:00 UTC; then the cache.
