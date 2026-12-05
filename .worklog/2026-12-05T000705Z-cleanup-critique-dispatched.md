**Their words:**

(no new message from the person; this entry follows the cleanup task critique)

**What I did:**

- The cleanup critic helper agent, on Opus, returned "accept with changes". It tested the risky items on throwaway copies of main. It told me:
  - central scrubbing would turn the plugin's own "never save a credential" instruction into "[secret]", unnoticed by the tests;
  - the `.env` cache must reset each hook run;
  - the git helper would change repository discovery;
  - merging `_who`, `_applies`, the read-only lists and the one-liner regexes, and removing `REFUSED`, each break a test or change behaviour;
  - `say-once tidy` prints 16 characters of a token from a CLAUDE.md line, because it cuts before it scrubs.
- I wrote revision 1:
  - a must-do order: the `.env` cache, the central scrub with a self-scrub test and the tidy leak fix, the backstop gap, comments, dead code;
  - optional items after those;
  - the risky merges dropped;
  - sharper timing and behaviour-diff gates.

  I logged the leftovers in `plan/hardening.md`, created the worktree, and started a Sonnet executor.

**Files changed:** plan/s7/cleanup/TASK.md, plan/hardening.md (uncommitted in main).

**Where it stands:** working alone.
- Building: cleanup.
- Waiting on Paulo: three questions.
