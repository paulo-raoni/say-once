**Their words:**

(none since the last entry)

**What I did:**

The Sonnet item 8 executor reported that the rerun live check passed on both models (3 Sonnet and 2 Opus runs): every say-once command went out by full path, each lone add and list got say-once's own allow from the hook, and chained commands were not allowed. It then finished the docs (both risks in docs/limits.md), tests and a mutation, and committed locally; 1,546 tests pass. It did not run ruff or mypy. I started a fresh Opus reviewer to attack the matcher and check the text rewrite, tests and docs (ruff and mypy in docker), and a separate Sonnet agent to run the full live suite on both models on the branch.

**Files changed:** none (this entry only).

**Where it stands:** not finished: item 8 review and live suite running; then push and CI, then the owner decides the merge. Main's macOS re-run still pending.
