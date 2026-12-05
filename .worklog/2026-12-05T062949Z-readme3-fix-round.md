**Their words:**

(no new message from the person; this entry follows the readme-3 landing review)

**What I did:**

- The readme-3 landing reviewer helper agent, on Opus, returned "rework", after 68 probes through the real hook. It told me:
  - the new README says `eval` is a limit only "with a built string", but a plain `eval rm -rf .say-once` is allowed too;
  - every other changed sentence is true;
  - the new commit example is right, and the gates are green.

  It also gave two nits.
- I wrote revision 1: fix the `eval` wording and take both nits. I resumed the same executor.

**Files changed:** plan/s7/readme-3/TASK.md (uncommitted in main).

**Where it stands:** working alone.
- Fixing: readme-3.
- Waiting on Paulo: nine items.
