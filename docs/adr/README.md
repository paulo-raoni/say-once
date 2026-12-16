# Architecture decision records

The decisions behind say-once, one per file, in the short form: Status, Context, Decision,
Alternatives considered, Consequences, and where it was originally decided. They record decisions
already taken in `plan/` (the design, its critiques, the slices and their reviews); nothing is
decided here. Where today's code differs from a record, the ADR says so under Consequences.

"The owner" is the person who set the goal and records decisions; "the author" is the planning
and landing session, which decided some forks while the owner was away (each ADR says which).

| ADR | Status | Decision |
|---|---|---|
| [0001](0001-no-model-or-network-calls.md) | Accepted, 2026-12-04 | No model calls and no network calls: Claude in the session does the language work. |
| [0002](0002-python-stdlib-runtime.md) | Accepted, 2026-12-04 | Python 3.9 standard library, no dependencies, over Node, bash or perl. |
| [0003](0003-one-json-file-per-rule-committed.md) | Accepted, 2026-12-04 | One JSON file per rule in `.say-once/rules/`, committed in the project. |
| [0004](0004-hooks-notice-claude-writes.md) | Accepted, 2026-12-04; amended by 0021, restored 2026-12-14 by 0026 | Hooks notice, Claude writes, through one guarded and scrubbed write path. |
| [0005](0005-secret-policy.md) | Accepted, 2026-12-04 | Exact `.env` values, known token shapes and random-looking strings are guaranteed; prose is best effort. |
| [0006](0006-env-value-rules.md) | Accepted, 2026-12-04 | Which `.env` values are redacted, and which harmless values are kept. |
| [0007](0007-commit-hashes-redacted-unless-confirmed.md) | Accepted, 2026-12-05 | Commit hashes stay redacted unless git confirms a commit in this repo (not built yet). |
| [0008](0008-failures-keep-signature-only.md) | Accepted, 2026-12-04 | A failed command keeps only its scrubbed signature, never its output. |
| [0009](0009-refuse-once.md) | Accepted, 2026-12-04; amended 2026-12-05 | Refuse once, narrowly, with the rule and its why. |
| [0010](0010-two-strikes-become-a-block.md) | Accepted, 2026-12-04; extended 2026-12-05; amended 2026-12-14 by 0022 | Remind first; two strikes make a block that only the person lifts. |
| [0011](0011-stop-backstop-once-per-turn.md) | Accepted, 2026-12-04 | The Stop backstop blocks at most once per turn, only on a strong cue. |
| [0012](0012-plugin-never-rewrites-claude-md.md) | Superseded 2026-12-14 by 0020 | The plugin never rewrites CLAUDE.md itself; Claude applies, the person accepts. |
| [0013](0013-scoped-rules-only-in-say-once.md) | Accepted, 2026-12-04 | Scoped rules live only in `.say-once/`, never as `.claude/rules` files. |
| [0014](0014-allow-list-guard.md) | Accepted, 2026-12-05 | Guard the store with allow-lists, not deny patterns: the hardening lesson. |
| [0015](0015-one-fix-round.md) | Accepted, 2026-12-04; extended 2026-12-05 | One fix round per slice; edge cases go to `plan/hardening.md`. |
| [0016](0016-plan-committed.md) | Accepted, 2026-12-04 | `plan/` is committed, task and audit files included. |
| [0017](0017-merge-commits-only.md) | Accepted, 2026-12-04 | Each slice lands by its own pull request with a merge commit; never squash, rebase or force-push. |
| [0018](0018-hooks-polyglot-line.md) | Accepted, 2026-12-06 | Every hook command is one line read by both sh and PowerShell, so a missing Git Bash on Windows cannot block a tool call. |
| [0019](0019-one-python-launch-per-call.md) | Accepted, 2026-12-07 | The wrapper starts Python once per call; a too-old Python hands back to the wrapper, and a crashing one is no longer skipped. |
| [0020](0020-plugin-writes-its-claude-md-block.md) | Accepted, 2026-12-14; amended 2026-12-14 by 0024 | The plugin writes its own managed block in the project's CLAUDE.md, in place; `SAY_ONCE_CLAUDE_MD=off` keeps 0012. |
| [0021](0021-hooks-capture-unsaved-rules.md) | Superseded 2026-12-14 by 0026 | The prompt hook keeps a stated rule's words, who and when; the next SessionStart saves it if Claude did not. |
| [0022](0022-absolute-rules-block-the-first-break.md) | Accepted, 2026-12-14; amended 2026-12-14 by 0025 | A rule worded as never/always/forbidden with a check is a block from its save; softer rules keep two strikes. |
| [0023](0023-captures-are-screened-and-settled.md) | Superseded 2026-12-14 by 0026 | A capture is saved only when it is safe, settled and a rule: a possible credential is never kept. |
| [0024](0024-claude-md-markers-on-their-own-line.md) | Accepted, 2026-12-14; amended 2026-12-14 by 0026 | The CLAUDE.md block is written only between markers on their own lines; a malformed block leaves the file untouched. |
| [0025](0025-first-break-blocks-only-a-precise-check.md) | Accepted, 2026-12-14; amended 2026-12-14 by 0026 | `add` gives a command rule no check; an absolute blocks on its first break only through a check that names exactly what it forbids. |
| [0026](0026-hooks-remind-claude-saves.md) | Accepted, 2026-12-14 | The hooks only remind; Claude decides what to save. No auto-capture, no promotion, no `dismiss`. |
