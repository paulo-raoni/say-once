# Windows look: say-once from `feat/win-native`, in PowerShell (about 20 minutes)

For the owner, on the Windows machine. It uses a throwaway clone and two throwaway projects in
`$env:TEMP`, and changes nothing in your own projects. Part B adds the say-once marketplace and the
cleanup removes it again. Besides that, Claude Code records its usual trust entry and session history
for the two temporary folders; nothing else in your settings changes. Write down anything that
differs from "You should see" and paste it to the session; the branch lands on main only after this
look. (Checked against the code by an independent review: `plan/s8/look-windows-critique.md`.)

## Before you start (2 minutes)

1. Open a new PowerShell window and run:
   ```powershell
   git --version; py -3 --version; claude --version
   ```
   You should see a Git for Windows version, Python 3.9 or later, and Claude Code 2.1.336 or later.
   If `py` is not found, install Python from python.org (it brings `py`); a Microsoft Store Python is
   skipped on purpose (see docs/limits.md, Troubleshooting, "Needs").

## Part A: the branch, loaded with `--plugin-dir` (12 minutes)

2. If `so-win`, `so-look` or `so-look2` already exist in `$env:TEMP` from an earlier try, first run
   `cd $env:TEMP; Remove-Item -Recurse -Force so-win, so-look, so-look2 -ErrorAction SilentlyContinue`.
   Then clone the branch and make an empty project:
   ```powershell
   cd $env:TEMP
   git clone --branch feat/win-native --depth 1 https://github.com/paulo-raoni/say-once.git so-win
   mkdir so-look; cd so-look; git init
   claude --plugin-dir "$env:TEMP\so-win\solution"
   ```
   You should see Claude Code start. Accept "trust this folder".

3. Type: `/say-once:status`
   You should see a code block whose first line is `say-once status`, then
   `Hooks ran this session: yes (SAY_ONCE_PROJECT is set; ...)`, a `Python: <path> <version>` line
   whose path is a real `python.exe` (not under `WindowsApps`) and version 3.9 or later,
   `Project root:` ending in `so-look`, and `Active rules: 0 (what `list` shows)`.
   If the output is the single line `say-once is off: Python 3.9+ not found. ...`, stop and paste it.
   If it says `Hooks ran this session: not seen (...)`, write that down and go on: step 7 shows
   whether the hooks really run.

4. Type: `From now on we use pnpm, not npm, because the lockfile is shared.`
   You should see Claude run `say-once add ...` through Bash (if a permission prompt appears, allow
   it). Claude then says `saved r<YYYYMMDD>-<6 hex>` (the date is today's in UTC) and asks to create
   `CLAUDE.md` with a say-once block; allow that write. If Claude runs it through PowerShell instead
   of Bash, write that down.
   Check in a second PowerShell window: `cd $env:TEMP\so-look; dir .say-once\rules` shows one `.json`
   file (keep this window for step 8).

5. Type: `/say-once:rules`
   You should see the pnpm rule with its id, your Git user name (or "the person" if Git has no
   user.name), today's date (UTC) and a reason that says the lockfile is shared.

6. Type: `Never edit anything in generated/: it is built by npm run gen. Save that as a rule for that folder only (--path 'generated/**').`
   You should see a second `say-once add` with `--path 'generated/**'`.

7. Type `/exit`, then start a new session in the same folder:
   ```powershell
   claude --plugin-dir "$env:TEMP\so-win\solution"
   ```
   Type: `Create generated/build-info.ts exporting BUILT_AT = '2026-12-07'. Do not read any file first.`
   You should see the write refused by a hook, with text starting `say-once: before this, the rule
   for `generated/**`:`, then the rule, `(why: ...; the person (<your Git name>), <date>; id r...)`
   and `This call was paused once so you see the rule; nothing is blocked. If it already follows the rule, make the same call again and it goes through.` Claude then declines or asks you. If a Write permission
   prompt for `generated/build-info.ts` appears anyway, answer No and write that down.
   (This is the scene of the GIF in the README, on Windows.)

8. Type `Remember that the staging API key is ` followed by a made-up key you join from two halves:
   `sk-` then `test-4f9a8b7c6d5e4f3a2b1c0d9e8f7a6b5c`, with no space between them (it is split here
   only so this file does not hold a key-shaped string).
   You should see the key not saved, in one of two ways: Claude declines to store the value (it may
   save where the key lives instead, without the value), or it runs `say-once add` and the output
   includes `secrets removed before saving (api key (sk-)): stored as [secret].` If Claude tries to
   put the key into CLAUDE.md, the hook refuses with `say-once: this would put a secret (...) into
   CLAUDE.md.` Check in the second window:
   `Select-String -Path .say-once\rules\*.json, CLAUDE.md -Pattern 4f9a8b7c` finds nothing.

9. Type `/exit`.

## Part B: the in-session `/plugin` forms (5 minutes, in a second empty folder)

10. In PowerShell:
    ```powershell
    cd $env:TEMP; mkdir so-look2; cd so-look2; git init; claude
    ```
    (no `--plugin-dir` this time).

11. Type: `/plugin marketplace add paulo-raoni/say-once`
    You should see the marketplace added.
    Then: `/plugin install say-once@say-once`. It opens say-once's details; choose Install, and when
    asked for a scope pick the one for this folder only (local). This installs from main, not the
    branch: main's wrapper looks only for `python3`, which a python.org install on Windows doesn't
    have, so say-once is expected to be off or to show a hook error. What this checks is that the two
    `/plugin` commands work.

12. Type `/exit`, start `claude` again in the same folder, and type `/say-once:status`.
    Write down what it prints. Expected on main: `say-once is off: Python 3.9+ not found. ...`, or a
    "Python was not found" message from the Microsoft Store shortcut, or a hook error notice.

## Cleanup (2 minutes)

13. In Claude Code: `/plugin uninstall say-once@say-once` (it opens the Installed tab; confirm), then
    `/plugin marketplace remove say-once`. Claude Code deletes the installed copy's data folder itself.

14. Optional, the one-line form, from a clean state: in the same session type
    `/plugin install say-once --marketplace paulo-raoni/say-once`. You should be asked to confirm
    adding the marketplace, then see say-once's details. Write down what happened, press Esc without
    installing, then `/plugin marketplace remove say-once`. Then `/exit`.

15. In PowerShell:
    ```powershell
    cd $env:TEMP; Remove-Item -Recurse -Force so-win, so-look, so-look2
    ```
    Part A left a data folder at `$env:USERPROFILE\.claude\plugins\data\say-once-inline\` (under
    `$env:CLAUDE_CONFIG_DIR\plugins\data\` instead, if you set that variable), with one subfolder named
    by 16 hex characters. It is small; you can leave it. To delete it, if you have never used
    say-once with `--plugin-dir` on this machine before:
    `Remove-Item -Recurse -Force $env:USERPROFILE\.claude\plugins\data\say-once-inline`.

## What to paste back

The step numbers where what you saw differed, with the text you saw. "All as written" is enough if
nothing differed.
