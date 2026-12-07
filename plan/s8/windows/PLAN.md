# Native Windows: plan and breakdown (for the owner's look before it starts)

Author: the planning and landing session, Opus 5.5, 2026-12-06 about 18:15 UTC. Source: the owner's
answer of 2026-12-06 (item 3), the first CI run (`plan/s8/ci/first-run.md` on `ci/s8-actions`), and
a docs check of how Claude Code on Windows runs plugin hooks (below). Nothing here has started.

## Rules of the attempt (the owner's)
- One branch, `feat/win-native`, its own worktree. It never touches main until it passes; it starts
  after the macOS fix lands; nothing else that touches `hooks.json`, `bin/say-once` or `state.py`
  runs beside it.
- Order: locking, then how hooks are launched, then the entry point, Python lookup and paths, then
  whatever the tests reveal. The same review and secret checks as any lane.
- Done = the Windows CI column green (all five Python versions) **and** the owner's live check in
  Claude Code on Windows in a sample folder (steps go into `plan/look.md`).
- Decision point Tuesday 12:00 CET. Not done: it stays on its branch, the README says "native
  Windows: in progress on branch `feat/win-native`", nothing is merged.

## What the docs say about hooks on Windows (verified from code.claude.com, 2026-12-06)
- A hook `command` without `args` runs in a shell: `sh -c` on macOS and Linux, **Git Bash on
  Windows, or PowerShell when Git Bash isn't installed** (hooks reference). A per-hook `shell` field
  takes `"bash"` or `"powershell"`. `CLAUDE_CODE_GIT_BASH_PATH` points to `bash.exe`.
- `${CLAUDE_PLUGIN_ROOT}` is substituted with forward slashes on Windows (`C:/Users/...`) except in
  exec-form or PowerShell hooks (plugins reference, "Quoting and path separators").
- Without Git Bash, a PreToolUse hook that fails blocks the action ("blocking because Git Bash
  wasn't found"). So a plugin whose sh hook cannot start under PowerShell would block every tool
  call. That is the one dangerous case.
- No per-OS `command` is documented; `shell` is the only switch.
- Not verified by the docs, only by a live run: whether bin/say-once actually runs under Git Bash
  with the substituted path; community reports (not official) of backslashes stripped and of WSL's
  `bash.exe` picked over Git Bash, some marked fixed in unknown versions.

Consequence: the existing sh wrapper can stay the entry point on Windows **when Git Bash is
present**. That is the smallest design and matches what Claude Code itself recommends (Git for
Windows). Without Git Bash the hooks would fail and block; making that case safe needs a second
entry (a `.ps1` through `"shell": "powershell"`), which cannot be chosen per OS in hooks.json.

## Decision for you, one line
Support native Windows **with Git for Windows installed** (the README says so, and the wrapper
works under Git Bash), or also without it (a PowerShell entry, +6 to 10 h, and hooks.json would
then run PowerShell everywhere or need a launcher trick)? Recommended: with Git Bash only.

## Breakdown (hours, with Git Bash only; the CI run and the fast loop below)

| # | Step | Files | Hours |
|---|---|---|---|
| W1 | Locking: `state.py` uses `msvcrt.locking` on Windows (a byte-range lock on a lock file), flock elsewhere; a concurrency test that runs on both | `state.py`, tests | 3-5 |
| W2 | Hook launch: the wrapper under Git Bash. Python lookup on Windows: `py -3`, then `python`, never the Microsoft Store stub (`...\WindowsApps\python3.exe`, which opens the Store); CRLF-safe; the plugin root as `C:/...` | `bin/say-once`, tests | 2-4 |
| W3 | Tests that start `bin/say-once` directly (98 errors, WinError 193): a test helper runs it through `bash` on Windows, as Claude Code does. `dirname`/`uname` symlinks in the wrapper tests replaced | `tests/support.py`, test_packaging | 2-3 |
| W4 | Paths: drive letters, backslashes in tool file paths, case-insensitive compare, `os.sep` in glob and anchor matching, `C:/` vs `C:\` from Claude Code | scope, guard, backstop, expire, remember, written | 3-6 |
| W5 | The rest the 860 tests reveal once modules import: symlink tests (privilege on runners), `make` in the sample maker, `encoding="utf-8"` everywhere the product opens text | various | 2-5 |
| W6 | README ("native Windows: needs Git for Windows; verified by CI and one live check"), `plan/look.md` steps for the owner's live check | README, plan | 1 |
| | Reviews, one fix round per step, CI rounds | | 2-3 |
| | **Total** | | **15-27** |

W4 and W5 are the uncertain ones: their size is unknown until the 37 modules import (after W1).

## The fast loop on this machine
- A throwaway copy of the branch on the Windows side (`C:\Users\<you>\AppData\Local\Temp\say-once-win`,
  made by `git clone` of the local repo), run from WSL as
  `"/mnt/c/Program Files/Python313/python.exe" -B -m unittest discover -s tests`; Git Bash at
  `C:\Program Files\Git\bin\bash.exe`. Present and checked: Python 3.13, `py.exe`, Git for Windows.
- Never the owner's Windows Claude config; no Claude Code run on Windows by me (the live check is
  the owner's). CI stays the authority: each step ends with one push of the branch, read on the
  Windows column.
- `HOME` and `USERPROFILE` point inside the copy; `CLAUDE_PROJECT_DIR` is not set (W3 review: the
  in-process tests read it first). PATH is set explicitly, with no WindowsApps folder.
- The copy is deleted at the end of each session.

## Order of the evening
macOS fix lands, then CI with its badge, then W1 starts (Sunday night or Monday), only after your
yes on this plan and your one-line answer above.
