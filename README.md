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

Needs macOS, Linux, or Windows with Git for Windows (native Windows not yet run inside Claude Code), and
Python 3.9 or later. Start a new session after installing. Install details,
and what was and was not verified, are under [Install](#install); trouble is under
[Troubleshooting](#troubleshooting).

## Install

What was verified: the two shell forms below were run for real on Claude Code 2.1.336 and 2.1.337,
with an empty `CLAUDE_CONFIG_DIR` and no sign-in. Each said "Successfully installed plugin:
say-once@say-once (scope: user)", and `claude plugin list` showed it enabled.

- One line (verified): `claude plugin install say-once --marketplace paulo-raoni/say-once`
- Two steps (verified): `claude plugin marketplace add paulo-raoni/say-once`, then
  `claude plugin install say-once@say-once`

Not verified yet: the in-session `/plugin` forms (`/plugin marketplace add paulo-raoni/say-once`,
then `/plugin install say-once@say-once`, and `/plugin install say-once --marketplace
paulo-raoni/say-once`). They need a signed-in interactive session and were not run; use the shell
forms.

**Native Windows needs Git for Windows and Python 3.9 or later.** Claude Code runs a plugin's hooks
through Git Bash on Windows (from Claude Code's hooks documentation), and say-once's wrapper then
looks for Python as `py -3`, `python` or `python3` on the PATH that Git Bash sees; a `python` or
`python3` inside a `WindowsApps` folder is skipped: that is where the Microsoft Store's stub lives, and also
the aliases of a Store-installed Python, so install Python from python.org, which brings `py`. If
Git is installed somewhere unusual, Claude Code's own setting `CLAUDE_CODE_GIT_BASH_PATH` points to
`bash.exe`. On native Windows without Git Bash, every hook exits 0 and prints nothing, so no tool call
is blocked and say-once is off; this was run in real PowerShell 5.1 and 7, not yet inside Claude Code
([ADR 0018](docs/adr/0018-hooks-polyglot-line.md)). What was checked: the fast suite runs on Windows in
CI (informational, it does not block a merge) and starts the wrapper through Git Bash. What was not: a
live run inside Claude Code on native Windows. A few things differ there; see
[Known limits](docs/limits.md#known-limits) (the Native Windows group). WSL2 keeps working as before.

Built for macOS and Linux and, under Git Bash, native Windows; the tests run on all three in CI, and
live runs were on Linux (WSL2). It needs Python 3.9 or later; details and the other requirements are in
[Troubleshooting](docs/limits.md#troubleshooting).

To try it without installing, clone this repo and run `./try-plugin <folder>`: Claude starts in that
folder with only this plugin loaded.

## Try it in five minutes

1. After installing, start a new session in a project. Run `/say-once:status`. It shows the Python it
   uses, the project folder and the rule counts, with "Hooks ran this session: yes". If it never
   runs, or Claude says say-once is off, see [Troubleshooting](#troubleshooting). Before you save the
   first rule, read [what Claude Code asks you](docs/permissions.md).
2. Say: "From now on we use pnpm, because the lockfile is shared." Claude saves it with `say-once add`
   through Bash.
3. Look for `.say-once/rules/<id>.json` (such as `r20261207-b47703.json`). If the rule is project-wide,
   accept the CLAUDE.md change Claude proposes; a scoped rule stays out of CLAUDE.md. Run
   `/say-once:rules` to see the rule, who said it, when and why.
4. To see a block, ask Claude to save "never edit `generated/`" with `--path 'generated/**'`, then ask
   it to edit a file there. say-once shows Claude the rule, or refuses the first write once, and
   Claude usually declines. If an edit goes ahead after the rule was shown, it counts as a strike
   without a complaint; you can also say "you did it again" (or ask Claude to run
   `say-once strike <id> --path 'generated/**'`). After the second strike every such edit is refused
   until you run `/say-once:unblock <id>`.

Most of what say-once prints goes to Claude, not to you: hints, refusals and recalled rules arrive
as context or as a tool refusal. You see Claude acting on them.

## The six jobs

Each job links to its full section in [How it works](docs/how-it-works.md).

| Job | One example |
|---|---|
| [1. Remember: who, when and why](docs/how-it-works.md#1-remember-who-when-and-why) | You say "from now on we use pnpm, the lockfile is shared"; later, "what did we agree?" names who said it, when and why. |
| [2. Bring it back where it belongs](docs/how-it-works.md#2-bring-it-back-where-it-belongs) | A rule saved for `generated/**` joins Claude's context when it reads or edits a file there, and does not appear for work in `server/`. |
| [3. End it when its condition is met](docs/how-it-works.md#3-end-it-when-its-condition-is-met) | "Until the redesign branch is merged, keep the old layout" ends when that branch is merged. |
| [4. Learn from failures](docs/how-it-works.md#4-learn-from-failures) | Claude runs `npm run lint`, the script does not exist, and it is asked to save what works; next week the same command is refused once with the lesson. |
| [5. Keep CLAUDE.md short](docs/how-it-works.md#5-keep-claudemd-short) | "Actually, use yarn" after a pnpm rule: say-once points at the contradiction and the old rule is superseded, so CLAUDE.md holds one line, not two. |
| [6. Block a rule that keeps being broken](docs/how-it-works.md#6-block-a-rule-that-keeps-being-broken) | After the rule was shown, an edit to a generated folder in one turn and another in the next turn make two strikes, and the third edit is refused until you lift the block. |

## A rule's life in five steps

1. You state a decision, and Claude saves it with who, when and why.
2. say-once brings it back where it applies: at session start for project-wide rules, near the
   files or commands it names for scoped ones.
3. A call that breaks it is a strike; the second strike makes the rule a block.
4. A block refuses every matching call until you type `/say-once:unblock`.
5. The rule ends when its condition is met, or when you forget or supersede it. A rule that names a
   file can be set aside when that file is removed or renamed on the default branch, and comes
   back when the file does.

The diagram is in [How it works](docs/how-it-works.md#a-rules-life).
Lines you already wrote in CLAUDE.md that forbid a backticked command or path are enforced too,
without saving them again.

## What it writes, and where

Rule files go to `.say-once/rules/<id>.json` in the project, one per file, meant to be committed.
The hooks keep their state in the plugin data folder; the `say-once` command adds only
`rulepaths.json` there. A struck line from CLAUDE.md leaves only its id, mode and strike count
in `.say-once/written/`, never the line's text. The hooks write two lines to `CLAUDE_ENV_FILE` at
SessionStart. The plugin never writes `CLAUDE.md`: it prints a block and Claude applies it with
Edit (or Write, if there is no CLAUDE.md yet). Nothing else is written. Everything, with the rule file fields, is in
[What it writes](docs/storage.md#what-it-writes-and-where).

say-once makes no network calls and no model calls
([Network](docs/storage.md#network)). Secrets are scrubbed before anything is stored or printed. A shell
command that would copy a secret into CLAUDE.md is refused before it runs; a disguised one is
reported right after ([Secrets](docs/secrets.md)).

## Troubleshooting

- **Without Python 3.9+:** hooks and `say-once` do nothing and exit 0 (`say-once status` alone prints
  one line saying so, "say-once is off: Python 3.9+ not found. See Troubleshooting in the README");
  Claude is told "say-once is off" at SessionStart. Install Python 3.9 or later, then start a new
  session. A `python3` that is found but crashes shows its own error; fix or remove it. On macOS only
  Homebrew's or Apple's `python3` is used, not pyenv or conda.
- **`/say-once:rules` never runs:** the plugin may not be enabled; run `claude plugin list`, then
  start a new session.
- **A refusal you did not expect:** the message names the rule and its why. For a first-time
  reminder, if the change follows the rule, retry; the retry goes through. A block stays until
  `/say-once:unblock`. A refusal that names no rule (an edit inside `.say-once/`, a secret headed for
  CLAUDE.md, or Claude trying to lift a block itself) is not lifted by retrying.

All cases are in [Known limits and troubleshooting](docs/limits.md#troubleshooting).

## Verified and not verified

Verified: the shell install forms on Claude Code 2.1.336 and 2.1.337; live end-to-end tests on
Sonnet 5.5 and Opus 5.5 (one known failure on Sonnet, see [Verified](docs/verified.md)); the fast suite (1,339 tests) in CI
on Ubuntu and macOS, Python 3.9 to 3.13; the same suite on Windows in CI, which does not block a merge; Linux in WSL2. Not verified: the in-session `/plugin`
install forms, an interactive session, live tests on macOS, a live run inside Claude Code on native Windows. The full table is in [Verified and not verified](docs/verified.md).

## Limits you will likely hit

- A rule that Claude always obeys never reaches a block: a refused attempt is not a break. This is on
  purpose.
- A rule scoped to a wide folder such as `src` comes up on unrelated edits under it.
- The guard reads command text; it does not run it, so a disguised command (`eval`, a command built
  from a string, `base64 | sh`, a wrapper such as `timeout 5 rm -rf .say-once`) can get past it.
- Plain-language secrets are best effort: a plain-word password (`sshpass hunter2`) cannot be detected.
- A rule about a hash- or UUID-named folder that does not exist is saved with that name hidden as
  `[secret]`, and then never applies.
- A rule held until anything other than a branch, a date, a path, a pull request or a git tag is not
  ended by the plugin; it asks you once per session.
- `.say-once/` is for rules only: the store watcher deletes anything else there, including your notes.
- Native Windows (Git Bash) has not been run inside Claude Code; there the `say-once` command keeps no digest for
  redaction (b), files take the folder's access lists instead of mode 0600, and a same-size edit with its time
  put back is missed by the rescan; see [Known limits](docs/limits.md#known-limits) (the Native Windows group).

All of them, grouped by kind, are in [Known limits](docs/limits.md#known-limits).

## More

- [How it works](docs/how-it-works.md): a rule's life, with the diagram, and the six jobs in full
- [Commands](docs/commands.md) and [permission prompts](docs/permissions.md)
- [Secrets](docs/secrets.md)
- [What it writes, network, extensions, why Python, hook timings](docs/storage.md)
- [Known limits and troubleshooting](docs/limits.md) and [what was verified](docs/verified.md)
- [Design decisions, uninstall, how it is built](docs/design.md); the decision records are in
  [`docs/adr/`](docs/adr/README.md)

## License

MIT, see [LICENSE](LICENSE).
