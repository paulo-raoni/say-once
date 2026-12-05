**Their words:**

(no new message from the person; this entry follows the hardening-2 revision-8 report)

**What I did:**

- The hardening-2 executor helper agent, on Sonnet, reported revision 8 done in one commit. It told me:
  - the glob rule is fully reverted;
  - a store `find` is refused when PATH is set anywhere in the command line;
  - the six everyday cleanups are allowed again as controls;
  - its mutation matched, and the gates are green.
- I sent it to the same Opus reviewer. It was running at the time of this entry.

**Files changed:** none.

**Where it stands:** working alone.
- Final check: hardening-2.
