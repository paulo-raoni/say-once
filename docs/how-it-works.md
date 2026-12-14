# How say-once works

How a rule lives, and what each of the six jobs does. Back to the [README](../README.md).

Most of what say-once prints goes to Claude, not to you: hints, refusals and recalled rules arrive as
context or as a tool refusal. You see Claude acting on them.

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
    saved -->|"an anchor path is gone from the default branch"| stale["Stale"]
    stale -->|"the path is back"| saved
    saved -->|"forget"| retired["Retired"]
    saved -->|"supersede, or add --supersedes"| superseded["Superseded"]
```

A line you already wrote in CLAUDE.md, such as "Never edit `generated/`", takes the same path from
"Brought back" onward, with no `say-once add`; changing or removing the line ends it.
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
PostToolUseFailure and Stop. The hooks never save a rule themselves: when a prompt states a rule,
the prompt hook reminds Claude to save it, and the Stop hook asks once more if nothing was saved
([ADR 0026](adr/0026-hooks-remind-claude-saves.md)). The skill
`solution/skills/say-once/SKILL.md` tells Claude how to turn what you say into a rule.

### 1. Remember: who, when and why

- **You:** "From now on we use pnpm. The lockfile is shared."
- **Plugin:** UserPromptSubmit spots the decision and reminds Claude to save it. Claude runs
  `say-once add --text ... --why ... --quote ... --by person`. Stop asks once if nothing was saved.
  SessionStart shows Claude the project-wide rules that are not already in CLAUDE.md. Scoped rules
  come up only where they apply (job 2); SessionStart also lists up to 10 keyword-only rules, one
  short line each (text and keywords), newest first, so a project-wide decision saved with only
  keywords still reaches a new session.
- **No reason given:** Claude saves the rule at once with the reason stored as "not given", then asks
  you why, once. When you answer, it runs `say-once why <id> "<reason>"`, which changes only the
  reason.
- **You see:** a saved rule id, a line "anchored to `...`" when the text names existing files (see
  the [anchor limits](limits.md#known-limits)), and a CLAUDE.md change to accept. Ask "what did we agree?" or
  run `/say-once:rules`: each rule comes with who said it, when and why. The rule is a file such as
  `.say-once/rules/r20261207-b47703.json`. If the rule is project-wide, accept the CLAUDE.md change
  Claude proposes; a scoped rule stays out of CLAUDE.md.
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
  away (`2>/dev/null`) still counts as a read. The session that saved a rule counts as already
  told, so its first write is not refused; another session is refused once. A prompt that holds a
  rule's keyword also brings the rule up. Each rule appears once per session.
- **A rule's own command:** when a rule scoped to a command says to use a longer form (a rule on
  `npm run lint` that says to use `npm run lint -- --fix=false`), that longer command runs on its
  first use, with the rule shown as context. A command that a rule plainly recommends also goes
  through on its first use: the rule's whole text is "use `cmd`" (or run, prefer, always use,
  always run; "use them with `cmd`" too), optionally followed by one alternative after ", not", "
  not", " instead of" or " rather than", or written "instead of <alt>, use `cmd`". Any other
  wording of a rule that names its own exact command is still refused once.
- **You see:** rules only where they matter, not a long list in every session.

### 3. End it when its condition is met

- **You:** "Until the redesign branch is merged, keep the old layout." Claude saves it with
  `--until-branch redesign`. `--until-date 2026-12-31` works the same way.
  A text condition that names a git tag, such as "until v2.3.0 is tagged", ends the rule once that
  tag exists in the local repository (see the limits under [Known limits](limits.md#known-limits)).
  A branch rule ends when the branch is merged into the default branch, by a merge commit or a
  fast-forward, or when a branch that had commits of its own is deleted locally and on origin; a squash or rebase merge alone does not end it while the branch still exists.
- **Plugin:** SessionStart, and UserPromptSubmit when git HEAD moved, check each rule's condition.
  A rule that has ended is marked `expired` and stops coming back. A rule whose `anchors` path is
  gone from the default branch is marked `stale`, unless the path is ignored by git or the rule is
  enforced. Either way, Claude is asked once whether to update or retire it. A rule saved without `--anchor` anchors up to 3 existing files its text
  names (see "Anchors" under [the limits](limits.md#known-limits)). SessionStart also reads your hand-written CLAUDE.md and tells Claude to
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
  sentence that is not a question and has no word such as "not",
  "never", "yet", "will", "should", "may" or "revert" and no merge put behind "when", "if", "once",
  "until" or "before".
- **You see:** one line saying which rule ended and why, and a block change for CLAUDE.md.
  `say-once forget` on a rule that already ended changes nothing and says so, so the recorded reason
  of the end stays.

### 4. Learn from failures

- **You:** nothing. Claude runs `npm run lint` and the script does not exist.
- **Plugin:** PostToolUseFailure and PostToolUse notice a command that cannot run here, and ask
  Claude to save what works with `say-once add --fails "npm run lint"`. A failing test run
  that is piped to `tail` or similar still exits 0; its test-runner result is not read as a
  failure, only a cannot-run marker in the output (such as "Missing script") is. In a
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
  Claude then runs `say-once strike <id>`. The second strike turns the rule into a `block` (the first,
  for a rule worded as never, always, forbidden or must not; such a rule with a path check is a block as
  soon as it is saved, so its first break is refused: [ADR 0022](adr/0022-absolute-rules-block-the-first-break.md); a command rule blocks on its first break only when its check is the exact command the text forbids, `kubectl apply` and never the bare `kubectl`: [ADR 0025](adr/0025-first-break-blocks-only-a-precise-check.md)). PreToolUse then
  refuses every matching call. It also refuses Claude's own attempts to lift the block, unless your
  prompt asked for it. A rule about a command gets its check when the break is first counted.
- **You see:** a refusal naming the rule. Only you lift it: `/say-once:unblock <id> <reason>`.
- **For a rule about code in a folder:** if the rule was saved with `--forbid "<code>"` (or
  struck with it), the block refuses only a write that adds that code there, not every write in
  the folder. See [Extensions](storage.md#extensions).
- **To see it:** ask Claude to save "never edit `generated/`" with `--path 'generated/**'`, then
  ask it to edit a file there. say-once shows Claude the rule, or refuses the first write once, and
  Claude usually declines. If an edit goes ahead after the rule was shown, it counts as a strike
  without a complaint; you can also say "you did it again" (or ask Claude to run
  `say-once strike <id> --path 'generated/**'`). After the second strike every such edit is refused
  until you run `/say-once:unblock <id>`.
- **When a written rule is blocked:** a Bash write to CLAUDE.md is refused, because it could drop or
  change the blocked line; an Edit that keeps the line goes through.
