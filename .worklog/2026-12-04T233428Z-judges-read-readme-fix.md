**Their words:**

(no new message from the person; this entry follows the judge's read, S7c)

**What I did:**

- The judge's-read helper agent, on Opus, returned "rework" for the README. Its report is `plan/s7/judges-read.md`.
  - **README:** it found four false sentences:
    - who writes rule files;
    - "every line the plugin prints is scrubbed", which it disproved through a symlinked `.say-once`;
    - "the only program it runs is git";
    - what the guard refuses.

    It also found smaller inaccuracies, a dozen omissions, and no "try it" walkthrough.
  - **Code:** plain and not obfuscated, with no eval and no hidden network. But it found duplicated splitters, scrub helpers and atomic writes, long functions, uncommented regexes, slice codes in comments, lying docstrings and dead code.
- I wrote revision 2 of the README task:
  - fix every section A finding;
  - add the needed omissions;
  - add a "Try it in five minutes" section;
  - cap at 230 lines.

  I resumed the same README executor on it.
- I logged the code findings, including the unscrubbed recall lines, in `plan/hardening.md` for a cleanup lane. It starts after blind-b and secrets-backstop land, because they share files.

**Files changed:** plan/s7/readme/TASK.md, plan/hardening.md, plan/s7/judges-read.md (written by the helper; all uncommitted in main).

**Where it stands:** working alone.
- Fixing: readme and blind-b.
- In review: secrets-backstop.
- Next: the cleanup lane's task.
