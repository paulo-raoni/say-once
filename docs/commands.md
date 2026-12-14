# Commands

Back to the [README](../README.md).

| Command | What it does |
|---|---|
| `say-once add` | Save a rule, with `--text`, `--quote`, `--by`, and optional `--why`, scope, `--fails`, `--until-*`, `--anchor`, `--supersedes`, `--forbid`, `--said-by` |
| `say-once list [--all]` | List the rules; `--all` adds retired, expired, stale and superseded ones |
| `say-once why <id> <reason>` | Set the reason of a saved rule; nothing else changes |
| `say-once forget <id> [--why]` | Retire a rule; a rule that already ended is left as it is |
| `say-once dismiss` | What the person said this session is not a rule: the words say-once kept are not saved when a later session starts |
| `say-once supersede <old> --by <new>` | Mark a rule as replaced, and print the CLAUDE.md block |
| `say-once strike <id> --path G [--forbid C] \| --command P [--why]` | Record that a rule was broken; the second strike makes it a block |
| `say-once unblock <id> [--why]` | Lift a block; only the person asks for this |
| `say-once block` | Print the CLAUDE.md block as it should be now |
| `say-once check` | List each file and line that breaks a rule saved with `--forbid`; exit 1 when any does |
| `say-once tidy` | Report duplicates, contradictions and repeated CLAUDE.md lines |
| `say-once status` | Show the Python, project root, rules folder and rule counts, with a "Hooks ran this session" line; read-only |
| `/say-once:status` | Slash command: the same screen |
| `/say-once:rules [--all]` | Slash command: list the rules, with who, when and why |
| `/say-once:forget <id> [--why "..."]` | Slash command: retire a rule |
| `/say-once:unblock <id> [reason]` | Slash command: lift a block |

`say-once` is on `PATH` in Claude's Bash tool while the plugin is on; `--help` shows every option.
`forget` and `unblock` as slash commands are yours alone: Claude cannot invoke them on its own.
