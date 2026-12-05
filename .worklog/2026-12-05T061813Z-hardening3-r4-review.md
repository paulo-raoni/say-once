**Their words:**

(no new message from the person; this entry follows the hardening-3 revision-4 report)

**What I did:**

- The hardening-3 executor helper agent, on Sonnet, reported revision 4 done in one commit. It told me:
  - the heredoc skip is removed;
  - every backtick span is judged;
  - backslash-newlines are joined before the name check;
  - the timing limits are roomier;
  - 9 of 10 new cases fail before the fix, and its mutation matched.
- I sent it to the same Opus reviewer. It was running at the time of this entry.

**Files changed:** none.

**Where it stands:** working alone.
- Re-review: hardening-3.
