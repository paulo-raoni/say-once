Verdict: accept with changes

Critique of `plan/s7/readme/TASK.md` (the README lane), written before dispatch.
Critic model: Opus 5.5 (`claude-opus-5-5`). Read-only, against main at `8b32f57`.

Most of the task is sound: it asks for the three things the brief's checklist names, it asks for
claims backed by file:line, and it already hands the network check to a grep. It also gets three
facts about the code wrong, and an executor told to "check against the code" may still copy the
task's wording. Findings 1 to 4 must be fixed before dispatch. The rest are smaller.

## Facts checked

| Task claim | Verdict | Evidence |
|---|---|---|
| Install: `/plugin install say-once --marketplace paulo-raoni/say-once` | True | The brief's checklist uses the form `/plugin install <name> --marketplace <owner>/<repo>`. `.claude-plugin/marketplace.json` names the plugin `say-once` with owner `paulo-raoni`. `claude plugin install --help` on this machine lists `--marketplace <source>`, which takes owner/repo. |
| Python 3.9 or later | True | `solution/bin/say-once:18` checks `sys.version_info >= (3, 9)`. |
| macOS or Linux | True | `solution/lib/say_once/state.py:11` imports `fcntl`, which Windows does not have. |
| Data folder `~/.claude/plugins/data/say-once-inline/<hash>/` | Wrong as written | See finding 1. |
| The plugin never writes CLAUDE.md | True | Every `open` of CLAUDE.md reads it: `expire.py:726`, `store.py:325`, `tidy.py:157`. `remember.py:147-151` only prints a block for Claude to apply. |
| Guard refuses writes to CLAUDE.md | Wrong | See finding 2. |
| Data folder holds strikes and failure counts | Partly wrong | See finding 3. |
| CLI commands | True, but see finding 4 | `say-once --help` lists add, block, forget, list, why, strike, unblock, supersede and tidy (`remember.py:355`, `enforce.py:626`, `tidy.py:387`). |
| Slash commands | True | `solution/commands/forget.md`, `rules.md` and `unblock.md`. They are namespaced, so the person types `/say-once:rules` and so on (`commands/forget.md:2`). |
| Modules from `main.MODULES` | True today | `main.py:18`: guard, expire, remember, scope, failures, enforce, tidy, store. |
| No network calls | True | No `urllib.request`, `http`, `socket`, curl or wget. `secrets.py:13` imports only `quote` and `quote_plus` from `urllib.parse`. The only subprocess is `git`, with local read-only subcommands: `expire.py:138-642`, `remember.py:107`, `enforce.py:312`. No fetch, pull or push. |
| Nothing else written | Wrong | See finding 5. |
| `tests` and `SAY_ONCE_E2E=1` | True | Tests are at the repo root in `tests/`. The e2e switch is described at `tests/e2e/test_s3_failures.py:3-5`. |

## Findings

1. **Data folder path (task item 4).** `say-once-inline` is the id Claude Code gives a plugin
   loaded with `--plugin-dir`. That is how `try-plugin` loads it, and the e2e harness relies on it
   (`tests/e2e/_harness.py:106`). Someone who installs from the marketplace gets a different id.
   `claude plugin uninstall --help` gives the general form, `~/.claude/plugins/data/{id}/`.
   Main only ever uses `$CLAUDE_PLUGIN_DATA`, and only in hooks (`main.py:81-83`). Under it, each
   project gets a subfolder named by the first 16 hex characters of the sha256 of its root path.
   When the variable is not set, and always for the CLI, there is no data folder and state calls do
   nothing (`state.py:6-7`, `state.py:22-26`).
   **Change:** say "the folder Claude Code gives the plugin in `CLAUDE_PLUGIN_DATA` (under
   `~/.claude/plugins/data/`), one subfolder per project named by a hash of its path". Name
   `say-once-inline` only as the folder `try-plugin` uses. Say that the CLI keeps no state there.

2. **Secrets bullet 3 misstates the guard (task item 5).** The guard refuses every direct write
   into `.say-once/`, by file tool or by Bash (`guard.py:262-263`, `guard.py:273-274`). It does
   **not** refuse writes to CLAUDE.md. It refuses a write to CLAUDE.md, CLAUDE.local.md or
   `.claude/rules` only when the new text holds a secret (`guard.py:264-267`, `guard.py:283-289`).
   It also refuses a Bash command that writes one of those files while it reads an env file, the
   environment or a `$`-expansion (`guard.py:275-280`). The brief also says the plugin may edit
   CLAUDE.md, and the person accepts every change it proposes. "Refuses writes to CLAUDE.md" would
   read as a feature that does not exist.
   **Change:** reword bullet 3 as "refuses any direct write into `.say-once/`, and any write to
   CLAUDE.md, CLAUDE.local.md or `.claude/rules` that would put a secret there".

3. **What the data folder holds (task item 4).** The strike count is the `strikes` field of the
   rule file in `.say-once/` (`store.py:26-30`, `enforce.py:583-593`), not data-folder state. The
   data folder holds:
   - `session-<id>.json` and `session-<id>.lock`, one pair per session (`state.py:22-35`): ids,
     counters and hashes only, at most 64 characters a value (`state.py:1-4`). This includes the
     rules shown this session, the rules struck this session and failed-command digests
     (`failures.py:445`).
   - `storewatch.json`, the rule fingerprints (`store.py:663`, `store.py:740-760`).
   - Short-lived `.tmp-*.json` files.

   Session files are never pruned (`plan/hardening.md`, "Blind grading, not in any lane", finding
   11). The README should say so honestly.
   **Change:** list it that way. Describe the folder by kind ("per-session ids, counters and
   hashes; rule fingerprints"), not by a closed file list, so that the backstop lane's extra files
   (a 0600 hash key and stamp cache, `plan/s7/secrets-backstop/TASK.md:148-156`) fit without a
   rewrite.

4. **Two command names invite a false description (task item 3).** `say-once block` does not
   block a rule. It prints the managed CLAUDE.md block. `say-once why <id> <reason>` sets a rule's
   reason; it does not explain one. Blocking happens on the second `strike` (`enforce.py:34`,
   `say-once strike --help`). The task lists `block` next to `strike` and `unblock`, so an executor
   will very likely write "block a rule".
   **Change:** tell the executor to take each one-line description from that command's own
   `--help` text, and say what `block` and `why` really do. Also tell it to use the namespaced
   slash forms, `/say-once:rules`, `/say-once:forget` and `/say-once:unblock`, and to add
   `supersede`, which the task leaves out.

5. **"Nothing else" is false (task item 4).** At SessionStart, `main.py:145-151` appends
   `export SAY_ONCE_PROJECT=<root>` to the file Claude Code names in `CLAUDE_ENV_FILE`. That is
   Claude Code's own session environment file, outside both the project and the data folder. The
   plugin also reads every `.env`, `.env.*`, `*.env` and `.envrc` in the project, up to 200 files
   (`secrets.py:305-330`). It holds their values in memory only, to redact them. A judge checking
   "never keep a secret" will want that stated. It runs `git` read-only (finding table), and git
   writes no index lock in `expire.py`, because `GIT_OPTIONAL_LOCKS=0` is set (`expire.py:100`).
   **Change:** add a row for the env-file line, and one sentence each on reading `.env` files and
   on read-only git.

6. **Uninstall and removing data are missing (judge item 2).** The checklist asks for "what it
   writes where". The natural next question is how to get rid of it.
   `claude plugin uninstall say-once` (or `/plugin uninstall`) removes the plugin's data folder
   unless `--keep-data` is passed (`claude plugin uninstall --help`). In a project, the rest is
   removed by deleting `.say-once/` and the lines between `<!-- say-once:start -->` and
   `<!-- say-once:end -->` in CLAUDE.md (`store.py:36-37`).
   **Change:** add an "Uninstall" subsection of three or four lines. Check the slash form against
   the docs in the same way as install.

7. **The "coming" backstop sentence (task Setup).** It contradicts the task's own rule that
   "every sentence must be true of main" and the S7c judge's read. If the backstop slips past the
   freeze, the README ships a promise. It also puts README.md in two lanes' hands.
   **Change:** drop it. Add to the backstop lane's landing checklist (or
   `plan/waiting-for-paulo.md`) that its lander adds the README line, its module to the "How it is
   built" list, and its data files under finding 3's wording, as its own commit after this lane
   lands.

8. **Staying true while blind-b is in flight (judge item 3).** blind-b changes:
   - which "after …" phrases count as end conditions (`plan/s7/blind-b/TASK.md:48-50`);
   - the failure-nudge exemptions (`:63-64`);
   - what a failure signature keeps (`:65-66`);
   - the refusal text, which will end "Run `<command>` instead and carry on." (`:100-104`).

   It adds no CLI command and no module.
   **Change:** in the "rule ends" and "learn from failures" sections, describe behaviour, not exact
   output. Do not quote refusal text verbatim, and do not use an "after <command>" example. Use
   `--until-branch` or `--until-date`, which blind-b leaves alone. Then the README stays true
   whichever way blind-b lands.

9. **The skill is not mentioned (task items 3 and 8).** For most jobs, the person's part is
   "say it", and what makes Claude call `say-once add` is the skill
   `solution/skills/say-once/SKILL.md`, together with the UserPromptSubmit cue. The task's
   "hooks, then one dispatcher, then modules" leaves the skill out, so a reader cannot see how a
   sentence becomes a rule.
   **Change:** name the skill in "How it is built" and, in one line, in the "Remember" section.
   Also list the six hook events the plugin registers (`solution/hooks/hooks.json`): SessionStart,
   UserPromptSubmit, PreToolUse, PostToolUse, PostToolUseFailure and Stop. PreToolUse and
   PostToolUse use matcher `*`, so they run on every tool call. A judge who reads every entry will
   want to know that.

10. **Behaviour without git or Python (task item 2).** The task says to "say what works without
    git" but gives no facts.
    - Without git, the project root is the first folder above the current one that holds
      `.say-once/`, or failing that the current folder (`main.py:59-74`).
    - Branch end conditions and git-based staleness checks do nothing (`expire.py:137`,
      `expire.py:558-568`).
    - `said_by_name` stays empty (`remember.py:230`).
    - Everything else works.

    Without Python 3.9+, hooks exit 0, SessionStart says "say-once is off", and CLI calls exit 0
    silently (`bin/say-once:37-42`). The carried item that makes CLI calls print one line and exit
    1 (`plan/slices.md`, S7 fix lanes) is not on main. The README must not claim it.
    **Change:** inline these facts so the executor checks them rather than invents them.

11. **Gate 3 costs money and cannot fully run (task Gates).** `./try-plugin <folder>` starts an
    interactive Claude, and `SAY_ONCE_E2E=1` spends the owner's usage on Sonnet by default
    (`tests/e2e/test_s3_failures.py:7`).
    **Change:** limit gate 3 to these:
    - the unit suite;
    - an e2e run without the variable, to show it skips;
    - one `./try-plugin <tmp folder> -p "…" --model haiku` smoke, or a read of `try-plugin`'s
      header if the owner prefers no spend;
    - `claude plugin install --help` as the syntax check for install, since `/plugin install`
      cannot run inside a session.

    Also say that `try-plugin` works only from a clone of this repo.

12. **Length and order (judge item 4).** 200 lines is right. A judge reads it before running
    anything, so put these near the top, right after the one paragraph and Install:
    - "Network: none" (two lines);
    - "What it writes, and where".

    The six job sections and the command table come after them. Keep each job section to about 8
    lines, so the six together stay under 60. The task's 6-line limit for "How it is built" leaves
    room for the skill (finding 9) only if the test commands go in one line.

13. **Minor.**
    - The rule fields to list are exactly `store.py:26-30`, the statuses `store.py:31`, and the
      end-condition kinds `store.py:32`. Point the executor there.
    - "Meant to be committed" rests on the owner decision in `plan/slices.md` (Owner decisions,
      first line). Cite it.
    - The watcher deletes everything in `.say-once/` except `rules/<id>.json` and a young, clean
      `.tmp-*.json` (`store.py:655-663`, and around `store.py:826-830`). It removes a symlinked
      `.say-once` or `rules` folder and leaves its target alone (`store.py:688-704`). Word the
      warning to match: "removes the link, not what it points to".
