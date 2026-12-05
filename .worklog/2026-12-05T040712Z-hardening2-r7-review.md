**Their words:**

(no new message from the person; this entry follows the hardening-2 revision-7 report)

**What I did:**

- The hardening-2 executor helper agent, on Sonnet, reported revision 7 done in one commit. It told me:
  - readers are accepted only as bare names or from `/bin` and `/usr/bin`;
  - any prefix before a store `find` is refused;
  - glob store names are recognised for every tool, so `rm .*` now counts as naming the store;
  - the backslash rule has a test;
  - its mutations matched.
- I sent it to the same Opus reviewer, with weight on everyday commands the glob rule might newly refuse. It was running at the time of this entry.

**Files changed:** none.

**Where it stands:** working alone.
- Final check: hardening-2.
