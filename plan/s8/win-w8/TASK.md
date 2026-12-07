# W8: the last Windows failure, and an account of every Windows skip (branch `feat/win-native`)

Author: the planning and landing session, Opus 5.5, 2026-12-07. Executor: Sonnet.
Worktree `/home/raoni/projects/say-once/.worktrees/win-native`.

Windows CI run 47847316448 (branch at f794a42): Python 3.9 and 3.10 green; 3.11, 3.12 and 3.13 each
fail one test, `test_s8_shared_helpers Cache.test_a_file_replaced_outside_the_store_is_seen_by_the_folder_stamp`
(`AssertionError: Lists differ: [{'id': 'r2026...', 'text': 'Use p...'}] != []`). Skips on Windows
went from 61 (run 47763581422) to 108.

## Step 1: investigate, then stop (no code change in this step)
Read the logs yourself: `gh run view 47847316448 --json jobs`, then
`gh api repos/paulo-raoni/say-once/actions/jobs/<id>/logs` for `windows-latest / py3.12` and
`py3.10` (save logs only under `/tmp/claude-1000/s/210135349012/scratchpad/w8/`, remove only that).
1. The cache failure: read the test and the folder-stamp code it exercises. Say whether a Windows user
   would see it (a rule file replaced by hand, say by `git checkout`, not noticed until when?) or it is
   a test-only timing/resolution effect (folder mtime resolution, same-second replace). Why 3.11+ and
   not 3.9/3.10? Evidence from code and the log.
2. The skips: list every test skipped on Windows (module, test, reason), grouped by reason, and mark
   each: (a) expected and owner-approved (W7: redaction (b), 0600, change time, symlink time),
   (b) Windows lacks the feature for good reason (symlinks need admin, etc.), or (c) suspicious: a
   test that could run on Windows and is skipped by a broad mark, or a skip that hides a user-visible
   Windows difference with no limits line. Explain the 61 to 108 jump (which modules came in with the
   merges of main and which skips are new).
Write both into `plan/s8/win-w8/audit.md` (create the folder in the worktree), commit it as
`docs(plan): W8 investigation`, and stop. The author writes step 2 from it.

Rules: never edit or delete TASK.md; never edit .git/info/exclude; never git stash; never rebase; do
not push; do not dispatch CI; no AI attribution; never set CLAUDE_CONFIG_DIR, never read credentials,
never start Claude Code, never run a python under WindowsApps; no worklog entries.
