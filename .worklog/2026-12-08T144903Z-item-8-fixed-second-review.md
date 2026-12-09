**Their words:**

(none since the last entry)

**What I did:**

The Sonnet executor reported Revision 5 done in two local commits: the matcher now refuses `super` in the words the program will actually see (split-quote supersede spellings added as attack cases, shown allowed before the fix), and say-once only rewrites its own sentences to the full path, never a rule's text, quote or the CLAUDE.md block. It added the Windows and symlink limits, corrected the own-text claim, quoted the Claude Code hooks doc line on deny and ask rules, and reported 1,552 tests plus ruff and mypy (docker) passing. I started a new, fresh Opus reviewer to attack it again, and a Sonnet agent to run the full live suite on both models.

**Files changed:** none (this entry only).

**Where it stands:** not finished: second review and live suite running; then push, CI, and the owner decides.
