**Their words:**
(none since the last entry; only a helper-agent report arrived)

**What I did:**
- The independent attack review of item 8 said "land":
  - about 60 bypass attempts through the real hook all got no decision;
  - the allowed subcommands are read-only or save/annotate a rule;
  - a crash never becomes an allow;
  - the two changed tests are stricter; no new own_text words;
  - the live e2e permissions test on Sonnet passed (8 passed, 1 skipped), with the hook's allow seen live;
  - its mutation (any path ending in say-once) failed exactly the three predicted tests.
- It named three residual risks. I closed the one that is a real hole with Revision 2: the allow takes only the plugin's full-path entry point and a bare `say-once` (found through PATH, so a project `.venv/bin` could shadow it) no longer counts, and a relative plugin root is refused. Sent it back to the executor with a merge of main.
- The other two go to the owner to accept:
  - Claude can save a rule in the person's name with no prompt;
  - `git ls-files` (in add --path/--forbid and check) honours a core.fsmonitor command already in .git/config, now with no prompt.

**Files changed:** plan/s8/auto-allow/TASK.md (Revision 2; copy in the worktree).

**Where it stands:** Not finished. Item 8 Revision 2 and item 9 Revision 2 are being built. Item 8 merges only after the owner accepts the two risks.
