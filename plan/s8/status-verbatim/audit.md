# Audit: status-verbatim

Model: Sonnet 5.5.

Change: `solution/commands/status.md` now tells Claude to show the output exactly, in a code block, without rewording, bullets, or added or dropped lines, and to add one short line after it only if a problem is reported. Frontmatter and `allowed-tools` unchanged.

Gates: `claude plugin validate solution` passed (warnings only, about the safety scan); `./check` all good; `tests/test_s8_status.py` 14 tests OK.

Live run (`claude -p --model sonnet --plugin-dir <worktree>/solution "/say-once:status"`, throwaway git project): the output was the screen's 10 lines inside a code block (12 lines with the fence). Only the hooks line differs from a plain run (the session sets SAY_ONCE_PROJECT). Output:

```
say-once status
Hooks ran this session: yes (SAY_ONCE_PROJECT is set; a person can also set it by hand)
Python: /usr/bin/python3 3.14.4
Project root: /tmp/tmp.O9SkhXbJGk
Rules folder: /tmp/tmp.O9SkhXbJGk/.say-once (not created yet)
Per-person data folder: known only to the hooks, not shown here
Active rules: 0 (what `list` shows)
  scoped: 0 (active, limited to paths, commands or keywords)
  blocked: 0 (active, mode block; written rules are not counted)
Ended rules: 0 (`list --all` adds them): retired 0, expired 0, stale 0, superseded 0
```
