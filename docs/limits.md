# Known limits and troubleshooting

Back to the [README](../README.md).

## Known limits

Each limit is one line. Where a limit says "on purpose", it is a decision the owner took.

**Prompts and permissions**
- The skill's pre-approval lasts only the turn in which Claude invoked the skill. In a later turn
  `strike` and `block` may ask again. `add`, `list`, `why`, `check` and `tidy` do not, in any turn
  and in subagents too, because say-once's hook approves them when Claude runs them by the
  plugin's full path, as the skill and say-once's own hints tell it to (see
  [permission prompts](permissions.md)). A bare `say-once` call is never approved.
- On native Windows the hook approves a say-once call only if its path has no backslash inside
  double quotes, and say-once's own hints there give a double-quoted backslash path, so in practice
  the commands Claude is told to run keep prompting. This does not mean the hook can never approve
  anything there.
- If `CLAUDE_PLUGIN_ROOT` names a different path from the real one (a symlinked install), the hook
  matches only the `CLAUDE_PLUGIN_ROOT` path. The skill and the hook's hints use that path, so they
  are approved; only the hints the command line prints itself, which use the real path, are not.
- Claude can save a rule in your name without asking you first, on any turn, subagents included.
- `say-once check`, and `add` with `--path` or `--forbid`, run `git ls-files`; if the project's git
  config names a `core.fsmonitor` program, that program now runs with no prompt.
- `say-once add --supersedes <id>` retires the old rule with no prompt inside the skill's turn,
  because the skill pre-approves `add`; the hook itself never approves it. The skill makes Claude say in the same reply which rule it replaced, and `list --all`
  still shows the old one.
- In auto mode, Claude Code's classifier, not you, decides whether to ask before Claude runs
  `unblock`. say-once's own hook then stops Claude lifting a block: it refuses unless your own
  message holds the rule id and a word such as "unblock". It guards blocks only: forgetting or
  superseding a rule that is not a block is not stopped by it.
- A lift that is disguised (a binary name in a variable, a python call, `base64 | sh`, an id read from a
  file) is not caught by a text check.

**Reminders and blocks**
- A rule scoped to a command refuses that exact command once per session, unless the rule plainly
  recommends it: a rule on `npm test` whose whole text is "Use `npm test`" (or "Use `npm test`, not
  `yarn test`") lets the first bare `npm test` through, with the rule shown as context. Any wording
  outside the plain shapes (listed in [How it works](how-it-works.md#2-bring-it-back-where-it-belongs))
  still refuses it once. A longer command that the rule's text names and recommends runs at once; one
  it forbids does not ("Never run `npm test -- --ci`" still refuses it).
- A recommendation followed by one bare word that is really a condition, such as "Use `npm test`,
  not yet" or "Use `npm test`, not locally", is read as "use it, not <that word>" and goes through
  on first use.
- Subagents (from the Claude Code docs and the code, not run live): a block applies to a subagent's tool
  calls; path reminders and first-use refusals fire there too, but may be skipped if the rule was already
  shown in the session, since whether a subagent shares those marks is not verified. Keyword reminders
  (they fire on your prompt) and the Stop "save it" note do not reach a subagent.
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
  as `[secret]` when the folder does not exist in the project (and say-once did not write that path
  on this machine), and then never matches: the rule is not shown, not enforced and never marked stale. A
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
- While a written rule is blocked, the line guard refuses the harmless `ln -s CLAUDE.md AGENTS.md`.
  It reads `bash -c`, `eval`, `env -S`, the prefixes `sudo`, `timeout`, `nice`, `exec`, `xargs`,
  here-strings, heredocs and text piped into a shell, and `git rm`/`git -C`, `find -delete` and
  `rsync` onto the file; a command too nested to read in full (more than 64 inner commands or one
  over 64 KB) is refused. Writing a `.env`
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
  not caught. A `Bearer` token of 8 to 19 letters in lower case or Capitalized, with no digit, is read as prose
  and kept, as are a quoted token, `BEARER` in capitals and `Bearer: tok`; a token of 20 or more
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
- A `.env` file is read as UTF-8, UTF-16 LE or UTF-16 BE by its byte-order mark; UTF-16 without a mark and UTF-32 are not read, so their values are not collected.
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
- A NUL byte in a command can still make the store guard raise, and the dispatcher then lets the
  call through (`rm -rf .say-once` followed by a NUL byte was allowed); the line guard keeps a word
  it cannot resolve as possibly the protected file.
- The guard reads command text; it does not run it, so a disguised command (`eval` with any string,
  `bash -c` with a built string, `source`, `base64 | sh`, `curl ... | sh`) can get past it. So can a command that does
  not name `.say-once` exactly: a glob such as `rm -rf .say-once*`, or a program planted where
  `PATH` reaches. A command with more than 64 nested commands is refused unread.
- Some groupings let a plain `rm -rf .say-once` through:
  `! rm -rf .say-once`, `coproc rm -rf .say-once`, `{ rm -rf .say-once; }` and bash 5.3's
  `${ cmd; }`.
- The guard reads a file that a command copies or links into an instruction file only when the
  command names it plainly: not after `cd` (a command that names the file through a variable is
  refused instead), not what a program prints,
  not through grouping (`(cat notes.txt) >> CLAUDE.md`), and only up to 256 KiB of each file. The forms `sort --o=CLAUDE.md a.txt`,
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
- `.say-once/` is for rules only; see ["What it writes"](storage.md#what-it-writes-and-where). The store watcher deletes anything else
  there; Claude is told at once, you are not told directly.
- `say-once status` does not say when the project root does not exist, and does not count rule files
  it could not read; "Hooks ran this session: yes" only means `SAY_ONCE_PROJECT` is set, which a
  person can also set by hand. Written rules (from CLAUDE.md) are not in its counts.
- Without Python 3.9+, `say-once` exits 0 silently, except `say-once status`, which prints one line
  saying so; the planned one-line message and exit 1 for the
  command line are not built.
- Session files in the data folder are pruned only after 7 days.
- Claude's own calls are refused when they run a hook (`say-once hook ...`, `hook` followed by a hook
  event name in any program, or the same two words as neighbouring strings in a Python argument list),
  run `say-once unblock` through such a list, write to the plugin's data folder or its code by a named
  path, by the variables `$SAY_ONCE_DATA`, `$CLAUDE_PLUGIN_DATA` and `$CLAUDE_PLUGIN_ROOT`, by the plugin
  cache (`.claude/plugins`, or `$CLAUDE_CONFIG_DIR/plugins`, with globs, `~` or `$HOME`) or by a
  `$(command -v say-once)` lookup, or put the key `unblock_ok`, or one of the two data variables, into a
  command that writes or runs a script. A Python script that holds `'.claude'` and `'plugins'` (or
  `'plugins'` and `'data'`) as separate strings together with a write is refused too. A file Claude
  writes is checked the same way, and also refused when it holds `say-once unblock`. The person's own
  `say-once ...` call, by its full path too, is never a plugin write, whatever its arguments; a
  redirect or a second command on the same line is judged on its own.
  The write tools read are the shell's redirects (`>`, `>>`, `>|`), `tee`, `cp`, `mv`, `rm`, `sed -i`,
  `patch`, `curl -o`, `wget`, `tar -x`, `unzip`, `ex`, `vi` and `vim`, `find -exec` or `-delete`, and
  Python or node code that writes. A `find` by the name `say-once` or `say_once` with an action, or
  piped to `xargs` with a write tool, is refused, and so is a script that writes and names
  `which('say-once')`, a string with `say_once` or `enforce.py`, or reads `CLAUDE_CONFIG_DIR` from the
  environment. A read that only goes to a file (`cat x > f`, `ls d > f`, `grep p . > f`) and a
  `git commit -m` message are allowed; the redirect target is judged on its own.
- Not caught, by kind:
  - A name or key built from pieces or encoded: `'unblock'+'_ok'`, `\x5f`, base64, a path put together
    in a shell variable, the `say-once` name held in a variable, a `cd` into the folder and then a
    relative write.
  - A lookup through a tool not listed above (`locate`, `fd`, `ls -R` piped to a script of Claude's own),
    or a script file Claude already ran.
  - Claude changing Claude Code's settings or disabling the plugin, and any program running as the same
    user, which can always change the plugin and its data: say-once stops Claude's own tool calls doing
    so, not other programs.
  - An in-place editor or formatter the guard does not know: `awk -i inplace` (and `gawk`),
    `emacs --batch`, `black`, `prettier --write`. The guard reads only the write tools it knows, so
    another one can change the plugin's code or `.say-once/` (the latter also on earlier versions).
- Known false positives: reading the plugin or its data with `cp` or a `python3` one-liner, a Python
  or node file that writes and holds `say_once`, `enforce.py` or those path strings for another reason,
  a `find` by the name `say-once` with `-exec` of a reader, and a file that holds `say-once unblock`
  (a README, say). When the plugin lives inside the project's git work tree (`--plugin-dir`,
  `./try-plugin`), its code is not guarded and may hold `unblock_ok`, only its data folder is guarded; a
  project that is the home folder, or a plugin under `~/.claude`, never gets that exemption.

**Native Windows** (needs Git for Windows; see Troubleshooting)
- Redaction of a path field that the `say-once` command wrote itself (the digest that stops a rescan from
  scrubbing it for looking random) is off for the command: it cannot check a data folder's owner and mode, so it
  keeps none. A path it wrote whose folder has since moved or gone is scrubbed again on a rescan, as a
  hand-edited one is. The hooks still keep a digest for a check they derive when a rule strikes.
- Files in the data folder take the folder's own access lists, not mode 0600; rule files in `.say-once/` take
  the project folder's access lists.
- A same-size edit to a rule file with its modification time put back is not noticed by the rescan: Windows
  reports the creation time, not the change time, as the file's change time.

**Not built**
- Learning from a failure that is not a command that cannot run is not built.
- Stale detection for learned rules is partly built: a learned rule (`--fails`) is anchored to the
  files its text names, so a rename can mark it stale. A rule whose text names no existing file has no anchor and is never
  marked stale. A rule that gets a stored check or a block is not marked stale either; it stays
  enforced. Nothing on this page describes the rest as working.

## Troubleshooting

- **Needs:** macOS, Linux, or native Windows with Git for Windows (its Git Bash runs the hooks; if Git is in an unusual place, Claude Code's `CLAUDE_CODE_GIT_BASH_PATH` points to `bash.exe`), and Python 3.9 or later. On native Windows the wrapper tries `py -3`, `python`, then `python3` on the PATH that Git Bash sees, and skips a `python` or `python3` in a `WindowsApps` folder (where the Microsoft Store's stub lives, and also a Store-installed Python's aliases, so install Python from python.org, which brings `py`); this was checked by hand inside Claude Code on one Windows machine (see [Verified](verified.md)). Files are locked with `fcntl` on macOS and Linux and `msvcrt` on Windows. On Linux, `python3` must be
  on `PATH`. On macOS the wrapper tries Homebrew's `python3` (`/opt/homebrew/bin`,
  `/usr/local/bin`), then Apple's `/usr/bin/python3` if the Command Line Tools are installed; a
  `python3` elsewhere (pyenv, conda) is not used.
- **Without Python 3.9+:** hooks and `say-once` do nothing and exit 0 (`say-once status` alone prints
  one line saying so, "say-once is off: Python 3.9+ not found. See Troubleshooting in the README"); Claude is told "say-once is off" at SessionStart (the person sees it only if Claude relays it;
  "say-once is off: Python 3.9+ not found"). Install Python 3.9 or later where the wrapper looks
  (above), then start a new session. A Python that is too old is skipped: the entry checks its own
  version and hands back to the wrapper, which tries the next one. A `python3` that is executable but
  crashes before the entry runs is not skipped: its error shows and the hook exits 0 anyway
  ([ADR 0019](adr/0019-one-python-launch-per-call.md)).
- **`/say-once:rules` never runs:** the plugin may not be enabled; run `claude plugin list`, then
  start a new session.
- **Git is optional.** Without it the project root is the nearest folder above you that holds
  `.say-once/`, or else the current folder (with git, the first folder that holds `.say-once/` or
  `.git`). Without git, `--until-branch` never ends, rules carry no git name, every commit hash stays redacted and written rules get no `git blame` date; the rest works.
- **A refusal you did not expect:** the message names the rule and its why. For a first-time
  reminder, if the change follows the rule, retry; the retry goes through. A block stays until
  `/say-once:unblock`. A refusal that names no rule (an edit inside `.say-once/`, a secret headed for
  CLAUDE.md, or Claude trying to lift a block itself) is not lifted by retrying. To see every rule,
  run `/say-once:rules --all`.
- **The in-session install forms:** `/plugin marketplace add` then `/plugin install say-once@say-once` is verified;
  `/plugin install say-once --marketplace ...` is not. See [Install forms](verified.md#install-forms).
