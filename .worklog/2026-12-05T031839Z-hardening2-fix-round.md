**Their words:**

(no new message from the person; this entry follows the hardening-2 landing review)

**What I did:**

- The hardening-2 landing reviewer helper agent, on Opus, returned "rework" for one finding. A `find` with deeply nested or very long brace expansion, or `$'-delete'` quoting, still deletes the store, which is the form item 2 set out to close. It told me everything else holds:
  - the "already scrubbed" mark leaked nothing in 204 hand-planted cases, and its harness caught 28 leaks when neutered;
  - there is no regression, and the plugin's own words are intact;
  - all gates are green;
  - the main checkout is clean.
- I wrote revision 2: treat unexpanded or limit-hit braces and `$'…'` words as writes in a store `find`.
- I logged the other leftovers in `plan/hardening.md`, and resumed the same executor for its one fix round.

**Files changed:** plan/s7/hardening-2/TASK.md, plan/hardening.md (uncommitted in main).

**Where it stands:** working alone.
- Fixing: hardening-2.
- Waiting on Paulo: seven questions.
