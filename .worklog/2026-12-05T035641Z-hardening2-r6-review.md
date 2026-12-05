**Their words:**

(no new message from the person; this entry follows the hardening-2 revision-6 report)

**What I did:**

- The hardening-2 executor helper agent, on Sonnet, reported revision 6 done in one commit. It told me:
  - a `find` naming the store is allowed only with plain words and read-only predicates;
  - all review repros fail before the fix and pass after;
  - the read controls are allowed, and `-name '*.{json,md}'` is refused, as accepted;
  - its two mutation predictions were wrong, because the layers overlap, and the audit says so.
- I sent it to the same Opus reviewer. It was running at the time of this entry.

**Files changed:** none.

**Where it stands:** working alone.
- Final check: hardening-2.
