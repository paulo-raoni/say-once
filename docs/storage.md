# What it writes, network, extensions, Python and timings

Back to the [README](../README.md).

## What it writes, and where

| Where | What | Who writes it |
|---|---|---|
| `.say-once/rules/<id>.json` in the project | One rule per file. Meant to be committed. | The plugin, always through `store.py` (see below) |
| `.say-once/written/<w-id>.json` in the project | `id`, `mode` and `strikes` of a written rule that was struck. No text. | The hooks |
| The plugin data folder, one subfolder per project | Session state, watcher fingerprints, usage counts, backstop files, the written-rules cache | The hooks |
| `pycache/` in the plugin data folder (one for all projects, not per project) | Compiled Python of say-once and of the standard library it imports, so a hook does not compile them on every call. About 2.4 MB, 81 files. Only when `CLAUDE_PLUGIN_DATA` is set (hooks); calls from Claude's Bash never write bytecode. If the folder cannot be written, Python runs without the cache. | The Python interpreter, started by `bin/say-once` with `-X pycache_prefix` |
| `rulepaths.json` in that project's data folder | One sha256 per path value say-once wrote into a rule (hashes only, never the path), so a rescan can tell it from a hand edit | The hooks and the `say-once` command (`add`, `update`) |
| The file named by `CLAUDE_ENV_FILE`, at SessionStart | Two lines: `export SAY_ONCE_PROJECT=<project root>` and `export SAY_ONCE_DATA=<this project's data folder>` | The SessionStart hook |

Nothing else is written, except empty lock files: `claude-md-<hash>.lock` in a `say-once-<uid>` folder of the system temp folder (mode 0700, this user's only), held while the CLAUDE.md block is written (ADR 0023).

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
It lists the newest 25 active rules that have no scope. say-once rewrites it itself whenever those
rules change (after `add`, `why`, `forget`, `supersede`, `block`, when a rule ends, and at
SessionStart): the first block is replaced in place, a second copy is removed, nothing outside the
markers changes, a marker counts only on a line of its own outside a code fence, unmatched or
nested markers leave the file untouched and say how to repair it (ADR 0024), the file keeps its mode, and a CLAUDE.md that is a link is never written through.
With `SAY_ONCE_CLAUDE_MD=off`, say-once only prints the new block and Claude applies it with Edit (or
Write, if there is no CLAUDE.md yet), so you see the change and accept it. Project-wide rules
beyond the newest 25 are given to Claude at SessionStart instead. It only ever points at the
project's own CLAUDE.md, never at `~/.claude/CLAUDE.md`.

**The data folder.** It is `$CLAUDE_PLUGIN_DATA`, under `~/.claude/plugins/data/` (`try-plugin` and
`--plugin-dir` give it the id `say-once-inline`; a marketplace install uses its own id). Each
project gets a subfolder named by a hash of its path. It holds `captured.json` (the sentences of a
prompt that stated a rule, with who and when, until the session saves a rule or runs `dismiss`, and the ids of sessions that ended, so a later session saves only an ended session's words; never
written when the scrubber finds anything in them, or when they may hold a credential: a credential
word or a word that looks like a value, ADR 0023), `session-<id>.json` state and
`session-<id>.lock` lock files (and `usage.lock`, `written.lock` and `captured.lock`). The session state holds ids,
counters and hashes, at most 64 characters a value. The folder also holds `storewatch.json` (the
rule fingerprints, a file of its own, not part of any session's state),
`usage.json` (when sessions started, and
how often each scoped rule was acted on: ids, stamps and counts), `written.json` (the written
rules found: ids, file paths, line numbers, command prefixes or globs, dates, never a line's text)
and the backstop's files:
`backstop.json` (file paths, stamps and hit hashes of the last scan) and `backstop.key` (a random key, mode
0600 on macOS and Linux, the folder's access lists on native Windows, used to hash lines). The backstop's per-session baseline is in the session file. Session
files over 7 days old (and their lock files), and `.tmp-*.json` files over a day old, are deleted
at SessionStart, never the current
session's, and a session that comes back after that starts without its marks, so its rules show
again. The `say-once` command line keeps no state there, except `rulepaths.json`: it writes that
file when `SAY_ONCE_PROJECT` is exactly the project root and `SAY_ONCE_DATA` is a folder named by
the hash of that root, as the SessionStart hook sets them; otherwise it writes nothing there.

**`rulepaths.json`.** For each rule, the sha256 of each path value say-once was given to write
(`scope.paths`, `anchors`, `until.path_exists`, `until.path_absent`, `check.glob`), mixed with the
project root, the rule id and the field name. It is mode 0600 (on native Windows the folder's access lists, and the `say-once` command writes no `rulepaths.json` there, see [Known limits](limits.md#known-limits)), written whole through a temp file,
never inside the rule file, and entries of rules that no longer exist are dropped when it is
written. A rescan skips only the random-looking-name check for a path value whose hash matches, so
a rule keeps its path when its folder was moved or deleted later on this machine. Any other value
(a hand edit, no entry, a damaged file, another project's file) is scrubbed in full, and `.env`
values and token shapes are always redacted. Two writers at once can lose an entry; a lost entry
only means a full scrub the next time.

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
missing object. The shell wrapper `bin/say-once` runs `uname`, `dirname` and, on
macOS, `xcode-select -p`, to find a Python 3.9+; the Python entry checks its own version. Every git call runs with `GIT_OPTIONAL_LOCKS=0`.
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
wrapper `bin/say-once` finds a Python 3.9+, and without one every hook exits 0 and prints
nothing, except SessionStart, which says "say-once is off". The record of this choice is
[ADR 0002](adr/0002-python-stdlib-runtime.md).

## Hook timings

**Reads with no path rule (2026-12-14, review finding 8).** PreToolUse runs for Read, Glob and Grep
so that a path rule comes in before a read in its folder ([ADR 0013](adr/0013-scoped-rules-only-in-say-once.md)).
With no active path rule, the entry now returns before say-once's modules load
(`say_once/fastpath.py`). A Read through `bin/say-once`, filled bytecode cache, median of 40 runs,
Python 3.13, 4-CPU review container: 85 ms before, 31 ms after; with a path rule the full hook
runs (109 ms, as it shows the rule). The Post hooks run for every tool except the read-only ones.

**The bytecode cache (2026-12-08).** `bin/say-once` used to run Python with `-B`, so every hook
compiled every module again. It now passes `-X pycache_prefix=$CLAUDE_PLUGIN_DATA/pycache`, so the
compiled files sit outside the plugin folder (the original reason for `-B`: no `__pycache__` in
the plugin folder). `-X` is used because the wrapper runs Python with `-E`, which ignores
`PYTHONPYCACHEPREFIX`. Without an absolute `CLAUDE_PLUGIN_DATA` (Claude's Bash, an empty or a
relative value) the wrapper keeps `-B`, because an empty prefix would write `__pycache__` beside
the sources. `PreToolUse` on a project with no rules, median of 21 runs, 2026-12-08, Python 3.14.4,
14-CPU machine, load average 7 to 8 from other jobs: 104 ms before; 51 ms with a filled cache; 208 ms
for the first hook after an install or upgrade, with the cache folder empty (the prefix also holds the
standard library's compiled files, which `-B` read from the standard library's own folder, so that
first call compiles them too). Limits: the first hook after an install or an upgrade is slower;
the cache of an old plugin version is not removed; and a file planted in `pycache/` runs in every hook of every
project (the cache is shared by all projects). The cache also holds the standard library's compiled
files, so a planted one survives a plugin upgrade or reinstall. say-once refuses Claude's own writes
to its data folder (from #132); deleting the `pycache/` folder clears the cache. The numbers below were measured before this change.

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
- The numbers predate the later refactors and fixes (PRs #50 to #57 and others since); nobody measured again.
  Source: `plan/s8/perf/audit.md`.
