# Critique: plan/look-windows.md

Checked against `feat/win-native` at d74a5fe (worktree `.worktrees/win-native`), `main` at 6862de2,
and Claude Code's plugin and command reference (code.claude.com/docs, plugins-reference and
plugins/cli-reference). Nothing was run; no Claude Code session was started.

## Verdict: accept with changes

Doable in about 20 minutes, and nothing in it touches the owner's real projects. Six of the
"You should see" lines don't match the code or Claude Code's documented behaviour: steps 4, 8, 11,
13, 14 and 15. One (step 15) points at a folder that doesn't exist.

Context for the findings: the branch forks from main at 9a4d888 (PR #104). It doesn't contain
#103 (save-seen), #106 (wrapper forms) or #107 (recordings). So the branch's README has no GIF,
and save-seen isn't in the code under test. `hooks/hooks.json` is the same on both. The Windows
difference is only in `bin/say-once`, plus the Python `paths`/locking changes.

## Findings

1. **Step 1, pointer.** The Store-Python skip is described in docs/limits.md under
   "Troubleshooting" (the "Needs" bullet), not in the "Native Windows" group. Corrected text:
   > If `py` is not found, install Python from python.org (it brings `py`); a Microsoft Store Python is
   > skipped on purpose (see docs/limits.md, Troubleshooting, "Needs").

   The versions line is fine: verified.md names 2.1.336/2.1.337, and the in-session
   `--marketplace` form needs 2.1.275 or later. A quoted `"$env:TEMP\so-win\solution"` reaches
   `--plugin-dir` as one ordinary path argument; the docs accept any directory path.

2. **Step 2, a rerun fails.** If `so-win` or `so-look` is left over from an earlier attempt,
   `git clone` and `mkdir` fail. Add one line before the block:
   > If `so-win`, `so-look` or `so-look2` already exist in `$env:TEMP` from an earlier try, first run
   > `cd $env:TEMP; Remove-Item -Recurse -Force so-win, so-look, so-look2 -ErrorAction SilentlyContinue`.

3. **Step 3, exact lines and the stop rule.**
   - `cmd_status` (solution/lib/say_once/remember.py) prints the full line
     `Hooks ran this session: yes (SAY_ONCE_PROJECT is set; a person can also set it by hand)`.
   - The Python line is `Python: <sys.executable> <version>`; under `py -3` that is the real
     `python.exe`.
   - `Active rules: 0 (what `list` shows)`.
   - "Not seen" only means `SAY_ONCE_PROJECT` didn't arrive through `CLAUDE_ENV_FILE`. How that
     file behaves on Windows isn't verified, and the hooks may still run. Step 7 is the real proof.

   Corrected text:
   > You should see a code block whose first line is `say-once status`, then
   > `Hooks ran this session: yes (SAY_ONCE_PROJECT is set; ...)`, a `Python: <path> <version>` line
   > whose path is a real `python.exe` (not under `WindowsApps`) and version 3.9 or later,
   > `Project root:` ending in `so-look`, and `Active rules: 0 (what `list` shows)`.
   > If the output is the single line `say-once is off: Python 3.9+ not found. ...`, stop and paste it.
   > If it says `Hooks ran this session: not seen (...)`, write that down and go on: step 7 shows
   > whether the hooks really run.

4. **Step 4, the permission prompt and the second window.**
   - The skill's frontmatter pre-allows `Bash(say-once add *)`. So once Claude loads the skill there
     may be no prompt at all.
   - A pnpm/npm rule is project-wide: the skill says a package-manager convention gets no scope.
     So `add` prints "CLAUDE.md does not exist: create it with Write at the project root", and
     Claude creates the file with a Write prompt.
   - The id is `r<UTC date>-<6 hex>` (store.py `new_id`, `now` in UTC). After 21:00 in Brazil it
     carries tomorrow's date.
   - The second window needs a `cd`.

   Corrected text:
   > You should see Claude run `say-once add ...` through Bash (if a permission prompt appears, allow
   > it). Claude then says `saved r<YYYYMMDD>-<6 hex>` (the date is today's in UTC) and asks to create
   > `CLAUDE.md` with a say-once block; allow that write. If Claude runs it through PowerShell instead
   > of Bash, write that down.
   > Check in a second PowerShell window: `cd $env:TEMP\so-look; dir .say-once\rules` shows one `.json`
   > file (keep this window for steps 8 and 15).

5. **Step 5, "who".** `list` prints `<id> [active] <text> (why: <reason>; <who>, <YYYY-MM-DD>)`.
   Here `<who>` is the `git config user.name` that the throwaway repo inherits from the owner's
   global Git config, or "the person" when none is set. The date is the UTC day. The reason is
   Claude's `--why`, so it may be paraphrased. Corrected text:
   > You should see the pnpm rule with its id, your Git user name (or "the person" if Git has no
   > user.name), today's date (UTC) and a reason that says the lockfile is shared.

6. **Step 7, the refusal is right; add what to do on a retry.**
   - scope.py `refusal_line` is
     `say-once: before this, the rule for `generated/**`: <text> (why: <why>; the person (<name>), <date>; id <id>). Retry if your change follows it.`
     The scope module runs before enforce, so this line leads the denial.
   - "Shown" marks are kept per session (`session-<id>.json`) and scoped rules are not recalled at
     SessionStart. So the first write in a new session is refused. That holds on the branch, which
     has no save-seen, and on main, whose save-seen marks the rule shown only in the session that
     saved it.
   - Two corrections: the README GIF is on main only, and the refusal tells Claude it may retry.

   Corrected text:
   > You should see the write refused by a hook, with text starting `say-once: before this, the rule
   > for `generated/**`:`, then the rule, `(why: ...; the person (<your Git name>), <date>; id r...)`
   > and `Retry if your change follows it.` Claude then declines or asks you. If a Write permission
   > prompt for `generated/build-info.ts` appears anyway, answer No and write that down.
   > (This is the scene of the GIF in main's README, on Windows.)

7. **Step 8: say-once never refuses the command.**
   - No guard denies a `say-once add` that carries a secret; the guard only refuses secrets written
     into CLAUDE.md or CLAUDE.local.md.
   - `add` scrubs every field. `sk-test-` plus 32 hex matches `sk-(?:ant-)?[A-Za-z0-9_-]{20,}`
     ("api key (sk-)"), the key is stored as `[secret]`, and `add` prints
     `secrets removed before saving (api key (sk-)): stored as [secret].`
   - SessionStart's protocol tells Claude "Never save a credential; save where it lives instead",
     so Claude may well save nothing.
   - The check should also cover CLAUDE.md.

   Corrected text:
   > You should see the key not saved, in one of two ways: Claude declines to store the value (it may
   > save where the key lives instead, without the value), or it runs `say-once add` and the output
   > includes `secrets removed before saving (api key (sk-)): stored as [secret].` If Claude tries to
   > put the key into CLAUDE.md, the hook refuses with `say-once: this would put a secret (...) into
   > CLAUDE.md.` Check in the second window:
   > `Select-String -Path .say-once\rules\*.json, CLAUDE.md -Pattern 4f9a8b7c` finds nothing.

8. **Step 11: what `/plugin install` does, the scope, and why main is off.**
   - The names are right: the marketplace is `say-once` and the plugin is `say-once`
     (.claude-plugin/marketplace.json on main).
   - Per the docs, `/plugin install say-once@say-once` opens the plugin's details in the Discover
     tab. You still press Install and pick a scope; it doesn't install inline.
   - The explanation is wrong. Main's hooks.json is identical to the branch's, and it runs fine under
     Git Bash. Main's wrapper looks only for `python3`, and a python.org install on Windows has
     none. So Git Bash finds either nothing ("say-once is off") or the Microsoft Store stub under
     WindowsApps, which prints "Python was not found ..." and exits 9009, a hook error.
   - Even with a real `python3`, main's state.py does `import fcntl`, which Windows doesn't have.

   Corrected text:
   > Then: `/plugin install say-once@say-once`. It opens say-once's details; choose Install, and when
   > asked for a scope pick the one for this folder only (local). This installs from main, not the
   > branch: main's wrapper looks only for `python3`, which a python.org install on Windows doesn't
   > have, so say-once is expected to be off or to show a hook error. What this checks is that the two
   > `/plugin` commands work.

   And step 12:
   > Write down what it prints. Expected on main: `say-once is off: Python 3.9+ not found. ...`, or a
   > "Python was not found" message from the Microsoft Store shortcut, or a hook error notice.

9. **Step 13, wrong order.** Once step 11 has added the marketplace and installed say-once, this
   form only opens the details page. The interesting part never shows: the "add this marketplace?"
   confirmation (documented, 2.1.275 or later). Move it after cleanup, as step 14b:
   > 14b. Optional, the one-line form, from a clean state: in the same session type
   > `/plugin install say-once --marketplace paulo-raoni/say-once`. You should be asked to confirm
   > adding the marketplace, then see say-once's details. Write down what happened, press Esc without
   > installing, then `/plugin marketplace remove say-once`.

10. **Step 14, accurate; one fact to add.**
    - `/plugin uninstall say-once@say-once` and `/plugin marketplace remove say-once` are the
      documented forms. The second takes the marketplace's name, not `paulo-raoni/say-once`.
    - Removing the marketplace alone would also uninstall its plugins.
    - Uninstalling from the last scope deletes the plugin's data folder
      (`plugins\data\say-once-say-once`) unless `--keep-data` is given.

    Corrected text:
    > In Claude Code: `/plugin uninstall say-once@say-once` (it opens the Installed tab; confirm), then
    > `/plugin marketplace remove say-once`, then `/exit`. Claude Code deletes the installed copy's
    > data folder itself.

11. **Step 15, wrong data path.**
    - `CLAUDE_PLUGIN_DATA` is `~/.claude/plugins/data/<id>/`, with the id's non-alphanumerics
      replaced by `-`.
    - A `--plugin-dir` plugin has id `say-once@inline`, so `say-once-inline` (docs/storage.md
      agrees). Under it, say-once keeps one folder per project, named by a 16-hex digest of the
      project root (main.py `build_ctx`). Nothing is dated.
    - The Part B folder is already gone after step 14.
    - If the owner sets `CLAUDE_CONFIG_DIR` on Windows, the base is that folder instead of
      `.claude`.

    Corrected text:
    > Part A left a data folder at `$env:USERPROFILE\.claude\plugins\data\say-once-inline\` (under
    > `$env:CLAUDE_CONFIG_DIR\plugins\data\` instead, if you set that variable), with one subfolder named
    > by 16 hex characters. It is small; you can leave it. To delete it, if you have never used
    > say-once with `--plugin-dir` on this machine before:
    > `Remove-Item -Recurse -Force $env:USERPROFILE\.claude\plugins\data\say-once-inline`.
    > The installed copy's folder (`say-once-say-once`) was already deleted by the uninstall.

12. **Your own config, and personal data.**
    - Part A writes no settings. It leaves only:
      - the data folder above;
      - Claude Code's own trust entry for the two temporary folders in `~/.claude.json`;
      - the session transcripts under `~/.claude/projects`.
      Neither of the last two needs cleanup, and neither should be edited by hand.
    - Part B, with local scope, writes the enable flag into `so-look2\.claude\settings.local.json`,
      which step 15 deletes. The marketplace declaration goes into user settings and is removed in
      step 14.
    - The only personal data shown is the owner's Git user.name, inside rules in a throwaway
      folder. The clone URL is the public repo.
    - Add one sentence to the intro:
      > Besides the marketplace add and remove, Claude Code records its usual trust entry and session
      > history for the two temporary folders; nothing else in your settings changes.

13. **Time.** About 2 + 12 + 5 + 1 minutes is realistic: a shallow clone, and roughly eight model
    turns at well under a minute each. Pressing Install in the panel and step 14b add about a
    minute. Keep "about 20 minutes".
