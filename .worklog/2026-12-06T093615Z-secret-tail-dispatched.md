# fix-secret-tail dispatched; a larger leak found

**Their words:** none since the last entry.

**What I did:** The Opus critic accepted fix-secret-tail with changes, 8 findings. These are its main points:
- The flag and `-p` passes leak the same tail.
- A short head leaks the whole value.
- The task's candidate rule scrubs real structure.

It built and tested a precise rule in a scratch copy. I applied it as Revision 1 and decided to accept four cases of over-scrubbing (such as `TOKEN=abc123;make test` losing `;make`). I started a Sonnet executor.

The critic also found a larger leak on main: `config: DB_PASSWORD=...` and `env:DB_PASSWORD=...` keep the whole secret. I recorded it in plan/hardening.md as a blocker, and it will be the next lane on secrets.py.

**Files changed:** plan/s8/fix-secret-tail/TASK.md and plan/hardening.md, uncommitted on the main checkout.

**Where it stands:** not finished. The secret-tail executor and the fix-flag-rules review are running. Waiting for the owner on 8b, the features, 4d and the status command.
