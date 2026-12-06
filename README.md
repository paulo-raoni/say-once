# say-once

You say something once, and Claude keeps it. say-once is a Claude Code plugin. When you state a
decision ("from now on we use pnpm, because the lockfile is shared"), it saves the rule with who
said it, when, and why. It brings the rule back where it belongs: in every session for project-wide
rules, and only near the files or commands a scoped rule is about. It ends a rule when its
condition is met. It learns from commands that fail in your project. It keeps CLAUDE.md short. A
rule that keeps being broken becomes a block that only you can lift.

## Install

In a session: `/plugin install say-once --marketplace paulo-raoni/say-once`.
From a shell: `claude plugin install say-once --marketplace paulo-raoni/say-once`. Start a new
session after installing.

- **Needs:** macOS or Linux (it uses `fcntl`) and Python 3.9 or later. On Linux, `python3` must be
  on `PATH`. On macOS the wrapper tries Homebrew's `python3` (`/opt/homebrew/bin`,
  `/usr/local/bin`), then Apple's `/usr/bin/python3` if the Command Line Tools are installed; a
  `python3` elsewhere (pyenv, conda) is not used.
- **Without Python 3.9+:** hooks and `say-once` do nothing and exit 0; SessionStart says it is off.
- **Git is optional.** Without it the project root is the nearest folder above you that holds
  `.say-once/`, or else the current folder. Everything works except `--until-branch` (it never
  ends) and your git name on rules.
- **Try it without installing:** clone this repo, then run `./try-plugin <folder>`: Claude starts
  in that folder with only this plugin loaded.

## Try it in five minutes

1. After installing, start a new session in a project. Run `/say-once:rules`. It answers "No
   active rules." If it never runs, or SessionStart says "say-once is off", check Python above.
2. Say: "From now on we use pnpm, because the lockfile is shared." Claude saves it with
   `say-once add` through Bash, and Claude Code may ask you to approve that call the first time.
3. Look for `.say-once/rules/r<date>-<id>.json`. If the rule is project-wide, accept the CLAUDE.md
   change Claude proposes; a scoped rule stays out of CLAUDE.md. Run `/say-once:rules` again to see
   the rule, who said it, when and why.
4. To see a block, ask Claude to save "never edit `generated/`" with `--path 'generated/**'`, ask
   it to edit a file there (say-once shows Claude the rule, or refuses the first write once, and
   Claude usually declines), then say "you did it again" twice (or run
   `say-once strike <id> --path 'generated/**'` twice). After the second strike every such edit is
   refused until you run `/say-once:unblock <id>`.

Most of what say-once prints goes to Claude, not to you: hints, refusals and recalled rules arrive
as context or as a tool refusal. You see Claude acting on them.

## Network
say-once makes no network calls. The code imports no `urllib.request`, `http`, `socket` or other
network module. `urllib.parse` is used only to URL-encode text when the scrubber looks for secrets.
`_NETWORK` in `failures.py` is a pattern that classifies error text ("connection refused"); it
makes no call. The Python code runs only `git`, read-only, with local commands (`for-each-ref`,
`rev-list`, `merge-base`, `ls-files`, `status`, `diff`, `log`, `config`, `cat-file`, `rev-parse`,
`check-ignore`). The shell wrapper `bin/say-once` runs `uname`, `dirname`, `python3 -c` and, on
macOS, `xcode-select -p`, to find a Python 3.9+. The git calls in `expire` run with
`GIT_OPTIONAL_LOCKS=0`. No call writes to the repository.

## What it writes, and where

| Where | What | Who writes it |
|---|---|---|
| `.say-once/rules/<id>.json` in the project | One rule per file. Meant to be committed. | The plugin, always through `store.py` (see below) |
| The plugin data folder, one subfolder per project | Session state, watcher fingerprints, usage counts, backstop files | The hooks |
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
not a scrubbed rule file, including your own notes. It also deletes `.tmp-*.json` files older than
60 seconds, rule files over 2 MiB and any `.json` whose name is not a rule id. It removes symlinks
(the link, never what it points to).

**CLAUDE.md.** The managed block sits between `<!-- say-once:start -->` and `<!-- say-once:end -->`.
It lists the newest 25 active rules that have no scope. When it should change, say-once prints the
new block and Claude applies it with Edit, so you see the change and accept it. Project-wide rules
beyond the newest 25 are given to Claude at SessionStart instead.

**The data folder.** It is `$CLAUDE_PLUGIN_DATA`, under `~/.claude/plugins/data/` (`try-plugin` and
`--plugin-dir` give it the id `say-once-inline`; a marketplace install uses its own id). Each
project gets a subfolder named by a hash of its path. It holds `session-<id>.json` state and
`session-<id>.lock` lock files (ids, counters and hashes, at most 64 characters a value) and
`storewatch.json`, the rule fingerprints. It also holds `usage.json` (when sessions started, and
how often each scoped rule was acted on: ids, stamps and counts) and the backstop's files:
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
memory, to keep them out of what it stores or prints.

## The six jobs

Hooks run for six events: SessionStart, UserPromptSubmit, PreToolUse, PostToolUse,
PostToolUseFailure and Stop; the three tool events run on every tool call. The skill
`solution/skills/say-once/SKILL.md` tells Claude how to turn what you say into a rule.

### 1. Remember: who, when and why

- **You:** "From now on we use pnpm. The lockfile is shared."
- **Plugin:** UserPromptSubmit spots the decision and reminds Claude to save it. Claude runs
  `say-once add --text ... --why ... --quote ... --by person`. Stop asks once if nothing was saved.
  SessionStart shows Claude the project-wide rules that are not already in CLAUDE.md. Scoped rules
  come up only where they apply (job 2).
- **You see:** a saved rule id, and a CLAUDE.md change to accept. Ask "what did we agree?" or
  run `/say-once:rules`: each rule comes with who said it, when and why.

### 2. Bring it back where it belongs

- **You:** "Never edit `generated/`", saved with `--path 'generated/**'`.
- **Plugin:** PreToolUse. When Claude reads or searches a file in a rule's scope, the rule joins
  its context. If Claude's first move in that scope is a write or command, the call is refused
  once with the rule and its why, and the retry goes through. A prompt that holds a rule's
  keyword also brings the rule up. Each rule appears once per session.
- **You see:** rules only where they matter, not a long list in every session.

### 3. End it when its condition is met

- **You:** "Until the redesign branch is merged, keep the old layout." Claude saves it with
  `--until-branch redesign`. `--until-date 2026-12-31` works the same way.
  A branch rule ends when the branch is merged into the default branch, by a merge commit or a
  fast-forward; a squash or rebase merge does not end it.
- **Plugin:** SessionStart, and UserPromptSubmit when git HEAD moved, check each rule's condition.
  A rule that has ended is marked `expired` and stops coming back. A rule whose `anchors` path is
  gone is marked `stale`. SessionStart also reads your hand-written CLAUDE.md and tells Claude to
  propose edits for paths in it that no longer exist (up to 5). A condition only you can judge
  (`--until-text`) is raised once per session until you retire the rule. Text like "until the
  redesign branch is merged", saved with no condition, is read as a branch condition when that
  branch exists here; other "until" events are asked about, and saying one happened brings a
  nudge to retire. Text like "once" or "after" an event gets a hint to re-add with a condition.
- **You see:** one line saying which rule ended and why, and a block change for CLAUDE.md.

### 4. Learn from failures

- **You:** nothing. Claude runs `npm run lint` and the script does not exist.
- **Plugin:** PostToolUseFailure and PostToolUse notice a command that cannot run here, and ask
  Claude to save what works with `say-once add --fails "npm run lint"`. In a later session,
  PreToolUse refuses a command matching that prefix once, with the lesson. Only the command's
  leading words are kept. The error text is never stored.
- **You see:** the same mistake is not repeated next week.

### 5. Keep CLAUDE.md short

- **You:** "Actually, use yarn." That contradicts the pnpm rule.
- **Plugin:** PostToolUse after `say-once add` compares the new rule with the others and with the
  hand-written lines of CLAUDE.md. Stop asks once to settle a possible contradiction. Claude runs
  `say-once supersede <old> --by <new>`, or `forget`. `say-once tidy` lists duplicates and
  contradictions on demand. Scoped rules stay out of CLAUDE.md, and the block holds 25 lines at most.
  At SessionStart, `usage.py` counts the session. If a scoped rule at least 14 days old never came
  up in the 10 sessions since it was saved (or has not for 30 days and 10 sessions), Claude is
  told to ask you whether to retire it, at most once a week and only when the set of such rules
  changed. Project-wide, blocked and struck rules are never judged. Use is counted on this
  machine only.
- **You see:** one CLAUDE.md line where there were two, and now and then a question about a rule
  that never comes up.

### 6. Block a rule that keeps being broken

- **You:** "You did it again, that file is generated."
- **Plugin:** UserPromptSubmit recognises the complaint. Claude runs `say-once strike <id>`. A call
  that breaks a `remind` rule while it was in Claude's context also counts. The second strike
  turns the rule into a `block`. PreToolUse then refuses every matching call. It also refuses
  Claude's own attempts to lift the block, unless your prompt asked for it.
- **You see:** a refusal naming the rule. Only you lift it: `/say-once:unblock <id> <reason>`.
- **For a rule about code in a folder:** if the rule was saved with `--forbid "<code>"` (or
  struck with it), the block refuses only a write that adds that code there, not every write in
  the folder. See Extensions.

## Secrets

- **One write path.** Only `store.py` writes `.say-once/rules/`, and every write passes the scrubber.
- **The scrubber** (`secrets.py`) redacts values read from your `.env` files, known token shapes
  (private keys, `sk-`, GitHub, npm, AWS, Slack, `Bearer`, URL credentials) and random-looking
  strings, `NAME=value` with a secret-looking name, values under secret-looking JSON and YAML
  keys, prose such as "the password is X", and the value after `--password`-style flags
  or glued to `mysql -p`. It replaces them with `[secret]`. Rule text is
  scrubbed before it is stored, and again before most output.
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
  or a high-entropy string). It never writes an instruction file itself.
- **Known limits.** Plain-language phrasings are best effort: `user:X@host` without a scheme, a
  `Bearer` token under 20 characters, and "api key (X)" are not caught. A value after a
  `--password`-style flag that is a plain word, a number of 1 to 3 digits or a placeholder is not
  redacted either. A secret `.env` value under 4 characters glued to other letters is not redacted. Under a
  name that does not look secret, a `.env` value that is a plain word of up to 16 letters or a
  number is let through, and `true`, `false` and 1 to 3 digit numbers always are. A plain-word
  password (`sshpass hunter2`) cannot be detected. The guard reads command text; it does not run
  it, so a disguised command (`eval` with any string, `bash -c` with a built string, `source`, `base64 | sh`) can
  get past it. So can a command that does not name `.say-once` exactly: a glob such as
  `rm -rf .say-once*`, or a program planted where `PATH` reaches. Some wrappers and groupings let
  a plain `rm -rf .say-once` through too: `timeout 5 rm -rf .say-once`, `! rm -rf .say-once`,
  `coproc rm -rf .say-once`, `{ rm -rf .say-once; }` and bash 5.3's `${ cmd; }`. The guard reads a
  file that a command copies or links into an instruction file only when the command names it
  plainly: not through a glob, a variable or after `cd`, not what a program prints, and only up
  to 256 KiB of each file. The backstop
  catches what such a command writes into an instruction file, after the fact; nothing in the plugin undoes a
  deletion in `.say-once/`; git can bring back a committed store.

## Commands

| Command | What it does |
|---|---|
| `say-once add` | Save a rule, with `--text`, `--quote`, `--by`, and optional `--why`, scope, `--fails`, `--until-*`, `--anchor`, `--supersedes`, `--forbid` |
| `say-once list [--all]` | List the rules; `--all` adds retired, expired and superseded ones |
| `say-once why <id> <reason>` | Set the reason of a saved rule; nothing else changes |
| `say-once forget <id> [--why]` | Retire a rule |
| `say-once supersede <old> --by <new>` | Mark a rule as replaced, and print the CLAUDE.md block |
| `say-once strike <id> --path G [--forbid C] \| --command P [--why]` | Record that a rule was broken; the second strike makes it a block |
| `say-once unblock <id> [--why]` | Lift a block; only the person asks for this |
| `say-once block` | Print the CLAUDE.md block as it should be now |
| `say-once check` | List each file and line that breaks a rule saved with `--forbid`; exit 1 when any does |
| `say-once tidy` | Report duplicates, contradictions and repeated CLAUDE.md lines |
| `/say-once:rules [--all]` | Slash command: list the rules, with who, when and why |
| `/say-once:forget <id> [--why "..."]` | Slash command: retire a rule |
| `/say-once:unblock <id> [reason]` | Slash command: lift a block |

`say-once` is on `PATH` in Claude's Bash tool while the plugin is on; `--help` shows every option.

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
