# Audit: S7 lane "readme"

Model: Sonnet 5.5 (`claude-sonnet-5-5`). Branch `docs/readme`. Only `README.md` and this file changed.
Task file followed with Revision 1 winning where they differ. No conflict with the repo's CLAUDE.md.

## Gates

1. `./check`: PASS on README ("180 lines"), PASS "no secrets: 153 files looked at", all good.
2. Commands: `solution/bin/say-once --help` lists `add, block, forget, list, why, strike, unblock,
   supersede, tidy`. Each one's own `--help` was run; every flag in the README appears there (`--text`,
   `--why`, `--quote`, `--by`, `--fails`, `--until-date/-path-exists/-path-absent/-branch/-text`,
   `--anchor`, `--supersedes`, `--all`, `--path`, `--command`). Slash commands exist as
   `solution/commands/{rules,forget,unblock}.md`.
3. Run once, in this worktree:
   - `python3 -B -m unittest discover -s tests`: 423 tests, OK, 16.4 s.
   - `python3 -B -m unittest discover -s tests/e2e`: 6 skipped, OK (no `SAY_ONCE_E2E`).
   - `./try-plugin /tmp/readme-smoke-XXXX -p "say hi" --model haiku`: printed "Trying your plugin on ..."
     and a one-line greeting, exit 0. The throwaway folder, its transcript folder and its data folder
     were removed; `ls` shows all gone. (No project data subfolder had been created.)
   - `claude plugin install --help`: `--marketplace <source>` takes `owner/repo`, so the shell form
     `claude plugin install say-once --marketplace paulo-raoni/say-once` is confirmed. The slash form
     `/plugin install say-once --marketplace paulo-raoni/say-once` is the brief's checklist form
     (challenge README, "Submission checklist"). I could not run `/plugin` from inside a session.
     `claude plugin uninstall --help` confirms `--keep-data` and `~/.claude/plugins/data/{id}/`.
     The `/plugin uninstall` slash form was not run.

## Claim -> evidence (solution/ paths)

- Python 3.9+: `bin/say-once:18`. Off without Python: `bin/say-once:37-42` (SessionStart line, else exit 0).
- macOS/Linux: `lib/say_once/state.py:11` (`import fcntl`).
- Root without git: `main.py:59-74` (`project_root`, walks to `.say-once` or `.git`, else start folder).
- No git name: `remember.py:230`. Branch conditions need git: `expire.py:227-229`, `expire.py:137-142`.
  Date and path conditions do not call git.
- No network: grep for `urllib|http|socket|curl|wget|requests|ssl` over `lib bin hooks` hits only
  `secrets.py:13` (`from urllib.parse import quote, quote_plus`). Subprocess: only `git`
  (`expire.py:115`, `remember.py:107`, `enforce.py:312`). Git subcommands: `expire.py:138-642`,
  `remember.py:216,230`. `GIT_OPTIONAL_LOCKS=0`: `expire.py:100`.
- Writes: grep for write/mkstemp/makedirs/replace/unlink over `lib` gives only `store.py:377-385,479-486`
  (rules), `store.py:689-710` (watcher deletes), `store.py:749-757` (fingerprints in data dir),
  `state.py:33-65` (session state, lock), `main.py:147-151` (`CLAUDE_ENV_FILE` line).
  No write to CLAUDE.md: `block_on_disk` only reads (`store.py:322`).
- Data folder: `main.py:81-83` (`$CLAUDE_PLUGIN_DATA/<16 hex of sha256 of root>`, hooks only; the CLI gets none).
  Values at most 64 chars: `state.py` docstring. Fingerprints: `store.py:727-760`. `say-once-inline` is
  the id for `--plugin-dir` (critique finding 1; seen in `ls ~/.claude/plugins/data`). No pruning: critique finding 3.
- Rule fields, statuses, kinds: `store.py:26-32`, `store.py:112-190`. Strikes in the rule file: `enforce.py:583-593`.
- Block markers and 25 lines of unscoped active rules: `store.py:35-37`, `store.py:57-59`, `store.py:305-319`.
  Claude applies it with Edit: `solution/skills/say-once/SKILL.md` and the slash commands.
- Watcher deletes non-rule entries and links, never targets: `store.py:769-785` docstring, `store.py:676-710`.
  Hooks: `store.py:908-920`.
- `.env` reads, 200 files, memory only: `secrets.py:185`, `secrets.py:305-330`.
- Six hook events, `*` matcher on Pre/Post/PostFailure: `hooks/hooks.json`. Dispatcher and modules: `main.py:18-20,164-190`.
- Job 1: `remember.py:361-440`, cue text `remember.py:75-90`. Job 2: `scope.py:483-521`.
  Job 3: `expire.py:762-858`, `_end_rules` `expire.py:441-464`, `_ask_text` `expire.py:467-485`.
  Job 4: `failures.py:416-507`. Job 5: `tidy.py:387-447`.
  Job 6: `enforce.py:386-540`, `STRIKES_TO_BLOCK=2` at `enforce.py:34`, lift refusal `enforce.py:446-466`.
- Guard: `guard.py:253-290` (store writes always refused; instruction files only when the text holds a secret).
- Scrubber token shapes: `secrets.py:18-30`.
- Known limits: `plan/hardening.md` rows "S1 review of fixes" (both), "S3 landing review", "S4 landing review".

## Dropped or changed on purpose

- No "coming" backstop sentence (Revision 1, item 7); the lane that lands it adds its own line.
- No quoted refusal or nudge text, no "after <command>" example (item 8).
- No claim of an error message without Python or git: the code exits 0 silently (item 10).
- `say-once block` is described as printing the CLAUDE.md block, not blocking a rule.

## Not verified, owner only

- `/plugin install` and `/plugin uninstall` slash forms inside a live session.
- That the repo is public at `paulo-raoni/say-once`.
- Line numbers are from main at `8b32f57`; `blind-b` and `secrets-backstop` may shift them.

## Fix round (Revision 2, from `plan/s7/judges-read.md`)

Gates re-run: `./check` all PASS (README 226 lines); `--help` run again for all nine commands
(all exit 0). Line numbers below are in the unchanged `solution/` of main `8b32f57`.

- A1, A14, A15, A16, A20 (who writes rule files, committed name/session/quote, watcher deletions,
  lock files and fingerprints): hooks rewrite rules: `expire.py:441-465`, `enforce.py:486-518`,
  `remember.py:366`, `store.py:631,769-867`. Name: `remember.py:230`; session and quote:
  `store.py:132-143`. Watcher: `store.py:657-660,826-848`. Lock and fingerprint: `state.py:34`, `store.py:661`.
- A2: sentence "every line the plugin prints goes through the scrubber" removed; now "scrubbed before
  it is stored, and again before most output" (`store.py:275`, `scope.py:467-480`). The symlink gap is
  `store.py:642-643` vs `remember.py:376-381`, left for a code lane.
- A3, A4, A25 (network): wrapper commands `bin/say-once:11-31`; `GIT_OPTIONAL_LOCKS` only in expire
  `expire.py:97-105`; `_NETWORK` `failures.py:57` is a regex over error text (`failures.py:273,307`).
- A5 (macOS Python): `bin/say-once:22-31`.
- A6, A23 (guard): `guard.py:22-23,194-202,244-250,253-290`.
- A7: `expire.py:471,478` (asked mark is session state). A8: `remember.py:374-375`, `store.py:305-311`.
- A9: `main.py:128-141` (deny and Stop block are deliberate), crashes skipped `main.py:181-190`.
- A10: shell form kept as verified (`claude plugin install --help`); slash form given as the brief
  gives it and marked as not run. Planner confirmed the repo is public (`gh repo view`).
- A11: `enforce.py:558-561` (`--why`). A12: wording only.
- A17: `expire.py:724-759`. A18: `expire.py:338-345,446-447,834-858`. A19: `remember.py:374-381`.
- A21, A22 (scrubber reach and limit): `secrets.py:127-150`, `secrets.py:118-120,338-345`.
- A24: wording is "may ask", Claude Code's prompt behaviour is not something I ran.
- C1-C7 ("Try it in five minutes"): `/say-once:rules` empty answer `remember.py:307`; SessionStart off
  line `bin/say-once:37-42`; strike twice `enforce.py:34,583-593`, cue `enforce.py:41-50`; `./try-plugin`
  needs a clone (it is a file in this repo). Restart: not verifiable from `claude plugin --help`, so
  the README says to start a new session and marks it unverified.
- Not run: the five-minute walkthrough in a live session (costs usage; the e2e files cover save,
  scope, strike and block).

## Follow-up (readme-2)

Rebased onto main `480ac07`. Gates: `./check` all PASS (README 250 lines, cap 250); `--help` re-run for
all nine commands, exit 0; unit suite 524 tests OK. Lines are in `solution/lib/say_once/` unless noted.

- F1 (step 4): project-wide vs scoped CLAUDE.md: `store.py:57-59` (`is_global`), `store.py:305-311`.
- F2 (step 5): first read shows the rule, first write refused once: `scope.py:483-498`. "Claude usually
  declines" is the judge's live observation, not code.
- F3: values under secret-looking JSON and YAML keys: `secrets.py:125-129` (judge's read).
- F4: a Bash command that names an instruction file and holds a secret shape is refused:
  `guard.py` `on_PreToolUse` (the `_NAMES_INSTRUCTIONS` branch calling `judge_text`).
- Readability: reviewer-style notes replaced by "Start a new session after installing."; watcher
  described once (What it writes), Secrets points to it; long lines wrapped.
- Backstop: `backstop.py:1-12` docstring; files scanned `backstop.py:77-119` (project walk, folders
  above, config folder); runs at SessionStart/PostToolUse/PostToolUseFailure/Stop `backstop.py:521-604`;
  file and line, never value `backstop.py:404-425`; Stop blocks only strong hits, once per hit key per
  session `backstop.py:36-37,586-603`; never writes instruction files (module only writes data dir:
  `backstop.py:234-262`). Data files `backstop.json`, `backstop.key` (0600) `backstop.py:43-44,250-266`;
  baseline `bs_base` is in the session file `backstop.py:45,555-558`. In `MODULES`: `main.py:18`.
- Usage nudge: `usage.py:1-6,15-24` (thresholds), `usage.py:134-165` (candidates: scoped, active, not
  block, no strikes), `usage.py:172-200` (once per 7 days), `tidy.py:422-435` (SessionStart hook),
  nudge text `usage.py:209-225`. Data file `usage.json`: `usage.py:6,26`.
- Extensions: nudge as above (asks, does not retire). Failures noticed from the tool error or output
  tail: `failures.py:416-465` (PostToolUseFailure, PostToolUse). Refusal of a matching command once:
  `failures.py:466-495`. Check: rule `check` field and PreToolUse refusal `enforce.py:437-470`.
- Network: `grep` for urllib/http/socket/subprocess over `backstop.py`, `usage.py`: no hits.
- Not verified: the page's slash install form; the judge's live runs are the evidence for steps 1-5.

### Fix round 2 (Revision 4, judge's follow-up check)

- G1 (job 3, until/once/after): save-time hint reads only "once" and "after": `expire.py:278-281`
  (`_ENDS_IN_TEXT`) and `expire.py:834-858` (`on_PostToolUse`). An "until <branch> is merged" is read as a
  branch condition when that branch exists: `expire.py:341` (`_text_branch`). Other "until" events are
  asked about: `expire.py:457` (`_text_like`, `_ask_text`), and saying it happened brings the retire nudge:
  `expire.py:940` (`_nudges`). The judge checked the three cases in a scratch project.
- G3: `backstop.json` stores file paths: `backstop.py:229-231,346`.
- G4: `CLAUDE.local.md` above the project: `backstop.py:111`; outside the project Claude is told not to
  edit it and to tell the person: `backstop.py:419-421`.
- G5: 10 sessions since the rule was saved: `usage.py:155-157`; nudge waits for the set to change:
  `usage.py:193-195`.
- G6: blank line restored before "Rule file fields"; the scrubber line and the backstop bullet are wrapped.
- To stay at 250 lines: the Install code block became two inline lines; two bullets in Install and one
  "Reads" paragraph were shortened (no facts removed).
- Not done: G2 (optional, dead-path check "were in the project and are gone"): no room, and the current
  wording stays true enough.
