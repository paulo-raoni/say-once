**Their words:**

(none since the last entry)

**What I did:**

The fresh Opus investigator could not reproduce item 8's test_s1_remember failure.
- **Reruns:** 9 Sonnet runs, 6 of them on the combined tree, all saved the rule with its reason.
- **Hooks:** every add call by the full path got item 8's allow, and the guard never denied.
- **Meaning of "not given":** it is only the default when `--why` is left out. A refused add would have saved no rule, so in the two failing runs Sonnet itself left out `--why`.
- **What differs on the combined tree:** only the full path in the skill and the prompt hint. Nothing shows that this lowers how often Sonnet passes `--why`.
- **Its proposal:** no code fix. It also suggested making the test more tolerant; I did not take that, since no test is weakened to make a change pass.

#132's CI on e1a7f7f is still waiting for runners. I asked the owner whether this counts for item 8's condition that the live suite match main.

**Files changed:** none (this entry only).

**Where it stands:** waiting for the owner on item 8 (21:00 UTC); fix 2 waits on CI runners.
