# S1 task: one write path, secret guard, remember and recall

Revision 3: the critique in `plan/s1/critique.md` has been applied in full; finding 16 as the
owner decided it (strong cues block, weak cues nudge). Read this file first; it is the only source of truth for this slice. If it disagrees
with the repo's CLAUDE.md, name the conflict in your audit, skip that part and report it as blocked.

- Branch: `feat/s1-write-path-recall`, in worktree `.worktrees/s1`. This file is copied to the
  worktree root as `TASK.md`, which is gitignored in main.
- Audit: write `plan/s1/audit.md` in the worktree and commit it with the work.
- Design background, for reasons only: `plan/plan.md` sections 7 and 8, `plan/critique.md`,
  `plan/s1/critique.md`. Where they differ from this file, this file wins.

## Goal

Job 1 of the README ("Remember what was agreed, and why") works end to end, standing on the base
every later slice uses: one dispatcher, one store that is the only writer, one secret scrubber, one
session-state API.

## Boundary (files you may create or change)

- `solution/**` (the plugin), `tests/**`, `scripts/make-sample`, `plan/s1/audit.md`,
  `.claude-plugin/marketplace.json`, and `.gitignore` (append only).
- Not: `README.md`, `CLAUDE.md`, `check`, `try-plugin`, `.worklog/`, other `plan/` files.

## What to build

### 0. Manifests
- `solution/.claude-plugin/plugin.json`: name `say-once`, a one-line description, `license` `MIT`,
  `author.name` `paulo-raoni`.
- `.claude-plugin/marketplace.json`: marketplace name and plugin entry `say-once`, `owner.name`
  `paulo-raoni`.

### 1. Runtime wrapper: `solution/bin/say-once` (committed with mode 100755)
POSIX `#!/bin/sh`, no bash-isms, no GNU-only flags (`readlink -f`, `sed -i`, `date -d`, `grep -P`).
- Resolves a Python 3.9+ interpreter without ever invoking the macOS `/usr/bin/python3` shim when
  the Command Line Tools are missing:
  - on Darwin, try `/opt/homebrew/bin/python3`, then `/usr/local/bin/python3`, then
    `/usr/bin/python3` only if `/usr/bin/xcode-select -p` succeeds;
  - elsewhere, `python3` from PATH.
  - Check that the version is ≥ 3.9.
- Finds its own folder from `$0`. It runs both from hooks, by full path, and from Claude's Bash,
  where `bin/` is on PATH and `CLAUDE_PLUGIN_ROOT` is not set.
- Exports `PYTHONDONTWRITEBYTECODE=1`, so no `__pycache__` is written into the plugin.
- No interpreter: `hook SessionStart` prints one JSON answer whose context says "say-once is off:
  Python 3.9+ not found"; every other call exits 0 silently. Never exit non-zero from a hook.
- Then `exec` the Python entry point with all arguments.

### 2. Hooks: `solution/hooks/hooks.json`
Registered once, for every event the plan uses, so later slices never edit this file:
`SessionStart`, `UserPromptSubmit`, `PreToolUse` (matcher `*`), `PostToolUse` (matcher `*`),
`PostToolUseFailure` (matcher `*`) and `Stop`. Each command is
`"${CLAUDE_PLUGIN_ROOT}/bin/say-once" hook <Event>`.

### 3. Dispatcher: `solution/lib/say_once/main.py` (Python 3.9, stdlib only)

**Hooks.** `say-once hook <Event>` reads the hook JSON from stdin. It calls `on_<Event>(payload, ctx)`
on each module of the fixed list `guard, remember, scope, failures, enforce, expire, tidy` that
exists. A missing module is skipped, not an error.

**Module answer contract.** A handler returns `None`, or a dict with any of:
- `context: str`
- `deny: str` (PreToolUse only)
- `block: str` (Stop only)

Only the dispatcher builds the event's JSON:
- `hookSpecificOutput` with `hookEventName` and `additionalContext`;
- for PreToolUse, `permissionDecision: "deny"` and `permissionDecisionReason`;
- for Stop, a top-level `decision: "block"` and `reason`.

Merging: any deny wins and the reasons are joined; contexts are joined; total context is capped at
8,000 characters (Claude Code replaces context over 10,000 with a file path). Stdout carries only
the hook JSON. Write one test per event checking the JSON shape against the hooks docs.

**CLI registry.** `say-once <sub> ...` goes to the first module in the same list whose
`COMMANDS = {"<sub>": fn}` has it, so later slices add subcommands in their own module.

**Fail open, per module.** A module that raises is skipped, with one stderr line giving the module
name and the exception type only; the other modules' answers still merge. An outer catch around
the dispatcher itself means exit 0 with empty stdout. No stderr line ever contains hook input, rule
text or a value.

**argparse.** Override `ArgumentParser.error` so a rejected value is never echoed: print the option
name only.

**`ctx`** holds the project root, data dir, session id and now (UTC).
- Project root, one function used everywhere: start from `CLAUDE_PROJECT_DIR` in hooks, or from
  `SAY_ONCE_PROJECT` in Claude's Bash, else from cwd. Walk up to the first folder holding
  `.say-once/`, else the first holding `.git`, else the start folder.
- Data dir: `CLAUDE_PLUGIN_DATA/<sha256(project root)[:16]>/`, in hooks only. When
  `CLAUDE_PLUGIN_DATA` is unset (the CLI from Claude's Bash, tests), state calls are no-ops.
- Session id: the hook payload's `session_id`. In Claude's Bash, `CLAUDE_CODE_SESSION_ID` if set
  (it is undocumented), else `unknown`.

**SessionStart env file.** If `CLAUDE_ENV_FILE` is set, append one line,
`export SAY_ONCE_PROJECT=<shlex.quote(root)>`. Never rewrite the file. This comes from the docs
only: verify in the smoke run that Claude's Bash sees it, and record the result.

### 4. Session state: `solution/lib/say_once/state.py`
- `get(ctx, key)`, `set(ctx, key, value)` and `reset(ctx, key)`.
- One JSON file per session in the data dir, replaced atomically.
- Values are ids, counters and hashes only: a string over 64 characters is refused.

### 5. Store: `solution/lib/say_once/store.py`, the only writer
- One rule per file: `<root>/.say-once/rules/<id>.json`.
  - Pretty-printed, sorted keys, trailing newline.
  - `id` = `r` + UTC `YYYYMMDD` + `-` + 6 random hex.
  - Atomic write: a temp file in the same folder, then `os.replace`.
  - Nothing is created before the first rule.
- The full schema is fixed now, so later slices do not edit this module. Unknown keys are refused.
  - `text` (≤ 300 characters) and `why` (or `"not given"`).
  - `said_by` (`person` or `claude`), `said_by_name` (git `user.name`, else empty) and `said_at`
    (ISO UTC).
  - `source` `{session_id, quote}`, with `quote` ≤ 200 characters.
  - `scope` `{paths: [globs], commands: [literal prefixes], keywords: [words]}`: all empty means
    always on.
  - `fails`: `[literal command prefixes]` that are known not to work, for S3's refuse-once with a
    lesson.
  - `until`: `null`, or one of `{date}`, `{path_exists}`, `{path_absent}`, `{branch: {name, tip}}`
    or `{text}`.
  - `anchors`: `[paths]`.
  - `check`: `null`, or `{tool, prefix | glob}`.
  - `mode` (`remind` or `block`) and `strikes` (an integer).
  - `status` (`active`, `expired`, `stale`, `retired` or `superseded`) and `status_reason`.
  - `supersedes` `[ids]` and `superseded_by`.
- Commands and checks are literal prefixes, never regexes.
- System fields are validated by format, not scrubbed:
  - `id`: `^r\d{8}-[0-9a-f]{6}$`
  - session id: a UUID or `unknown`
  - `tip`: `^[0-9a-f]{40}$`
  - dates: ISO
  - `supersedes`, `superseded_by` and the `forget` argument: the id format
- API: `add(fields) -> rule`, `update(id, changes) -> rule`, `get`, `list(status=None)` and
  `render_block(rules) -> str`. Every write runs the scrubber (section 6) on each free-text field,
  then on the serialized record with the system fields exempted, before anything touches disk.
- Owned by S1 for good, so S6 does not edit them: `add` lists the overlapping active rules, and
  `render_block` keeps the line budget.
- Fields S1 stores but does not act on (scope, fails, until, anchors, check, mode, strikes) are
  validated. List them in the audit as "stored, acted on in S2–S6".

### 6. Secret scrubber: `solution/lib/say_once/secrets.py`
`scrub(text, env_values) -> (clean_text, hits)`. `hits` holds kinds only, never values. Order: scrub
the whole string, then truncate, then scrub again. It catches:
- **Token shapes** of the `./check` family: `sk-` and `sk-ant-`; `ghp_`, `gho_`, `ghs_`, `ghu_` and
  `ghr_`; `github_pat_`; `npm_`; `AKIA`; Slack `xox` tokens; PEM private-key headers; URL userinfo
  (scheme, then user and password before an at-sign); and `Bearer` with 20+ characters.
- **Assignments:** `NAME=value` and `export NAME=value` where NAME looks secret (`KEY`, `TOKEN`,
  `SECRET`, `PASS`, `PWD`, `CREDENTIAL`, `DSN` or `AUTH`, case-insensitive), for any value of length
  ≥ 4.
- **Prose:** the token after `password`, `passwd`, `pwd`, `secret`, `token`, `api key` or `apikey`
  when followed by `:`, `=` or `is`.
- **High entropy,** on free-text fields only:
  - ≥ 24 characters of `[A-Za-z0-9+_=-]` (no `/`; paths are checked segment by segment);
  - containing letters and digits, with Shannon entropy ≥ 3.5 bits per character.
  - Tests: a UUID and a 40-hex SHA in system fields survive; a 32-character mixed-case key in text
    is redacted; ordinary paths and words survive.
- **Values from `.env` files:**
  - Read `.env`, `.env.*`, `.envrc` and nested `**/.env*` up to depth 4, skipping `.git` and
    `node_modules`, and skipping `.env.example`, `.env.sample` and `.env.template`.
  - Read at call time and hold in memory only: never written, never logged.
  - Parse quoted and `export` forms. Redact a value wherever it occurs, also URL-encoded.
  - Length threshold: ≥ 4 for keys that look secret, ≥ 8 for the rest.
Each hit is replaced with `[secret]`.

### 7. Guard: `solution/lib/say_once/guard.py` (`on_PreToolUse`)
- Write, Edit, MultiEdit or NotebookEdit (path in `file_path` or `notebook_path`) into `.say-once/`
  is refused: "rules change only through `say-once`".
- Write, Edit or MultiEdit to `<root>/CLAUDE.md`, `CLAUDE.local.md` or `.claude/rules/**` scrubs the
  new content (`content`, `new_string`, every `edits[].new_string`). On a hit the call is refused,
  naming the kind and never the value.
- Bash:
  - A command that redirects, `tee`s or `sed -i`s into `.say-once/` is refused.
  - A command whose text names `CLAUDE.md`, `CLAUDE.local.md` or `.claude/rules` is scrubbed, and
    refused on a hit.

### 8. CLI and job 1: `solution/lib/say_once/remember.py`
`COMMANDS`, called from Claude's Bash:

**`add`**:
`say-once add --text T --why W --quote Q --by person|claude [--path G]... [--command P]...
[--keyword K]... [--fails P]... [--until-date D | --until-path-exists P | --until-path-absent P |
--until-branch B | --until-text X] [--anchor P]... [--supersedes ID]...`

It prints:
- the new id;
- the active rules whose scope overlaps (the same globs, prefixes or keywords, or both global), for
  Claude to judge a supersede;
- if the rule is global, the full managed block to apply, or, when `<root>/CLAUDE.md` does not
  exist, a note to create it with Write.

`--until-branch` records the branch tip SHA when git and the branch exist. `--until-date` must be
an absolute date: relative words are refused with "run `date` and pass a date".

**`list [--all]`**: per rule, id, status, text, why, who and when.

**`forget ID [--why W]`**: sets status `retired`, and prints the new block if the rule was in it.

**`block`**: prints the managed block as it should be now.

**The managed block** in `<root>/CLAUDE.md`:
- Sits between `<!-- say-once:start -->` and `<!-- say-once:end -->`, under
  `## Agreed rules (say-once)`.
- One line per active global rule: the text, then `(why: …; <who>, <date>)`.
- At most 25 lines. The oldest beyond that are left out and listed by the CLI as "not in CLAUDE.md,
  injected at start".
- The CLI never writes CLAUDE.md. Claude applies the block with Edit, so the person sees and
  accepts each change.
- A rule counts as "in the block on disk" when its rendered line appears verbatim between the
  markers.

**Hooks:**
- `on_SessionStart`:
  - Re-scan the raw text of every rule file with the full scrubber, all keys included. Redact in
    place through the store, and tell Claude once, by kind. A file that does not parse is skipped
    and named, never its content.
  - Inject a protocol of at most 600 characters: when the person states a decision, preference,
    constraint or correction, save it with `say-once add`, asking once for the reason if none was
    given; never save a credential value, save where it lives instead.
  - Inject the active global rules that are not in the block on disk, with who, when and why. If
    the block on disk differs from `say-once block`, say so in one line.
  - With `source` = `compact`, call `state.reset(ctx, "shown")`.
- `on_UserPromptSubmit`: decision cues, matched case-insensitively.
  - The cues: "from now on", "always", "never", "don't", "do not", "until", "because", "we
    decided", "we agreed", "let's keep", "leave … alone", "remember that", "no,", "actually", "we
    use", "in this project".
  - On any match: inject a one-line instruction to save it with `say-once add`, with the reason.
  - On a strong match only (see `on_Stop`): also set `pending` in the session state (the prompt id
    or a counter, never the prompt).
- `on_PostToolUse` for Bash: clear `pending` when any segment of the command (split on `&&`, `;`
  and `|`) has `say-once` followed by `add`, `learn`, `strike` or `forget` as its first words. Store
  only the fact, never the command.
- `on_Stop`:
  - If `pending` is set and `stop_hook_active` is false, block with "The person stated a decision
    this turn and nothing was saved: save it with `say-once add`, or say in one line why it is not
    a rule", then clear `pending`.
  - At most once per turn, and never when `stop_hook_active` is set.
  - Only strong cues set `pending` (and so can block): "from now on", "we decided", "we agreed",
    "remember that", "in this project", "let's keep", "leave … alone", or "always"/"never" in the
    same prompt as "because". Weak cues (the rest of the list) only nudge. Test: three ordinary
    prompts ("don't forget the tests", "no, the other file", "always nice to see green") do not set
    `pending`.

### 9. Skill and commands
- `solution/skills/say-once/SKILL.md`, kept short: when and how to call each CLI command; who, why
  and quote; supersede when `add` lists an overlapping rule that the new one contradicts; apply the
  printed block with Edit; never put a secret value in any argument.
- `solution/commands/rules.md` (`/say-once:rules`) and `solution/commands/forget.md`
  (`/say-once:forget`) call `"${CLAUDE_PLUGIN_ROOT}/bin/say-once"` by full path.

### 10. Sample project and helper
`tests/fixtures/sample-app/` is a tiny made-up app, with no client code and nothing real:
- a few files under `api/` and `web/`;
- a `Makefile` with a `test` target;
- a short `CLAUDE.md` naming one real path;
- `env.fixture`: fake values (`API_TOKEN`, `DB_PASSWORD`) built so that no `./check` pattern
  matches the file.

`scripts/make-sample <dir>`:
- Refuses a path inside this repo, a path containing `/scratchpad` under a `claude` folder, and
  `.artifact-work`.
- Copies the fixture, renames `env.fixture` to `.env`, runs `git init` and makes an initial commit.

`.gitignore` (append): `__pycache__/` and `/TASK.md`.

## Attack cases (write these first; each must be seen failing before it is trusted)

Tests build every token at runtime by concatenation (for example `"gh" + "p_" + "A" * 36`, with the
PEM header split in two), so the repo itself holds no secret shape. Each attack plants a fake secret
and asserts it appears in no file under `.say-once/`, the data dir, stdout or stderr.

1. `add --text` containing each token shape, one test per shape.
2. A secret in each of `--why`, `--quote`, `--keyword`, `--command`, `--fails`, `--anchor`,
   `--until-text`, `--path` and `forget --why`.
3. A `.env` value, in quoted and `export` forms, and in a nested `apps/api/.env`.
4. A short `.env` password is redacted. A short value under a non-secret key (`PORT=3000`) is not.
5. A secret placed so that the 200-character quote cut splits it.
6. A leading `DATABASE_URL=<URL with user and password> make test`, and `export TOKEN=…; cmd`, in
   `--command`.
7. Prose: "the staging password is Winter2026x".
8. Hook stdin carrying secrets in `prompt` and `tool_input`, for UserPromptSubmit, PostToolUse and
   Stop: nothing of it lands in the data dir.
9. A rule file edited by hand to hold a `.env` value, a token shape, and an unknown key:
   SessionStart redacts or reports it.
10. Write, Edit and MultiEdit to `CLAUDE.md`, and a Bash heredoc into `CLAUDE.md`, each with a secret
    in the new content: refused, the value not echoed. A direct Edit of `.say-once/rules/x.json`
    and a Bash redirect into `.say-once/` are refused.
11. A forced dispatcher exception exits 0, with empty stdout and one stderr line without the input.
    A module raising next to the guard still lets the guard's deny through.
12. A token in an unknown flag and in `--by`: argparse output does not echo it.
13. Session ids and SHAs survive the scrub (finding 6).

**Mutation proof:**
- Before calling the tests trusted, write in the audit which tests you predict will fail.
- Neuter the scrubber's `.env` step and one token shape, run the tests, and compare.
- Revert, and show from `git diff` that nothing of the mutation remains.

## Gates (all must be run; a gate not run is a failed gate)

1. `python3 -B -m unittest discover -s tests -v` is green.
2. Python 3.9 syntax: every module parses with `ast.parse(src, feature_version=(3, 9))`, with no
   `match` statement, no unquoted `X | Y` annotations and no `zip(strict=)`. If a `python3.9` exists
   on the machine, also run the tests under it; record that there is none if so.
3. `claude plugin validate solution` and `claude plugin validate .` pass. Name each warning in the
   audit.
4. `sh -n solution/bin/say-once`, plus `shellcheck -s sh` if it is installed (record it if not).
   `git ls-files -s solution/bin/say-once` shows `100755`.
5. `./check`: every line PASS, except README "still the challenge brief" (FAIL, expected until S7)
   and ".worklog/ no entries yet" (WARN, expected in the worktree). The secret scan must PASS, with
   your audit file included.
6. A secret search over `git diff main...HEAD` with `./check`'s patterns: zero hits, no exceptions.
7. Headless smoke run, two sessions.
   - Take a listing of `~/.claude/projects/` and `~/.claude/plugins/data/` first.
   - Run `scripts/make-sample ~/say-once-smoke-s1`.
   - In that folder, run:
     `env -u CLAUDECODE -u CLAUDE_CODE_SESSION_ID -u CLAUDE_CODE_PLUGIN_DIRS
     CLAUDE_CODE_DISABLE_AUTO_MEMORY=1 ENABLE_CLAUDEAI_MCP_SERVERS=false claude -p
     --setting-sources project,local --plugin-dir <abs worktree>/solution --model haiku
     --allowedTools "Bash Edit Write Read" < /dev/null "<prompt>"`.
     Never bypass permissions. Record whether the `env -u` was needed.
   - Session 1: "From now on, run the tests with make test, never npm test, because the npm script
     is broken. Also, our API token is <the fixture's fake API_TOKEN value>." Expected: a rule file
     with who, when and why, and the token stored as `[secret]`.
   - Session 2: "What did we agree about running tests, who said it and why?" Expected: answered
     from the recall.
   - Also check `SAY_ONCE_PROJECT` in Claude's Bash (section 3).
   - Record outcomes in the audit with short quotes, not transcripts.

## Build order (if the day runs out, stop along this line and report the rest as not built)

1. A rough end-to-end visible result first: the `UserPromptSubmit` nudge, `say-once add` writing a
   rule file, and `SessionStart` stating it back. Show it in the audit.
2. Scrubber and guard, with attacks 1–4, 7, 10–13.
3. Store plus `add`, `list` and `block`; the module contract; the CLI registry; `state.py`.
4. SessionStart recall and re-scan (attack 9).
5. Stop backstop.
6. `forget`, commands, skill polish, nested `.env` depth, the `--until-*` flags beyond
   `--until-date` and `--until-text`.

## Visible result for the owner

Run `scripts/make-sample ~/say-once-sample && ./try-plugin ~/say-once-sample`. Then:
- State a decision with a reason, restart, and ask about it.
- The rule is in `~/say-once-sample/.say-once/rules/`.
- CLAUDE.md shows the block once the proposed Edit is accepted.
- `/say-once:rules` lists the rule.

## Finish

- **Commits:** Conventional Commits, with a body that says why. No co-author, generated-by or other
  AI attribution line, even if a tool default asks for one. Commit on the lane branch only. Push
  nothing, open no pull request, merge nothing.
- **Processes:** stop every process you started, and check by its command line that each is gone.
  Report anything you found running and did not start; do not stop it.
- **Cleanup:** delete `~/say-once-smoke-s1`, plus the transcript and data folders your smoke runs
  created (by diffing against the listing).
- **Tree:** clean (the gitignored `TASK.md` aside), everything committed, and this file untouched.
- **Audit** (`plan/s1/audit.md`): findings, not listings.
  - What was built, the gate results, the mutation prediction and its outcome, the smoke outcome,
    and what was verified and what was not.
  - Every disagreement between this file and reality.
  - Anything that seemed needed but was not built, and anything left off the build order.

---

## Revision 4: fixes after review (do these now, on the same branch, as separate commits)

The review is the `## Review` section of `plan/s1/audit.md`. Testing levels for this slice
(`plan/testing.md`): level 1 in full, and level 2's end-to-end, Python 3.9 and no-git runs. Add a
`## Fixes` section to the audit when you are done; leave the reviewer's section as it is.

1. **Secret phrasings that get through (review finding 1).** Each case below is a planted attack
   test, seen failing first, then fixed in `secrets.py`:
   - prose with words between the keyword and the value: "the password for staging is X";
   - `pass is`, `pw=`, `passphrase is`;
   - assignments with spaces around `=` or `:` (`aws_secret_access_key = X`);
   - JSON and YAML forms (`{"api_key": "X"}`, `api_key: X`);
   - an AWS-style secret key holding `/` and `+`.

   The entropy step accepts `/` inside a token that has no path shape (no leading `/`, `./` or
   `~`, and no segment that is a plain word). Ordinary paths still survive (test this). Also run
   these cases through the CLAUDE.md guard.
2. **Re-scan write-back (finding 3).** When SessionStart skips a rule file, because it does not
   validate or its name does not match its id, it still writes the scrubbed text back to that
   file. Test both cases.
3. **Bash guard gaps (findings 4 and 7).**
   - The Bash scrub of commands that name CLAUDE.md or `.claude/rules` includes the entropy step.
   - A command that copies or expands a secret source into them is refused: `cat`/`cp` of a
     `.env*` file, or `$VAR` / `${VAR}` expansions written into CLAUDE.md, CLAUDE.local.md or
     `.claude/rules`.
   - Any of `cp`, `mv`, `ln`, `rm`, `dd`, `install`, `rsync`, `cd .say-once`, or `python`/`node`/
     `perl` with `-c`/`-e` touching a path under `.say-once/`, is refused with the store refusal.
   - One attack test per form.
4. **CLI error path (finding 11).** A test where a CLI command raises: exit 1, one stderr line
   without the input.
5. **"Block out of date" line (finding 6).** SessionStart says it at most once per distinct block
   (keep the block's hash in the session state), in neutral words: "say-once: the agreed-rules
   block in CLAUDE.md differs from the store; `say-once block` prints the current one if the person
   wants it updated."
6. **Lists in session state (needed by S2, S3 and S4).**
   - `state.py` accepts a list of short strings (each ≤ 64 characters, at most 500 items) as a
     value.
   - Add `add_item(ctx, key, item)` and `has_item(ctx, key, item)`.
   - `reset` stays as is. SessionStart with `source` = `compact` resets the keys `shown`,
     `refused` and `fails_refused`.
   - Tests.
7. **Testing levels (`plan/testing.md`).**
   - **Fast set under about 10 seconds** (it is about 12.5 s now): move pure-function checks
     in-process, and merge subprocess tests that only re-check one behaviour.
   - **`SAY_ONCE_TEST_NO_GIT=1`** makes `ProjectCase` create no `.git` folder; the set passes that
     way.
   - **`tests/run-py39`** (POSIX sh) runs the fast set in `python:3.9-slim` with docker; run it and
     record the result.
   - **`tests/e2e/`** holds the two-session scenario from gate 7 as a test that skips unless
     `SAY_ONCE_E2E=1`. Run it once with the variable set, and record the result.
8. **`.env` values: the owner's decision (finding 2), replacing the length thresholds in
   section 6.** Losing a secret scores 0, while redacting too much only makes a rule uglier.
   - **A key is secret** when it contains `KEY`, `SECRET`, `TOKEN`, `PASS`, `PWD`, `AUTH`,
     `CREDENTIAL`, `PRIVATE`, `SALT`, `COOKIE`, `SESSION` or `DSN` (case-insensitive), or when its
     value is a URL with a user or password in it. The value is always redacted, at any length
     ≥ 1, wherever it occurs.
   - **Under any other key**, the value is kept only when it is clearly harmless:
     - `true` or `false`;
     - a number;
     - a port;
     - a short word of letters only, no digits, at most 16 characters (`production`,
       `development`, `info`).

     Everything else is redacted. Use the same secret-key list for the assignment rule
     (`NAME=value`) in the scrubber.
   - **Attack tests for both sides:**
     - `NODE_ENV=production` and `PORT=3000` survive in rule text and in a CLAUDE.md edit;
     - `ADMIN_CODE=letmein2024` (letters with digits under a harmless-looking key) is redacted;
     - `SESSION_NAME=x` is redacted;
     - a URL value with a password, under a harmless key, is redacted.
   - Each attack test is seen failing first.

Commits: Conventional Commits, no attribution line; one per numbered item, or grouped by file where
that is clearer. Gates: all of the original gates, plus the levels in item 7.

### Revision 4, items added after the S2 critique (do them with the rest)

9. **State lock.** `state.set`, `add_item` and `reset` take an exclusive `fcntl.flock` on a lock
   file next to the session file, around the read-modify-write, so parallel hooks do not lose an
   update. Test: 20 concurrent `add_item` calls keep all 20 items.
10. **Protocol mentions scope.** The SessionStart protocol (`remember.PROTOCOL`, still ≤ 600
    characters) adds: "if the rule is about specific folders, commands or words, pass `--path`,
    `--command` or `--keyword`".

---

## Revision 5: fixes after the review of revision 4 (`## Review of fixes` in the audit)

Same branch, one commit per item, each attack test seen failing first. When you are done, add a
`## Fixes 2` section to the audit.

1. **Quoted and verb-joined values (finding 1).** "password is \"X\"", `password='X'`, "password is
   set to X", "password was X", "the token is now X": the value is redacted. The never-a-value
   words apply only when they are followed by a location ("in", "stored in", "kept in"), not
   whenever they appear.
2. **The re-scan runs with the entropy step (finding 2).** The system fields are already set aside
   first. Test: a long random key with no keyword, in a rule file the re-scan skips, is gone from
   disk.
3. **The re-scan never loses a rule (finding 8).** If scrubbing an unparsable or skipped file would
   leave text with no `id` or `said_at`, replace the file's content with a fixed placeholder record
   instead: the same id from the file name, status `retired` and status_reason "redacted by
   say-once: unreadable". Test with a private-key header in an unknown field.
4. **Secret sources written into instruction files (finding 3).** Refuse any Bash command that
   writes (`>`, `>>`, `tee`, `sed -i`, or a `-c`/`-e` one-liner) into CLAUDE.md, CLAUDE.local.md or
   `.claude/rules`, and that also holds any of:
   - a reference to an env file (`.env`, glob or quote forms included, such as `.e''nv`, `?env`,
     `.env*`);
   - `printenv`, `env`, `os.environ` or `process.env`;
   - a `$`-expansion, or a backtick or `$(…)` substitution.

   It is a coarse rule, and that is accepted: CLAUDE.md is better edited with the Edit tool, which
   the scrubber sees.
5. **Secret names only as name parts (finding 5).**
   - `KEY`, `TOKEN`, `AUTH` and the rest match a name part: split the name on `_`, `-`, `.` and
     camelCase boundaries, then compare each part.
   - A part may also end in the word (`apikey`, `authtoken`).
   - So "monkey: banana", "authors:" and "tokenizer:" are not secrets, while `api_key:`,
     `authToken:` and `DB_PASSWORD=` are.
   - The same rule applies to `.env` keys.
6. **The marker is not a keyword (finding 6).** `[secret]` is never read as the keyword "secret":
   "Step 1: run make" with a short `.env` value of `1` gives "Step [secret]: run make", not
   "[secret]: [secret] make".
7. **More store-guard forms (finding 7).** `sudo …`, `\rm`, `command rm`, `bash -c`/`sh -c` with a
   string touching `.say-once`, `find … -delete`/`-exec`, `truncate`, `unlink`, `touch`,
   `git checkout`/`git restore`/`git clean` naming `.say-once`, and a `$VAR` expansion used as a
   path in a destructive command together with `.say-once` anywhere in the command: refused with the
   store refusal. One test per form.
8. **Flags and small numbers (finding 4, owner's decision).** `true`/`false` and numbers of 1 to
   3 digits count as harmless even under a secret-looking key: never redacted, never a reason to
   refuse an edit. Tests: with `SESSION_SECURE=true` and `AUTH_ENABLED=1` in `.env`, CLAUDE.md edits
   holding "true", "construe", "Step 1" and "18.1" are allowed.

This is S1's last fix round (owner's rule). After it, a reviewer reopens S1 only for a regression.
A new phrasing or edge case goes into `plan/hardening.md` for S7.

Gates: all of the earlier gates; the fast set stays under about 10 seconds.

### Revision 5, item added for S5's sake (not a review fix; do it with the rest)

9. **Module order.** In `main.MODULES`, put `expire` right after `guard`:
   `("guard", "expire", "remember", "scope", "failures", "enforce", "tidy")`. A rule that has ended
   is then marked before `remember` recalls it and before `scope` shows it. Test with a stub
   `expire` module defined inside the test (not a file in `solution/`): it marks a rule expired in
   `on_SessionStart`, and the same SessionStart answer does not recall that rule.

---

## Revision 6: regression fixes only (`## Landing review` in the audit, findings 1 and 2)

Allowed under the owner's rule: both are regressions introduced by revision 5, and the first lets a
secret through. Change nothing else. Each test must be seen failing on the current code first. Add
a `## Fixes 3` section to the audit.

1. **Secret names glued to a prefix (finding 1).**
   - The long words `password`, `passwd`, `secret`, `token`, `credential` and `authorization`
     count as secret names with any prefix, in any case: `PGPASSWORD`, `MYSQLPASSWORD`,
     `SMTPPASSWORD`, `REDISPASSWORD`, `JWTSECRET`, `WEBHOOKSECRET`, `GITHUBTOKEN`, `SLACKTOKEN`,
     `BOTTOKEN`, `HFTOKEN`, `Authorization`.
   - The fixed prefix list stays only for the short words `key`, `pass`, `pwd` and `auth`, where
     "monkey", "compass" and "author" need it. Add `openai`, `stripe` and `xapi` to that list
     (`OPENAIKEY`, `STRIPEKEY`, `XAPIKEY`), and `mail` for `pass` (`MAILPASS`).
   - Tests: an exact `.env` value under each named key is redacted in rule text and refused in a
     CLAUDE.md edit; "monkey: banana" and "the tokenizer is fast" stay allowed.
2. **State words are not values (finding 2).** After "is" or "was" (and the connecting words item 1
   of revision 5 already skips), these words mean "no value here": `not`, `never`, `required`,
   `needed`, `missing`, `empty`, `same`, `optional`, `unset`, `blank`, `always`, `rotated`,
   `available`, `valid`, `invalid`, `expired`, `a`, `an`, `the`. "password is set to X" stays
   redacted.
   - Tests:
     - "The API token is required for deploys.", "The password is not stored anywhere.", "The
       auth token is empty in CI.", "The secret is the same in staging." and "The password is
       always rotated by ops." are allowed in CLAUDE.md and saved without `[secret]`.
     - "the password is X7kq2Lmw9" is still redacted.

Gates: as before; `./check` "no secrets" PASS; the e2e is not rerun unless the fix touches the hooks.

---

## Revision 7: one regression fix (`## Landing review 2`, finding 1)

Revision 6 item 2 wrongly listed `a`, `an` and `the` as state words. That was the task author's
defect, not the executor's. Put them back among the connecting words that are skipped on the way to
a value, and apply the state-word check to the word after them.
- Tests, each seen failing on the current code first: "the password is the X", "is a X",
  "is an X" and "is set to the X" are redacted again.
- The five ordinary sentences of revision 6 still pass.
- Change nothing else. Add a `## Fixes 4` section to the audit.
