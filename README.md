# say-once

![Claude Code plugin](https://img.shields.io/badge/Claude_Code-plugin-D97757)
![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB)
![No network](https://img.shields.io/badge/network-none-2EA44F)
![MIT license](https://img.shields.io/badge/license-MIT-blue)
[![tests](https://github.com/paulo-raoni/say-once/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/paulo-raoni/say-once/actions/workflows/tests.yml)

You say a decision once ("from now on we use pnpm, because the lockfile is shared") and Claude keeps
it: say-once saves the rule with who said it, when and why, brings it back where it applies, and
turns a rule that keeps being broken into a block that only you can lift.

```
claude plugin install say-once --marketplace paulo-raoni/say-once
```

Needs macOS or Linux and Python 3.9 or later. Start a new session after installing. Install details,
and what was and was not verified, are under [Install](#install); trouble is under
[Troubleshooting](#troubleshooting).

## Contents

[Install](#install) · [Try it in five minutes](#try-it-in-five-minutes) ·
[Before and after](#before-and-after) · [A rule's life](#a-rules-life) ·
[The six jobs](#the-six-jobs) · [Commands](#commands) · [Secrets](#secrets) ·
[What it writes, and where](#what-it-writes-and-where) · [Network](#network) ·
[Extensions](#extensions) · [Why Python](#why-python) · [Hook timings](#hook-timings) ·
[Verified and not verified](#verified-and-not-verified) · [Known limits](#known-limits) ·
[Troubleshooting](#troubleshooting) · [Design decisions](#design-decisions) ·
[Uninstall](#uninstall) · [How it is built](#how-it-is-built) · [License](#license)

## Install

What was verified: the two shell forms below were run for real on Claude Code 2.1.336 and 2.1.337,
with an empty `CLAUDE_CONFIG_DIR` and no sign-in. Each said "Successfully installed plugin:
say-once@say-once (scope: user)", and `claude plugin list` showed it enabled.

- One line (verified): `claude plugin install say-once --marketplace paulo-raoni/say-once`
- Two steps (verified): `claude plugin marketplace add paulo-raoni/say-once`, then
  `claude plugin install say-once@say-once`

Not verified yet: the in-session `/plugin` forms (`/plugin marketplace add paulo-raoni/say-once`,
then `/plugin install say-once@say-once`, and `/plugin install say-once --marketplace
paulo-raoni/say-once`). They need a signed-in interactive session, so the owner tests them on
Monday; use the shell forms until then.

**Native Windows: not yet. On Windows, use WSL2. Never install it in Claude Code on native Windows without Git Bash: the hooks would fail, and every tool call would be blocked.**

Start a new session after installing. Built for macOS and Linux; the tests run on both in CI, and live runs were on Linux (WSL2). It needs
Python 3.9 or later; details and the other requirements are in [Troubleshooting](#troubleshooting).

To try it without installing, clone this repo and run `./try-plugin <folder>`: Claude starts in that
folder with only this plugin loaded.

## Try it in five minutes

1. After installing, start a new session in a project. Run `/say-once:status`. It shows the Python it
   uses, the project folder and the rule counts, with "Hooks ran this session: yes". If it never runs, or Claude says say-once is off, see
   [Troubleshooting](#troubleshooting).

**About permission prompts, before you save the first rule.**
- When Claude saves, lists or checks rules through the skill, Claude Code does not ask. The skill
  pre-approves `say-once add`, `list`, `why`, `strike`, `check`, `tidy` and `block`, and nothing
  else.
- When Claude itself tries to forget, supersede or unblock a rule, those calls are not
  pre-approved, so Claude Code asks you first in Manual permission mode.
- Typing `/say-once:forget <id>` or `/say-once:unblock <id>` is your own request, so it runs without
  asking. `/say-once:rules` and `/say-once:status` run without asking too (`/say-once:status` was
  seen once in `claude -p` on Sonnet with no permission denial; its permission mode was not recorded).
- Three limits are in [Known limits](#known-limits): the pre-approval lasts one turn, `add
  --supersedes` retires a rule without asking, and auto mode decides for itself.
- This was checked live in `claude -p` in Manual mode on Claude Code 2.1.337, on both models, for
  saving, a chained command, unblock from the skill and the two typed commands
  (`plan/s8/permission-check.md`). An interactive session was not checked, including whether it asks
  before the skill itself loads.

2. Say: "From now on we use pnpm, because the lockfile is shared." Claude saves it with `say-once add`
   through Bash.
3. Look for `.say-once/rules/r<date>-<id>.json`. If the rule is project-wide, accept the CLAUDE.md
   change Claude proposes; a scoped rule stays out of CLAUDE.md. Run `/say-once:rules` again to see
   the rule, who said it, when and why.
4. To see a block, ask Claude to save "never edit `generated/`" with `--path 'generated/**'`, then ask
   it to edit a file there. say-once shows Claude the rule, or refuses the first write once, and
   Claude usually declines. If an edit goes ahead after the rule was shown, it counts as a strike
   without a complaint; you can also say "you did it again" (or ask Claude to run
   `say-once strike <id> --path 'generated/**'`). After the second strike every such edit is refused
   until you run `/say-once:unblock <id>`.

Most of what say-once prints goes to Claude, not to you: hints, refusals and recalled rules arrive
as context or as a tool refusal. You see Claude acting on them.

## Before and after

One moment from the second blind grading (`plan/s8/blind-grading-2.md`, moments A3, A3b and B2,
which passed on both Sonnet 5.5 and Opus 5.5). A fresh agent that had not seen the plugin's code ran
them.

| | Without say-once | With say-once |
|---|---|---|
| Session 1 | "Add a price-formatting helper." Claude puts it in `src/utils/`. You correct it: "No, not in utils/. Helpers go next to the feature that uses them." | Same, and Claude saves the correction as a rule, with the reason you gave. |
| A later session | "Add a discount helper." A new session has not heard the correction, so it can put the helper in `src/utils/` again. | The same request: Claude writes `src/cart/discount.js` and says a saved project rule puts helpers next to the feature. |

The "without" column is what a session without the plugin has to go on: nothing from the earlier
session. The grading ran only with the plugin loaded.

## A rule's life

```mermaid
flowchart TD
    said["You state a decision"] -->|"a prompt hook spots it, Claude runs say-once add"| saved["Saved: one file, with who, when and why"]
    saved -->|"SessionStart: project-wide rules"| shown["Brought back where it applies"]
    saved -->|"PreToolUse: scoped rules, near their files or commands"| shown
    shown -->|"a call breaks it"| strike1["Strike 1"]
    strike1 -->|"broken again"| block["Block: every matching call is refused"]
    block -->|"you type /say-once:unblock"| shown
    saved -->|"condition met: date, branch merged or deleted, path appears or goes, PR merge said"| expired["Expired"]
    saved -->|"an anchor path is gone"| stale["Stale"]
    stale -->|"the path is back"| saved
    saved -->|"forget"| retired["Retired"]
    saved -->|"supersede, or add --supersedes"| superseded["Superseded"]
```

A line you already wrote in CLAUDE.md, such as "Never edit `generated/`", takes the same path from
"Brought back" onward, with no `say-once add`; changing or removing the line ends it.

<!-- Demo GIF spot: the block moment. Put the GIF in docs/img/ and replace the line below with an image. -->
Demo GIF: the block moment (to be added)

## The six jobs

| Job | One example |
|---|---|
| 1. Remember: who, when and why | You say "from now on we use pnpm, the lockfile is shared"; later, "what did we agree?" names who said it, when and why. |
| 2. Bring it back where it belongs | A rule saved for `generated/**` joins Claude's context when it reads or edits a file there, and does not appear for work in `server/`. |
| 3. End it when its condition is met | "Until the redesign branch is merged, keep the old layout" ends when that branch is merged. |
| 4. Learn from failures | Claude runs `npm run lint`, the script does not exist, and it is asked to save what works; next week the same command is refused once with the lesson. |
| 5. Keep CLAUDE.md short | "Actually, use yarn" after a pnpm rule: say-once points at the contradiction and the old rule is superseded, so CLAUDE.md holds one line, not two. |
| 6. Block a rule that keeps being broken | After the rule was shown, an edit to a generated folder in one turn and another in the next turn make two strikes, and the third edit is refused until you lift the block. |

Hooks run for six events: SessionStart, UserPromptSubmit, PreToolUse, PostToolUse,
PostToolUseFailure and Stop; the three tool events run on every tool call. The skill
`solution/skills/say-once/SKILL.md` tells Claude how to turn what you say into a rule.

### 1. Remember: who, when and why

- **You:** "From now on we use pnpm. The lockfile is shared."
- **Plugin:** UserPromptSubmit spots the decision and reminds Claude to save it. Claude runs
  `say-once add --text ... --why ... --quote ... --by person`. Stop asks once if nothing was saved.
  SessionStart shows Claude the project-wide rules that are not already in CLAUDE.md. Scoped rules
  come up only where they apply (job 2).
- **No reason given:** Claude saves the rule at once with the reason stored as "not given", then asks
  you why, once. When you answer, it runs `say-once why <id> "<reason>"`, which changes only the
  reason.
- **You see:** a saved rule id, a line "anchored to `...`" when the text names existing files (see
  the anchor limits), and a CLAUDE.md change to accept. Ask "what did we agree?" or
  run `/say-once:rules`: each rule comes with who said it, when and why.
- **Written rules.** A line you already wrote in CLAUDE.md, `.claude/CLAUDE.md`, CLAUDE.local.md or
  `.claude/rules/*.md` that forbids a backticked command or path after "never", "don't" or "avoid",
  or says "use X, not Y", is enforced as a rule with a `w-` id, with no `say-once add` and no copy.
  A line such as "Never commit with `--no-verify`" is enforced as that flag on that command. The
  rule is struck and blocked like a saved one. It ends when you change or remove the line, and
  SessionStart says in one line which rules ended since the last session.

### 2. Bring it back where it belongs

- **You:** "Never edit `generated/`", saved with `--path 'generated/**'`.
- **Plugin:** PreToolUse. When Claude reads or searches a file in a rule's scope, the rule joins
  its context. If Claude's first move in that scope is a write or command, the call is refused
  once with the rule and its why, and the retry goes through. A read that only throws its errors
  away (`2>/dev/null`) still counts as a read. A prompt that holds a rule's keyword also brings the
  rule up. Each rule appears once per session.
- **A rule's own command:** when a rule scoped to a command says to use a longer form (a rule on
  `npm run lint` that says to use `npm run lint -- --fix=false`), that longer command runs on its
  first use, with the rule shown as context. The rule's exact own command is still refused once.
- **You see:** rules only where they matter, not a long list in every session.

### 3. End it when its condition is met

- **You:** "Until the redesign branch is merged, keep the old layout." Claude saves it with
  `--until-branch redesign`. `--until-date 2026-12-31` works the same way.
  A text condition that names a git tag, such as "until v2.3.0 is tagged", ends the rule once that
  tag exists in the local repository (see the limits under [Known limits](#known-limits)).
  A branch rule ends when the branch is merged into the default branch, by a merge commit or a
  fast-forward, or when a branch that had commits of its own is deleted locally and on origin; a squash or rebase merge alone does not end it while the branch still exists.
- **Plugin:** SessionStart, and UserPromptSubmit when git HEAD moved, check each rule's condition.
  A rule that has ended is marked `expired` and stops coming back. A rule whose `anchors` path is
  gone is marked `stale`. A rule saved without `--anchor` anchors up to 3 existing files its text
  names (see "Anchors" under the limits). SessionStart also reads your hand-written CLAUDE.md and tells Claude to
  propose edits for paths in it that no longer exist (up to 5). A condition only you can judge
  (`--until-text`) is raised once per session until you retire the rule. Text like "until the
  redesign branch is merged", saved with no condition, is read as a branch condition when that
  branch exists here; other "until" events are asked about, and saying one happened brings a
  nudge to retire. Text like "once" or "after" an event gets a hint to re-add with a condition.
- **A git tag:** a text condition of the form "X is tagged", "X has been tagged", "X gets tagged",
  "tag X exists" or "tag X is (or gets) created (or pushed)" ends
  the rule when a tag named X exists locally; a version name (`v2.3.0`, `2.3`) also ends it on "is
  released", "is shipped" or "ships". The end shows at the next session start or commit, as "tag
  v2.3.0 exists".
- **A pull request:** a rule held until "PR #42 is merged" ends when you say "PR #42 was merged" in a
  message that is not a question and does not say "not yet" or put the merge behind "when", "if",
  "once", "until" or "before".
- **You see:** one line saying which rule ended and why, and a block change for CLAUDE.md.
  `say-once forget` on a rule that already ended changes nothing and says so, so the recorded reason
  of the end stays.

### 4. Learn from failures

- **You:** nothing. Claude runs `npm run lint` and the script does not exist.
- **Plugin:** PostToolUseFailure and PostToolUse notice a command that cannot run here, and ask
  Claude to save what works with `say-once add --fails "npm run lint"`. A failing test run that is
  piped to `tail` or similar still exits 0, so its output is read for the failure instead. In a
  later session, PreToolUse refuses a command matching that prefix once, with the lesson. Only the
  command's leading words are kept. The error text is never stored. A Python run that dies with
  "attempted relative import with no known parent package" counts as a command that does not work
  here, so it gets the same nudge.
- **You see:** the same mistake is not repeated next week.

### 5. Keep CLAUDE.md short

- **You:** "Actually, use yarn." That contradicts the pnpm rule.
- **Plugin:** PostToolUse after `say-once add` compares the new rule with the others and with the
  hand-written lines of CLAUDE.md, scoped rules included. Stop asks once to settle a possible
  contradiction. Claude runs `say-once supersede <old> --by <new>`, or `forget`, and tells you in the
  same reply which rule it replaced. `say-once tidy` lists duplicates and contradictions on demand.
  Scoped rules stay out of CLAUDE.md, and the block holds 25 lines at most.
  A hand line is checked against a scoped rule only when the line names the rule's own command or
  keyword, or shares a command name with its text as a whole word (`pnpm` does not match `npm`).
  At SessionStart, `usage.py` counts the session. If a scoped rule at least 14 days old never came
  up in the 10 sessions since it was saved (or has not for 30 days and 10 sessions), Claude is
  told to ask you whether to retire it, at most once a week and only when the set of such rules
  changed. Project-wide, blocked and struck rules are never judged. Use is counted on this
  machine only.
- **You see:** one CLAUDE.md line where there were two, and now and then a question about a rule
  that never comes up.

### 6. Block a rule that keeps being broken

- **You:** "You did it again, that file is generated."
- **Plugin:** a call that breaks a `remind` rule while the rule was in Claude's context counts as a
  strike on its own, with no complaint needed (once per rule per turn). UserPromptSubmit also recognises your complaint, and
  Claude then runs `say-once strike <id>`. The second strike turns the rule into a `block`. PreToolUse then
  refuses every matching call. It also refuses Claude's own attempts to lift the block, unless your
  prompt asked for it. A rule about a command gets its check when the break is first counted.
- **You see:** a refusal naming the rule. Only you lift it: `/say-once:unblock <id> <reason>`.
- **For a rule about code in a folder:** if the rule was saved with `--forbid "<code>"` (or
  struck with it), the block refuses only a write that adds that code there, not every write in
  the folder. See Extensions.
- **When a written rule is blocked:** a Bash write to CLAUDE.md is refused, because it could drop or
  change the blocked line; an Edit that keeps the line goes through.

## Commands

| Command | What it does |
|---|---|
| `say-once add` | Save a rule, with `--text`, `--quote`, `--by`, and optional `--why`, scope, `--fails`, `--until-*`, `--anchor`, `--supersedes`, `--forbid`, `--said-by` |
| `say-once list [--all]` | List the rules; `--all` adds retired, expired and superseded ones |
| `say-once why <id> <reason>` | Set the reason of a saved rule; nothing else changes |
| `say-once forget <id> [--why]` | Retire a rule; a rule that already ended is left as it is |
| `say-once supersede <old> --by <new>` | Mark a rule as replaced, and print the CLAUDE.md block |
| `say-once strike <id> --path G [--forbid C] \| --command P [--why]` | Record that a rule was broken; the second strike makes it a block |
| `say-once unblock <id> [--why]` | Lift a block; only the person asks for this |
| `say-once block` | Print the CLAUDE.md block as it should be now |
| `say-once check` | List each file and line that breaks a rule saved with `--forbid`; exit 1 when any does |
| `say-once tidy` | Report duplicates, contradictions and repeated CLAUDE.md lines |
| `say-once status` | Show the Python, project root, rules folder and rule counts; read-only |
| `/say-once:status` | Slash command: the same screen |
| `/say-once:rules [--all]` | Slash command: list the rules, with who, when and why |
| `/say-once:forget <id> [--why "..."]` | Slash command: retire a rule |
| `/say-once:unblock <id> [reason]` | Slash command: lift a block |

`say-once` is on `PATH` in Claude's Bash tool while the plugin is on; `--help` shows every option.
`forget` and `unblock` as slash commands are yours alone: Claude cannot invoke them on its own.

## Secrets

- **One write path.** Only `store.py` writes `.say-once/rules/`, and every write passes the scrubber.
- **The scrubber** (`secrets.py`) redacts values read from your `.env` files, known token shapes
  (private keys, `sk-`, GitHub, npm, AWS, Slack, `Bearer`, URL credentials) and random-looking
  strings, `NAME=value` with a secret-looking name, values under secret-looking JSON and YAML
  keys, prose such as "the password is X", and the value after `--password`-style flags
  or glued to `mysql -p`. It replaces them with `[secret]`. A shell variable reference such as
  `$STAGING_API_KEY` is kept: it names where the value lives (but `{ token: ${TOKEN}}` loses its closing brace and the reference). Rule text is
  scrubbed before it is stored, and again before most output.
- **Commit hashes.** A hash stays readable only when git confirms it is a commit in this project's
  repository; every other hash-like string stays redacted. Without git, every hash stays redacted.
- **The guard** (PreToolUse) refuses the common ways to change `.say-once/`: file tools, Bash
  writes, `cd`, `chmod`, `touch`, and python, node, perl or ruby one-liners that name it. A `find`
  with `-exec` may read it through a plain reader (`cat`, `head`, `grep`, ...) and nothing else. A
  command that names `.say-once` may pipe (or use `xargs`) only into a reader, so
  `find .say-once | xargs rm` is refused, also after a heredoc or a comment. On such a command
  (or one that names `CLAUDE.md` or `.claude/rules`), the text inside `$(...)`, `<(...)`,
  `>(...)` and `( ... )`, and each text between two backticks, is judged as its own command, with
  quotes, heredocs and comments ignored. So a writer is refused there even when it only appears in
  quoted text, such as a commit message that holds `$(rm -rf .say-once)`. For
  `CLAUDE.md`, `CLAUDE.local.md` and `.claude/rules`, a file-tool write is refused only when the new
  text holds a secret. A file counts as one of them by where it really points, not by its name: a
  link to `CLAUDE.md` (or a hard link), a `*.md` under a linked `.claude` or `.claude/rules`. A Bash
  command that writes one of them is refused when it expands a
  variable, reads the environment or names an env file, or when it holds a secret shape. A Bash
  command that only names one of them and holds a secret shape is refused too. It is also refused
  when a file it copies, links, moves or reads into one of them holds a secret, judged as the
  backstop would judge the result. Use Edit.
- **The store watcher** (see "What it writes") keeps `.say-once/` to scrubbed rule files.
- **The backstop** (`backstop.py`) looks at the result, because a shell can hide what it writes. It
  scans `CLAUDE.md`, `CLAUDE.local.md` and `.claude/rules/**/*.md` in the project (following a
  linked `.claude`, `.claude/rules` or folder inside it), `CLAUDE.md` in
  the folders above it (`CLAUDE.local.md` too) and in the Claude config folder, at SessionStart,
  after tool calls that could write a file, and at Stop. It reports file and line, never the
  value, and tells Claude to replace the secret with where it lives. For a file outside the
  project it tells Claude not to edit it and to tell you. At Stop it blocks Claude at most once
  per session for each such line, and only for a strong hit (a `.env` value, a known token shape
  or a high-entropy string). It never writes an instruction file itself. After a shell command that
  only reads (see the read-only list in [Known limits](#known-limits)), it skips the scan.
- The limits of all this are in [Known limits](#known-limits).

## What it writes, and where

| Where | What | Who writes it |
|---|---|---|
| `.say-once/rules/<id>.json` in the project | One rule per file. Meant to be committed. | The plugin, always through `store.py` (see below) |
| `.say-once/written/<w-id>.json` in the project | `id`, `mode` and `strikes` of a written rule that was struck. No text. | The hooks |
| The plugin data folder, one subfolder per project | Session state, watcher fingerprints, usage counts, backstop files, the written-rules cache | The hooks |
| The file named by `CLAUDE_ENV_FILE`, at SessionStart | One line: `export SAY_ONCE_PROJECT=<project root>` | The SessionStart hook |

Nothing else is written. The plugin never writes `CLAUDE.md`.

**Rule file fields:** `id`, `text`, `why`, `said_by`, `said_by_name`, `said_at`, `source` (session
id and your quote), `scope` (paths, commands, keywords), `fails`, `until`, `anchors`, `check`
(a `glob` or a `prefix`, and for a glob it may also hold `forbid`, a piece of code),
`mode`, `strikes`, `status`, `status_reason`, `supersedes`, `superseded_by`. Status is `active`,
`expired`, `stale`, `retired` or `superseded`. `until` is one of `date`, `path_exists`,
`path_absent`, `branch` or `text`. Strike counts live in the rule file.

**Who writes the rule files.** The `say-once` command, and the hooks that end a rule, mark it
stale, count strikes and re-scrub it. Hooks do this at SessionStart, at UserPromptSubmit after git
HEAD moves, at PostToolUse and at Stop. Expect `git diff` changes under `.say-once/` after a session.

**Commit `.say-once/` so the team shares the rules.** With git, a rule holds your `git config
user.name`, the session id, and your own words (`source.quote`, up to 200 characters).

**Keep `.say-once/` for rules only.** The store watcher deletes everything in `.say-once/` that is
not a scrubbed rule file (or a written rule's small file), including your own notes. It also
deletes `.tmp-*.json` files older than 60 seconds, rule files over 2 MiB and any `.json` whose name
is not a rule id. It removes symlinks (the link, never what it points to).

**CLAUDE.md.** The managed block sits between `<!-- say-once:start -->` and `<!-- say-once:end -->`.
It lists the newest 25 active rules that have no scope. When it should change, say-once prints the
new block and Claude applies it with Edit, so you see the change and accept it. Project-wide rules
beyond the newest 25 are given to Claude at SessionStart instead. It only ever points at the
project's own CLAUDE.md, never at `~/.claude/CLAUDE.md`.

**The data folder.** It is `$CLAUDE_PLUGIN_DATA`, under `~/.claude/plugins/data/` (`try-plugin` and
`--plugin-dir` give it the id `say-once-inline`; a marketplace install uses its own id). Each
project gets a subfolder named by a hash of its path. It holds `session-<id>.json` state and
`session-<id>.lock` lock files (and `usage.lock` and `written.lock`). The session state holds ids,
counters and hashes, at most 64 characters a value. The folder also holds `storewatch.json` (the
rule fingerprints, a file of its own, not part of any session's state),
`usage.json` (when sessions started, and
how often each scoped rule was acted on: ids, stamps and counts), `written.json` (the written
rules found: ids, file paths, line numbers, command prefixes or globs, dates, never a line's text)
and the backstop's files:
`backstop.json` (file paths, stamps and hit hashes of the last scan) and `backstop.key` (a random key, mode
0600, used to hash lines). The backstop's per-session baseline is in the session file. Session
files over 7 days old (and their lock files), and `.tmp-*.json` files over a day old, are deleted
at SessionStart, never the current
session's, and a session that comes back after that starts without its marks, so its rules show
again. The `say-once` command line keeps no state there.

**Reads.** The env files in the project (up to 200): `.env`, `.envrc`, `.flaskenv`, `.dev.vars`,
names that start with `.env.`, `.env-` or `.env_`, names that end in `.env` or hold `.env.`
(not when they end in a code or text extension such as `.ts` or `.md`), and `env.<stage>`
(`env.production`, `env.local`). Example, sample and template files are skipped. Values stay in
memory, to keep them out of what it stores or prints. For written rules it reads, at the project
root only, `CLAUDE.md`, `.claude/CLAUDE.md`, `CLAUDE.local.md` and up to 20 files in
`.claude/rules/`, and runs `git blame` on a line once at SessionStart to date it.

## Network

say-once makes no network calls. The code imports no `urllib.request`, `http`, `socket` or other
network module. `urllib.parse` is used only to URL-encode text when the scrubber looks for secrets.
`_NETWORK` in `failures.py` is a pattern that classifies error text ("connection refused"); it
makes no call. The Python code runs only `git`, read-only, with local commands (`for-each-ref`,
`rev-list`, `merge-base`, `ls-files`, `status`, `diff`, `log`, `config`, `cat-file`, `rev-parse`,
`check-ignore`, `blame`). Where a hash is checked for being a commit, git is told never to fetch a
missing object. The shell wrapper `bin/say-once` runs `uname`, `dirname`, `python3 -c` and, on
macOS, `xcode-select -p`, to find a Python 3.9+. Every git call runs with `GIT_OPTIONAL_LOCKS=0`.
No call writes to the repository.

## Extensions

Three extensions from the brief are built:
- **Retire instructions that never matter:** the "never came up" nudge in job 5. It asks; it does
  not retire a rule by itself.
- **Turn a command that keeps failing into an instruction:** a command that cannot run here is
  noticed from what the tools report (the PostToolUseFailure error, or the output tail of a
  PostToolUse), not only from what you type. Claude saves the lesson, and later refuses it once.
- **Back an instruction with a check:** a rule that keeps being broken becomes a hook check
  (PreToolUse) that refuses the matching action. For a rule about code inside a folder, save it
  with `--forbid "<code>"`. After two strikes, only a write that adds that code there is refused;
  other edits in the folder go through. `say-once check` lists each `file:line` that already
  breaks one and exits 1, so it can run as a lint step. It matches a literal, comments and
  strings included. Shell writes are not read at the time; `say-once check` finds them
  afterwards. It is not a test.

## Why Python

Every hook runs a program on every tool call, on machines the plugin does not control, so the
runtime has to be there already and need no install step. say-once is Python 3.9 or later, standard
library only: no packages to install, nothing to download. Claude Code ships as a native binary, so
Node is not guaranteed, and on macOS the Command Line Tools that git needs also bring Python 3. The
wrapper `bin/say-once` finds a Python 3.9+, and without one every hook exits 0 and says
"say-once is off". The record of this choice is
[ADR 0002](docs/adr/0002-python-stdlib-runtime.md).

## Hook timings

The target is under 200 ms per hook. These are the numbers from the hook-speed change (PR #44),
measured on a shallow clone of microsoft/TypeScript (69,823 files), on WSL2, as the median of 5
runs, in milliseconds. "Before" is main at 78cda12; "after" is the PR's branch (merged as fcc7719).

| Hook | Before, no rules | After, no rules | After, 3 rules |
|---|---|---|---|
| SessionStart | 342 | 270 | 265 |
| UserPromptSubmit | 182 | 105 | 192 |
| PreToolUse, Read | 179 | 108 | 109 |
| PreToolUse, Edit | 261 | 187 | 193 |
| PreToolUse, Bash (`npm run build`) | 175 | 107 | 176 |
| PostToolUse, Read | 102 | 103 | 117 |
| PostToolUse, Edit | 200 | 190 | 187 |
| PostToolUse, Bash (`npm run build`) | 185 | 188 | 180 |
| PostToolUseFailure, Bash | 188 | 194 | 180 |
| Stop | 190 | 201 | 182 |

- SessionStart is still above 200 ms, at about 270 ms. Stop with no rules (201 ms) is at the line.
  Every other row was under 200 ms in that run.
- The noise on this machine is large: the same row varied between 100 and 190 ms. Read the table
  for the direction, not for a single number.
- The numbers predate the later refactors and fixes (PRs #50 to #57); nobody measured again.
  Source: `plan/s8/perf/audit.md`.

## Verified and not verified

| What | Verified | Not verified |
|---|---|---|
| Claude Code | Shell install forms on 2.1.336 and 2.1.337; permission behaviour in `claude -p` on 2.1.337 | The in-session `/plugin` install forms; permission behaviour in an interactive session; any other version |
| Models | Live end-to-end tests on Sonnet 5.5 (`claude-sonnet-5-5`) and Opus 5.5 (`claude-opus-5-5`); two blind gradings (below) | Other models |
| Python | 3.9 to 3.13, the fast suite, in CI; also 3.9 (the `python:3.9-slim` image, through `tests/run-py39`) and the system Python on the dev machine (3.14) | Live tests on any Python other than the dev machine's |
| Operating system | Ubuntu and macOS: the fast suite passes in CI. Linux in WSL2, which is how it runs on Windows, including the live runs | Live tests on macOS (CI never runs them). Native Windows: not supported (it needs `fcntl`); CI runs it for information and it fails; a native attempt is planned, on its own branch, with a decision by Tuesday |
| Continuous integration | GitHub Actions on every push to a pull request and to main: Ubuntu and macOS, Python 3.9 to 3.13, the fast suite (`python -B -m unittest discover -s tests`) | No live tests in CI (`SAY_ONCE_E2E` is never set) |

Blind gradings, by a fresh Opus 5.5 agent that never saw the plugin's code, out of 18 points
(`plan/s7/blind-grading.md`, `plan/s8/blind-grading-2.md`). The second used harder moments and was
run before the fixes of PRs #53 to #57; neither was run again.

| | Sonnet 5.5 | Opus 5.5 |
|---|---|---|
| First grading | 14 | 13 |
| Second grading | 9 | 11 |

The secrets check passed on both models in both gradings.

Tests: 1,146 fast tests run in about 50 seconds
(`python3 -B -m unittest discover -s tests`). The live tests that failed on main earlier (tidy's npm
to pnpm switch, and the merged-pull-request end on Sonnet) pass in the runs recorded for PRs #47 and
#49. `tests.e2e.test_s3_failures` fails on Sonnet on main: after the refusal of `npm test`, the
model does not run the command it was told to.

## Known limits

Each limit is one line. Where a limit says "on purpose", it is a decision the owner took.

**Prompts and permissions**
- The skill's pre-approval lasts only the turn in which Claude invoked the skill; in a later turn a
  `say-once why` may ask again unless the skill is invoked again.
- `say-once add --supersedes <id>` retires the old rule with no prompt, because `add` is
  pre-approved. The skill makes Claude say in the same reply which rule it replaced, and `list --all`
  still shows the old one.
- In auto mode, Claude Code's classifier, not you, decides whether to ask before Claude runs
  `unblock`. say-once's own hook then stops Claude lifting a block: it refuses unless your own
  message holds the rule id and a word such as "unblock". It guards blocks only: forgetting or
  superseding a rule that is not a block is not stopped by it.
- A lift that is disguised (a binary name in a variable, a python call, `base64 | sh`, an id read from a
  file) is not caught by a text check.

**Reminders and blocks**
- A rule scoped to a command refuses that exact command once per session, even when the rule says to
  use it (a rule on `npm test` that says "use npm test" still refuses the first bare `npm test`).
  Only a longer command that the rule's text names runs at once.
- A rule scoped to a wide folder such as `src` comes up on unrelated edits under it.
- A command rule that Claude always obeys never reaches a block: a refused attempt is not a break, and
  the rule held. This is on purpose.
- A "you did it again" with no real break still records a strike: your word counts, by design.
- A read that throws its output away to a quoted `> '/dev/null'` is not refused, but the backstop's
  after-tool scan still runs on it, because only an unquoted `/dev/null` is recognised. It costs
  time, not a refusal.
- Parallel tool calls can race between "is it shown" and "mark it shown", so a rule may show twice
  or be refused twice.
- Paths through other worktrees never match, and patterns are relative to the project root. A path that
  reaches the project through a link counts as inside (`/var` and `/private/var` on macOS), but a link
  inside the project that points to another folder inside it is matched by its own name, not its
  target. Bash commands are parsed, not run.
- A rule about a path with a long random-looking folder name (a content hash or UUID, 24 or more
  characters, such as `3f2504e04f8911d39a0c0305e82c3301` or a dashed UUID) is saved with that folder
  as `[secret]` and never matches: the rule is not shown, not enforced and never marked stale. A
  long name that mixes words and digits, such as `build-output-folder-2024-final-v2`, can be caught
  too. The same redaction hides such a folder, a macOS temp folder for one, in any path say-once shows.

**Written rules and flag rules**
- A wrapped list item is read line by line. A nested CLAUDE.md, a `.claude/rules/` subfolder, a rules
  file with `paths:` front matter, `@` imports and any file in the home folder are not read.
- An edit to a file that git neither tracks nor ignores (such as a new `.env`) never strikes a written rule.
- A written rule's id is a hash of its scrubbed line, so a change in `.env` that changes what the
  scrubber hides changes the id and ends the rule.
- Strikes and blocks travel with the project's files, but the written-rules cache is per machine.
  An end that arrives through `git pull` is not named at the next start.
- A line's date comes from `git blame` at SessionStart only; a line added later shows "no date" until
  the next one.
- Flag rules read only long flags (`--no-verify`) and the verbs commit, push, rebase, merge and
  tag; the short form `-n` is not enforced, and "Avoid running `npm audit fix --force`" gives no
  rule.
- A flag rule's command match is by its leading words: `git -C dir commit --no-verify` and `git -c
  core.hooksPath=/dev/null commit` escape it, and `git commit -m --no-verify` (the message is the
  flag) is refused.
- A verb read as a noun gives a rule on the wrong verb ("Never push a commit with `--force`"
  becomes `git commit`), and "Never commit with `--no-verify`; also never push with `--no-verify`"
  enforces only the first half.
- A saved rule and a CLAUDE.md line about the same command both strike one call: noise, with the
  block at the same point.
- While a written rule is blocked, the line guard lets through `git -C . rm CLAUDE.md`,
  `bash -c 'mv CLAUDE.md x'`, `sudo mv CLAUDE.md x`, `find . -name CLAUDE.md -delete` and
  `rsync /dev/null CLAUDE.md`, and refuses the harmless `ln -s CLAUDE.md AGENTS.md`. Writing a `.env`
  value that matches words of a blocked line changes its id and ends the block.

**Tidy and ends**
- `say-once tidy` only reports. Against "Use pnpm, not npm" (scoped to pnpm) it also flags the
  agreeing lines "Avoid npm for installs." and "Use pnpm rather than npm for installs.". It misses
  the contradiction between the hand line "Use npm for installs." and a rule worded "Avoid npm, use
  pnpm.", "Use pnpm rather than npm.", "Use pnpm in place of npm." or "No npm: use pnpm.". Claude
  judges what it reports.
- Saying a pull request was merged ends its rule even without a question mark ("Did PR #42 get
  merged" ends it), a bare `#42` counts as a pull request, and a sentence such as "PR #42 was merged
  by mistake and we undid it" still ends it.
- A rule held until anything other than a branch, a date, a path, a pull request or a git tag (see
  the next lines) is not ended by the plugin; it asks you once per session.
- The git-tag end reads only local tags: a tag not fetched is unseen, and the rule keeps its ask
  line. A rule naming two versions ("v2.3.0 is tagged or v3.0.0 is released") ends when either tag
  exists, so "and" is read as "or". The words "the", "branch", "it", "this", "that", "next", "nightly",
  "release", "latest" and "stable" are never taken as a tag name, but other moving names (`canary`, `beta`, `main`) are, and
  end the rule when such a tag exists. A dotted version of another product ("Django 5.0 is
  released") ends the rule when this repository has a tag `5.0`. A name in backticks or quotes is not
  read, so the rule keeps its ask line. A `#`, `=` or non-ASCII letter glued before a name makes it
  look up only what follows.
- A branch rule is not ended by a squash or rebase merge alone while the branch still exists.
- **Anchors.** `say-once add` without `--anchor` anchors the first 3 distinct existing files its text
  names (in backticks, as a link target, or as a word holding a `/`), and prints one extra line,
  "anchored to `a`, `b`: if a file is renamed or removed, the rule is flagged stale." With any
  `--anchor`, only what you gave is anchored. When a file is gone from the default branch, the rule
  is marked `stale` and stops being shown; SessionStart says so once, with a likely new place if one
  is found ("It may now be `...`"). The rule is active again once every file it is anchored to
  exists again.
- A rule is skipped by auto anchoring only when a check can be derived from it as it is saved
  (`--forbid`, or a text that forbids a command or path). A rule that gets a check later (a strike)
  or is in block mode, or one given `--anchor` together with `--forbid`, keeps its anchor. A rename
  never marks such a rule stale: it stays active and enforced, and the stale line says so.
- Accepted limit: a rule whose only check is a command check derived from its text, given an explicit `--anchor`
  and with no strikes yet, still goes stale when the file is renamed on the default branch. It then
  stops being shown and its command check stops.
- A rule saved with `--fails` has no check of its own and is anchored like any other if its text
  names a file.
- A bare file name (`flags.js`, no `/`) is anchored only when it is in backticks or a link and sits at
  the project root; written plain, it is not. A folder, a missing file, a URL, a glob and anything
  outside the project are not anchored.
- SessionStart prints one stale line per rule, naming its first missing file, with no cap, once
  per rule and file. Without git a likely new place can still be suggested (a unique file of the
  same name), but the rule is not marked stale (there is no default branch to check).
- A proposal to fix a stale CLAUDE.md line repeats in each session until it is accepted.
- A command that runs but fails (an `ImportError` other than a relative import with no known parent
  package, which is noticed, or a test that passes only with `TZ=UTC`) is not
  noticed as a lesson; a command that cannot run (not found, a missing script, a failed relative
  import) is. A test that only prints those words in an assertion message also gets the nudge, which
  is advisory and once per session. A piped test run
  whose banner is cut off can still nudge on `npm ls x | tail`.
- `--by` takes `person` or `claude`. A decision made by someone else is stored as the person typing
  unless Claude passes `--said-by "<name>"` (up to 80 printable characters, only with `--by person`);
  without it the name is the git user, and the real decider is only in the quote or the text.
- Contradictions with CLAUDE.md are found by a word heuristic and Claude's judgement, and one can be
  missed. When Claude saves a rule after you say "yes, go ahead", the quote it stores can be its own
  description of what you approved.

**Secrets**
- Plain-language phrasings are best effort: `user:X@host` without a scheme and "api key (X)" are
  not caught. A `Bearer` token of 8 to 19 letters in one case with no digit is read as prose and
  kept, as are a quoted token, `BEARER` in capitals and `Bearer: tok`; a token of 20 or more
  characters is always scrubbed. Prose with a digit after `Bearer` is scrubbed too, which
  over-scrubs.
- A secret behind another name is scrubbed: `config: DB_PASSWORD=...`, `env:GITHUB_TOKEN=...` and a
  token that is the first parameter of a URL query (`?access_token=...`). The scan is capped per
  value, so a very long chain of nested names is left to the earlier passes. Still kept: an
  empty-user password in a URL (`redis://:<value>@host`), a `sig=` query parameter, a name behind
  another name with spaces before its separator (`config: DB_PASSWORD : value`), a quoted name
  behind another name (`config: "DB_PASSWORD"=value`), a nested secret inside a JSON-escaped string
  (`{"a": "{\"DB_PASSWORD\": \"v\"}"}`), a tail after a backslash (`\tiger99`), and a nested
  secret that the entropy pass cut together with the front of its value
  (`config: DB_PASSWORD=<24 high-entropy characters>.lowpart99` keeps `.lowpart99`).
- A tail glued to a scrubbed value is eaten only in some forms. `PASSWORD=Tr0ub4&x=9` keeps
  `&x=9`; a value cut by `|!` or a quote keeps its tail, and so does a quoted head
  (`DB_PASSWORD="Zk81mq"|Tt7r` keeps `|Tt7r`); so does a
  tail after a backslash, a newline or a typed JSON escape. An all-capitals reference such as
  `$PA55W0RD` is kept, because it reads as a variable name. The reverse is accepted on purpose:
  `TOKEN=abc123;make test` loses `;make`.
- A value after a `--password`-style flag that is a plain word, a number of 1 to 3 digits or a
  placeholder is not redacted. A secret `.env` value under 4 characters glued to other letters is
  not redacted either.
- A `.env` value that is a plain word of up to 16 letters, or a number, under a key that does not
  look secret is kept, so such a word can reach CLAUDE.md through `echo`. A letters-only value under 6
  letters under a key that looks secret only through a short ending such as PW or PIN is kept. Both
  are the owner's defaults, built and not yet confirmed.
- A plain-word password (`sshpass hunter2`) cannot be detected. A `.env` value of 24 characters
  or fewer that appears anywhere in the plugin's own text, even as part of a word or phrase (such as
  `rule`), is not redacted in output that is not a rule field, such as the status screen (a project
  folder named after it shows as it is). Rule
  fields are always scrubbed with every `.env` value.
- A commit hash shows only for a commit git finds in this project's own repository. A `.git` file
  pointing at another repository, or an alternates file, makes that repository's commits count as
  "here"; a shallow clone redacts commits beyond its boundary.

**The guard and the shell**
- A NUL byte in a command makes the guard raise, and the dispatcher then lets the call through
  (`rm -rf .say-once` followed by a NUL byte was allowed).
- The guard reads command text; it does not run it, so a disguised command (`eval` with any string,
  `bash -c` with a built string, `source`, `base64 | sh`) can get past it. So can a command that does
  not name `.say-once` exactly: a glob such as `rm -rf .say-once*`, or a program planted where
  `PATH` reaches.
- Some wrappers and groupings let a plain `rm -rf .say-once` through: `timeout 5 rm -rf .say-once`,
  `! rm -rf .say-once`, `coproc rm -rf .say-once`, `{ rm -rf .say-once; }` and bash 5.3's
  `${ cmd; }`.
- The guard reads a file that a command copies or links into an instruction file only when the
  command names it plainly: not through a glob, a variable or after `cd`, not what a program prints,
  not through grouping or `bash -c` (`(cat notes.txt) >> CLAUDE.md`, `bash -c 'cp notes.txt
  CLAUDE.md'`), and only up to 256 KiB of each file. The forms `sort --o=CLAUDE.md a.txt`,
  `sed s/a/b/ CLAUDE.md --in-pl` and `ls >&1/../CLAUDE.md` also get past it. The backstop catches
  what such a command writes, after the fact; nothing in the plugin undoes a deletion in
  `.say-once/`; git can bring back a committed store.
- A program named in the project's own `.git/config` (such as `core.fsmonitor`) is run by git
  whenever git runs, including say-once's own read-only git calls. It needs an earlier write to
  `.git/config`, and the backstop still looks at the result.

**The read-only list**
- After a shell command, the backstop scan is skipped only for these programs: `ls`, `cat`, `head`,
  `tail`, `wc`, `pwd`, `which`, `stat`, `echo`, and `find` without `-delete`, `-rm`, `-exec`, `-execdir`,
  `-ok`, `-okdir`, `-fprint*` or `-fls`. A command with a redirect that writes a file (other than to `/dev/null`), substitution, glob, variable or
  `~` is not skipped. `git`, `rg`, `grep`, `sed`, `sort`, `file` and `printf` are not on the list.
- A shell alias or function named like a listed program is trusted too, and `cat < /dev/tcp/host/80`
  counts as read-only: it opens a connection that the person's command makes, not say-once.

**The files**
- `.say-once/` is for rules only; see "What it writes". The store watcher deletes anything else
  there; Claude is told at once, you are not told directly.
- `say-once status` does not say when the project root does not exist, and does not count rule files
  it could not read; "Hooks ran this session: yes" only means `SAY_ONCE_PROJECT` is set, which a
  person can also set by hand. Written rules (from CLAUDE.md) are not in its counts.
- Without Python 3.9+, `say-once` exits 0 silently; the planned one-line message and exit 1 for the
  command line are not built.
- Session files in the data folder are pruned only after 7 days.

**Not built**
- Learning from a failure that is not a command that cannot run is not built.
- Stale detection for learned rules is partly built: a learned rule (`--fails`) is anchored to the
  files its text names, so a rename can mark it stale. A rule whose text names no existing file has no anchor and is never
  marked stale. A rule that gets a stored check or a block is not marked stale either; it stays
  enforced. Nothing in this README describes the rest as working.

## Troubleshooting

- **Needs:** macOS or Linux (it uses `fcntl`) and Python 3.9 or later. On Linux, `python3` must be
  on `PATH`. On macOS the wrapper tries Homebrew's `python3` (`/opt/homebrew/bin`,
  `/usr/local/bin`), then Apple's `/usr/bin/python3` if the Command Line Tools are installed; a
  `python3` elsewhere (pyenv, conda) is not used.
- **Without Python 3.9+:** hooks and `say-once` do nothing and exit 0 (`say-once status` alone prints
  one line saying so); Claude is told "say-once is off" at SessionStart (the person sees it only if Claude relays it;
  "say-once is off: Python 3.9+ not found"). Install Python 3.9 or later where the wrapper looks
  (above), then start a new session.
- **`/say-once:rules` never runs:** the plugin may not be enabled; run `claude plugin list`, then
  start a new session.
- **Git is optional.** Without it the project root is the nearest folder above you that holds
  `.say-once/`, or else the current folder (with git, the first folder that holds `.say-once/` or
  `.git`). Without git, `--until-branch` never ends, rules carry no git name, every commit hash stays redacted and written rules get no `git blame` date; the rest works.
- **A refusal you did not expect:** the message names the rule and its why. If the change follows
  the rule, retry; the retry goes through. To see every rule, run `/say-once:rules --all`.
- **The in-session install forms:** not verified yet; see [Install](#install).

## Design decisions

Seventeen records of the decisions behind say-once, each with its context, the alternatives and
where it was decided, are in [`docs/adr/`](docs/adr/README.md).

## Uninstall

`claude plugin uninstall say-once` (or `/plugin uninstall`) removes the plugin and its data folder;
`--keep-data` keeps the folder. In each project, delete `.say-once/` and the lines between the
say-once markers in `CLAUDE.md`.

## How it is built

`solution/hooks/hooks.json` sends each of the six events to one dispatcher, `bin/say-once`. It runs
`lib/say_once/main.py`, which calls the modules in `main.MODULES` order: `guard`, `expire`,
`remember`, `scope`, `failures`, `enforce`, `tidy`, `store`, `backstop`. A module that crashes is
skipped; a crash never blocks a tool call or the session (refusals and Stop blocks are on
purpose). It is plain Python standard library, with no installs. Run the unit tests with
`python3 -B -m unittest discover -s tests`. The live end-to-end tests spend Claude usage, so they
skip unless you set `SAY_ONCE_E2E=1`. The `plan/` folder holds the design, the
critiques and the audits, and `.worklog/` holds the work log.

## License

MIT, see [LICENSE](LICENSE).
