<div align="center">

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/img/logo-on-dark.png">
  <img src="docs/img/logo-on-light.png" alt="say-once" width="300">
</picture>

paulo-raoni/say-once

# Say a decision once, and Claude keeps it: who said it, when and why, brought back where it applies.

![Claude Code plugin](https://img.shields.io/badge/Claude_Code-plugin-D97757) ![Python 3.9+](https://img.shields.io/badge/Python-3.9%2B-3776AB) ![No network](https://img.shields.io/badge/network-none-2EA44F) ![MIT license](https://img.shields.io/badge/license-MIT-blue) [![tests](https://github.com/paulo-raoni/say-once/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/paulo-raoni/say-once/actions/workflows/tests.yml)

</div>

[![Watch the 2:32 demo](https://img.youtube.com/vi/5sRC911s6d0/maxresdefault.jpg)](https://youtu.be/5sRC911s6d0)

[Watch the 2:32 demo (YouTube)](https://youtu.be/5sRC911s6d0)

<sub>Narrated by me. Edited with Claude Code and ffmpeg, following my own editing guidelines; every terminal shot is a real recording.</sub>

![A rule saved in one session, then a refused write in a new one](docs/img/hero.gif)

*Recorded with vhs from real sessions; waits cut.*

| Without say-once | With say-once |
|---|---|
| You repeat the decision every session. | You say it once; it is saved with who, when and why. |
| Claude forgets the rule where it matters. | The rule comes back when Claude works where it applies. |
| The same mistake comes back. | A rule that keeps being broken becomes a block only you can lift. |

## Install

```
claude plugin install say-once --marketplace paulo-raoni/say-once
```

Or inside a session (verified): `/plugin marketplace add paulo-raoni/say-once`, then
`/plugin install say-once@say-once`.

macOS, Linux, or Windows (with Git for Windows; WSL2 also works), Python 3.9+; native Windows was checked
by hand in Claude Code on one machine ([Verified](docs/verified.md)). Start a new session after installing.
Windows needs and limits are in [Known limits](docs/limits.md#known-limits)
(the Native Windows group).

## Try it

1. Start a new session in a project and run `/say-once:status`. It shows the Python it uses, the
   project folder and the rule counts.
2. Say: "From now on we use pnpm, because the lockfile is shared." Claude saves it with `say-once add`
   through Bash.
3. Run `/say-once:rules` to see the rule, who said it, when and why.

   ![The output of /say-once:rules](docs/img/rules.png)

   Claude answers (recorded 2026-12-08, `claude -p` on Sonnet 5.5, in a throwaway project):

   ```
   Saved the rule: use pnpm, not npm or yarn, because the lockfile is shared. I'll use pnpm for any install or script commands from here on.
   ```

## The six jobs

| Job | One example | In the video |
|---|---|---|
| [1. Remember: who, when and why](docs/how-it-works.md#1-remember-who-when-and-why) | You say "from now on we use pnpm, the lockfile is shared"; later, "what did we agree?" names who said it, when and why. | [0:32](https://youtu.be/5sRC911s6d0?t=32) |
| [2. Bring it back where it belongs](docs/how-it-works.md#2-bring-it-back-where-it-belongs) | A rule saved for `generated/**` joins Claude's context when it reads or edits a file there, and does not appear for work in `server/`. | [1:07](https://youtu.be/5sRC911s6d0?t=67) |
| [3. End it when its condition is met](docs/how-it-works.md#3-end-it-when-its-condition-is-met) | "Until the redesign branch is merged, keep the old layout" ends when that branch is merged. | [1:31](https://youtu.be/5sRC911s6d0?t=91) |
| [4. Learn from failures](docs/how-it-works.md#4-learn-from-failures) | Claude runs `npm run lint`, the script does not exist, and it is asked to save what works; next week the same command is refused once with the lesson. | [2:09](https://youtu.be/5sRC911s6d0?t=129) |
| [5. Keep CLAUDE.md short](docs/how-it-works.md#5-keep-claudemd-short) | "Actually, use yarn" after a pnpm rule: say-once points at the contradiction and the old rule is superseded, so CLAUDE.md holds one line, not two. | [2:12](https://youtu.be/5sRC911s6d0?t=132) |
| [6. Block a rule that keeps being broken](docs/how-it-works.md#6-block-a-rule-that-keeps-being-broken) | After the rule was shown, an edit to a generated folder in one turn and another in the next turn make two strikes, and the third edit is refused until you lift the block. | [1:47](https://youtu.be/5sRC911s6d0?t=107) (strikes and block); unblock at about [2:03](https://youtu.be/5sRC911s6d0?t=123) |

How a rule moves from saved to ended is in the [diagram](docs/how-it-works.md#a-rules-life).

## Extensions

The first three are the brief's extensions; more in [Extensions](docs/storage.md#extensions).

| Extension | What it does | In the video |
|---|---|---|
| Retire instructions that never matter | Asks once whether a rule that never came up should go. | not shown in the video; tested by `tests/test_retire.py` |
| Turn a command that keeps failing into an instruction | Saves the lesson; the command is refused once later. | [2:09](https://youtu.be/5sRC911s6d0?t=129) |
| Back an instruction with a check | A rule that keeps being broken becomes a refusal. | [1:47](https://youtu.be/5sRC911s6d0?t=107) |
| Enforce rules already written in CLAUDE.md | Only lines that ban a backticked command or path, or say "use X, not Y" for two known tools (npm, pnpm, ...): each break is a strike, and the second makes it a block. | [2:17](https://youtu.be/5sRC911s6d0?t=137) |
| Rules come back after a compaction | When SessionStart reports a compaction, the "already shown" marks are cleared, so scoped rules are reminded or refused again and a failing command is refused once more; unscoped rules missing from the CLAUDE.md block are listed again, and "holds until" questions are asked again. Checked by running the hooks; in a live session on Claude Code 2.1.339 only the scoped-rule reminder was seen coming back. | not shown in the video; tested by `tests/test_hooks.py`, `tests/test_s8_seen_and_dupes.py`, `tests/test_expire.py` |

## Measured

| What | Result |
|---|---|
| Fast suite | 1,653 tests in 75 modules, 0 failures, 19 skipped, 65.3 s (2026-12-08, shared machine) |
| CI | 16 jobs: a lint job (ruff and mypy), then Ubuntu, macOS and Windows (Windows informational) x Python 3.9 to 3.13 (3.9 on ubuntu-24.04); the main run after PR #125 (2026-12-08) succeeded |
| Secrets check | Passed on both models in blind grading 4 |
| Hook time | Median 104 ms per hook before the bytecode cache, 51 ms with it; the first hook after an install or upgrade, which fills the cache, takes about 208 ms (`PreToolUse`, 21 runs each, wall time including process start, 14-CPU machine under load from other jobs, Python 3.14.4; [Hook timings](docs/storage.md#hook-timings)) |
| Strict internal blind grading on unseen tasks (grading 4, 2026-12-07) | Sonnet 12/18, Opus 14/18 |

The grading: a fresh Opus that wrote none of the plugin ran a fixed battery of tasks it had not seen on a
test project, and scored each of the six jobs from 0 to 3 (so 18 is the most); noise or a missing who, when
or why caps a job at 2 ([results](plan/s8/blind-grading-4.md)).

## Why this design

- Its own small store: one JSON file per rule, with who, when and why ([storage](docs/storage.md), [ADR 0003](docs/adr/0003-one-json-file-per-rule-committed.md)).
- Hooks instead of model calls: it works from Claude Code's hooks and calls no model ([ADR 0001](docs/adr/0001-no-model-or-network-calls.md)).
- Local only: say-once makes no network calls of its own ([Network](docs/storage.md#network)).

## What it writes

- Rules go to `.say-once/rules/<id>.json` in the project, one per file; commit them.
- Its own state goes to the plugin data folder, under `~/.claude/plugins/data/`.
- Compiled Python (the bytecode cache) goes to `pycache/` in that same folder, never into the plugin folder.
- It keeps one managed block in the project's own `CLAUDE.md`, between `<!-- say-once:start -->` and
  `<!-- say-once:end -->`, in step with the rules that have no scope: it replaces that block in place
  and never touches a line outside it ([ADR 0020](docs/adr/0020-plugin-writes-its-claude-md-block.md)).
  To keep the old behaviour, where Claude proposes each change and you accept it, set
  `SAY_ONCE_CLAUDE_MD=off` in the environment Claude Code starts from.

It makes no network calls and no model calls. Secrets are scrubbed before anything is stored, and from
what it shows. More in [What it writes](docs/storage.md#what-it-writes-and-where),
[Network](docs/storage.md#network) and [Secrets](docs/secrets.md). (In the video: secrets at [2:20](https://youtu.be/5sRC911s6d0?t=140), no network at [2:22](https://youtu.be/5sRC911s6d0?t=142).)

## Limits

- A rule scoped to a wide folder such as `src` comes up on unrelated edits under it.
- A rule held until anything other than a branch, a date, a path, a pull request or a git tag is not
  ended by the plugin; it asks you once per session.
- A command rule that Claude always obeys never reaches a block, on purpose: a refused attempt is
  not a break.
- A rule worded as never, always or forbidden, with a folder to check, is a block from the moment it
  is saved: its first break is refused, "just this once" included, and only you lift it
  ([ADR 0022](docs/adr/0022-absolute-rules-block-the-first-break.md)). A command rule blocks on its
  first break only when its check names exactly the command forbidden; "never run kubectl in
  production" keeps two strikes ([ADR 0025](docs/adr/0025-first-break-blocks-only-a-precise-check.md),
  [ADR 0026](docs/adr/0026-hooks-remind-claude-saves.md)). `SAY_ONCE_HARD_RULES=off` keeps two
  strikes for every rule.

Keep only rules in `.say-once/`. All the limits are in [Known limits](docs/limits.md#known-limits).

## What's next

These are the known gaps, in the order a user would hit them first.

- On native Windows, say-once's own commands still prompt for permission in practice ([Known limits](docs/limits.md#known-limits)).
- After a refused command, Sonnet does not always run the command the lesson says ([Verified](docs/verified.md#blind-gradings)).
- A block lifted in disguise (a name built from pieces, encoded, or read from a file) is not caught ([Known limits](docs/limits.md#known-limits)).
- `.env` files in UTF-16 without a byte-order mark, and in UTF-32, are not read ([Known limits](docs/limits.md#known-limits)).

## Troubleshooting

**Without Python 3.9+:** hooks and `say-once` do nothing and exit 0, and Claude is told "say-once is
off" at session start. Install Python 3.9 or later, then start a new session. Every other case is in
[Troubleshooting](docs/limits.md#troubleshooting).

## More

[How it works](docs/how-it-works.md), [commands](docs/commands.md) and
[permission prompts](docs/permissions.md), [known limits and troubleshooting](docs/limits.md), [design
decisions, uninstall, how it is built](docs/design.md) and the [decision records](docs/adr/README.md).

## License

MIT, see [LICENSE](LICENSE).
