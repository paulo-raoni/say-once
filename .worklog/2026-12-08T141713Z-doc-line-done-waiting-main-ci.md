**Their words:**

(none since the last entry)

**What I did:**

The Sonnet doc executor reported one commit on docs/s8-quality-line: a line in docs/design.md ("How it is built") saying the tests run in CI on Ubuntu, macOS and Windows with Python 3.9 to 3.13, Windows may fail without failing the run, and a lint job runs ruff and mypy. It left README's CI row at 15 jobs because main's CI run after #125 had not finished. I started a wait on that run, so the row can be updated to 16 jobs once it is green.

**Files changed:** none (this entry only).

**Where it stands:** not finished: waiting on main's CI run; then the README row, a review, the PR. Item 8 waits on the owner.
