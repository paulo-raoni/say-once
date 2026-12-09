# Task: release 1.0.0 (version bump and CHANGELOG), draft PR that lands last

Branch `chore/release-1.0.0`, worktree `.worktrees/release`, from main. Executor: Sonnet. The
author opens the PR as a draft. It is updated and merged on Tuesday, after the video link is in
main, then #85, then the tag.

## Owner's ask (2026-12-08)

Bump solution/.claude-plugin/plugin.json to version 1.0.0, and add a short CHANGELOG.md for 1.0.0
covering:
- the six jobs;
- secret handling;
- the extensions;
- native Windows;
- what was verified, linking docs/verified.md.
Keep it short and true to what is merged.

## What to do

1. **plugin.json.** `"version": "0.1.0"` becomes `"1.0.0"`. Search the repo for any other place
   that states the plugin's version (marketplace.json, docs, tests, the README) and list each in
   the audit. Change only those that must match, and say why.
2. **CHANGELOG.md** at the repo root, in the Keep a Changelog form, with a heading
   `## 1.0.0 - <leave the date as YYYY-MM-DD; the author sets it on release day>`.
   - At most about 30 lines.
   - Build every line from what main says today: the README (the six jobs table, the Extensions
     table, Install), docs/verified.md, docs/secrets.md, docs/limits.md.
   - Say nothing they don't say. "Verified" items say how they were verified, in words from
     docs/verified.md, and link it.
   - The Extensions table's "In the video" column is "to confirm". Do not mention the video.
3. **Check whether ./check or any test limits Markdown files at the root** (C-36-like rules, file
   lists in tests/test_packaging.py), and report it.
4. **Gates:**
   - `./check`.
   - `python3 -B tests/run_parallel.py`. Check `free -m` first: at least 2,048 MB available, or
     wait. Another long run shares the machine.
   - One commit, `chore: release 1.0.0`. No attribution, no push, no stash, no worklog entries.
     Never edit or delete TASK.md.
5. **Audit**, plan/s8/release/audit.md: each CHANGELOG line with its source (file:line), and the
   version search results.
