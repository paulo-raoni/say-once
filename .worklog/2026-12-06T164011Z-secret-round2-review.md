# Secret lane second round done; final re-review started

**Their words:** none since the last entry.

**What I did:** The Sonnet executor reported on the second fix round:
- every weak-name chain is now linear under a per-value budget, about 0.025 s at 200 KB;
- long nested values are scrubbed to their end;
- the property test is compared against real main, with a fuzz of 6,000 strings;
- the mutations fail as predicted;
- the gates pass, with the suite at 55.8 s against the 60 s budget.

It deviated on the entropy net: instead of re-running main's entropy pass after the nested pass, it moved the nested pass to run last, so that main's passes see main's text. I treated that as an execution fork. The intent, that nothing main caught is missed, is the same, but the owner may overrule it, and I will tell the owner. I asked the same Opus reviewer to check it, especially whether entropy's cut can leave part of a nested value. This is the last round: cut or land.

**Files changed:** none by me.

**Where it stands:** not finished. The secret re-review, learn-import and said-by are running.
