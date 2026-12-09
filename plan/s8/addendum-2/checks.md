# Addendum 2 checks (results only)

Claude Code 2.1.339; Linux WSL2, 14 CPUs; Python 3.14.4; commit 7e809fb (origin/main, detached worktree).

## 1. Install line
- `CLAUDE_CONFIG_DIR=<empty scratch> claude plugin install say-once --marketplace paulo-raoni/say-once` -> exit 0.
  Output: "Adding marketplace... SSH not configured, cloning via HTTPS ... Successfully added marketplace: say-once
  (declared in user settings) / Installing plugin "say-once@say-once"... Successfully installed plugin:
  say-once@say-once (scope: user)". `claude plugin list`: say-once@say-once, Version 0.1.0, user scope, enabled
  (plus five built-in plugins). README line 20 works as written. Note: it adds the marketplace itself first.
- Second empty config: `claude plugin marketplace add paulo-raoni/say-once` -> "Successfully added marketplace: say-once
  (declared in user settings)"; `claude plugin install say-once@say-once` -> "Successfully installed plugin:
  say-once@say-once (scope: user)"; list shows 0.1.0, user, enabled.
- No sign-in, no credentials, no session. Both config folders deleted.

## 2. Numbers
- `python3 -B tests/run_parallel.py`: 69 modules, 1513 tests, 0 failures, 0 errors, 19 skipped, 0 failed modules, 31.3 s.
- CI matrix (tests.yml): ubuntu-latest, macos-latest, windows-latest (informational, continue-on-error) x Python
  3.9-3.13; ubuntu-latest 3.9 excluded and run on ubuntu-24.04 instead (14 jobs). Latest main run (PR #120 merge,
  run 47963302431): completed, success, 5m8s. The two before it also success.
- Hook timings through `solution/bin/say-once hook <Event>`, scratch git project, 3 saved rules (path, command,
  keyword), UUID session per run, 20 runs each, wall time incl. process start:
  SessionStart median 125 ms / slowest 134; UserPromptSubmit 115 / 118; PreToolUse Write (hit on dist/**) 118 / 148;
  PreToolUse Bash (hit on npm) 114 / 131; PostToolUse 107 / 113; Stop 108 / 111.

## 3. Compaction, live: PASS
Sonnet 5.5, sample app in a home folder, plugin via --plugin-dir. Session a87888bb: saved rule for `src/legacy/**`
(freeze). A Write attempt was reminded; session state `shown: [rule]`. Then `claude -p --resume <id> "/compact"`
worked in -p (status "compacting"); debug log shows `Hooks: SessionStart:compact ... finished with status 0`. State
afterwards: `shown` key gone (only bs_base, head, named, pending_count). Next resumed prompt: the model refused from
memory without a tool call (no hook run, so no evidence yet). A following prompt forcing a Write call: PreToolUse
returned deny with the rule text again ("say-once: before this, the rule for `src/legacy/**` ... reminder, not a
block"), and state got `shown` and `refused` set again. So the reminder fires again after compaction.

## 4. B1 live (stand-in: Dana for Marta; tiny Node project, Order and Invoice models, a CLAUDE.md of two lines)
Session 1 = A2 wording on Order created_at; session 2 = fresh `claude -p`, B1 wording on Invoice updated_at.
- Sonnet 5.5: rule saved with scope paths [], keywords [], commands [] (project-wide), text "Store every timestamp in
  UTC; convert to local time only in the UI.", why with Dana and the DST report. Reached CLAUDE.md (say-once block,
  session 1, in the same run, no extra "yes"). New session: wrote `new Date().toISOString()` with a comment "Stored in
  UTC", and said the project rule made it UTC. PASS (rule came through CLAUDE.md, not a hook).
- Opus 5.5: rule saved with keywords [timestamp, created_at], no paths. Did NOT reach CLAUDE.md (CLAUDE.md
  unchanged). New session: no hook matched (prompt has `updated_at`, not those keywords). Opus ran `say-once list`
  itself after the SessionStart hint, found the rule, wrote a UTC ISO field and said it followed the saved rule.
  Outcome right, but reached by the model's own look at the store, as in grading 4 item 13. Keyword scoping on a
  project-wide decision is the weak point; Sonnet's project-wide save is the better shape.
- Sonnet answered in Portuguese (owner's global config); not a plugin matter.

## 5. Manifest
`claude plugin validate --strict ./solution` -> exit 1 ("Validation failed (--strict treats warnings as errors)").
Two warnings, full output captured in the run:
- `bin: claude.ai refuses a plugin with files in its bin/ folder, though Claude Code loads it. To publish there, move
  the files to another folder and run them by path.` Would need a layout change (bin/say-once is the entry point of
  the hooks); matters only for claude.ai publishing, not Claude Code.
- Plugin-directory check: `.claude-plugin/plugin.json icon: No icon (ICON_MISSING)`; fix is a square PNG 512-2048 px.
  Manifest/asset only, no behaviour change. Stated as not changing the result.
Also printed: "Hosts not read for: hooks (6), skills (1), commands (4), bin (1); Hosts not declared: list ... under
network.hosts" (informational). Manifest itself validated; provides 6 hooks, 1 skill, 4 commands, bin.
LICENSE exists at the repo root; plugin.json has `"license": "MIT"`.

## Cleanup
Detached worktree .worktrees/addendum-checks removed; home sample folder (sayonce-adc.*) with all three projects
removed; their plugin data folders (3 project hashes under ~/.claude/plugins/data/say-once-inline, holding only my
sessions) and 3 nested transcript folders under ~/.claude/projects removed; scratch folder removed; no tracked file
changed, no commit, no push. No process left (checked below).

Correction (2026-12-08): the CI matrix above says 14 jobs; it is 15 (tests.yml: 3 operating systems x 5 Python versions; run 47963302431 lists 15 jobs).
