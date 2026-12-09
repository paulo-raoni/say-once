# fix-secret-vars landed

**Their words:** none since the last entry.

**What I did:** The Opus re-review of fix-secret-vars said land, with one call for me. It reported that `PASSWORD=${A}${B}sun|rise77` keeps `|rise77`, where main scrubbed it whole by accident. Main already keeps the tail after a separator for every value (`Tr0ub4|dor9x` gives `[secret]|dor9x`), and with longer names main shows more than the branch. I judged it pre-existing rather than a regression and accepted land. I pushed, opened PR #54, merged it with a merge commit, fast-forwarded main, and removed the worktree and both branches. I recorded the separator limit, as a candidate secret-path fix, and the other limits in plan/hardening.md.

**Files changed:** plan/hardening.md (uncommitted on the main checkout).

**Where it stands:** not finished. The fix-flag-rules review is running. Waiting for the owner on 8b, the features, 4d and the status command.
