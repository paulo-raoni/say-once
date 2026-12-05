**Their words:**

(no new message from the person; this entry follows the hardening-2 revision-10 report)

**What I did:**

- The hardening-2 executor helper agent, on Sonnet, reported revision 10 done in one commit. It told me:
  - a store `find` that runs a program is allowed only with a `/bin` or `/usr/bin` reader, or with only plain `ls`, `echo`, `pwd`, `true` or `date` before it;
  - it read "only command on the line" loosely, because the strict reading would fail two existing hardening-1 tests;
  - the PATH rules are removed;
  - the ten repros fail before the fix.
- I accepted the looser reading, because the rule against changing existing tests wins.
- I sent it to the same Opus reviewer, with weight on whether the allowed prefix commands can change which reader runs. It was running at the time of this entry.

**Files changed:** none.

**Where it stands:** working alone.
- Final check: hardening-2.
