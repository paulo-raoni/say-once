---
name: say-once
description: Save, list and retire the project's agreed rules with the say-once CLI. Use when the person states a decision, preference, constraint or correction ("from now on", "we decided", "never ...", "always ..."), or asks what was agreed, who said it, or why.
allowed-tools:
  - Bash("${CLAUDE_PLUGIN_ROOT}/bin/say-once" add *)
  - Bash("${CLAUDE_PLUGIN_ROOT}/bin/say-once" list *)
  - Bash("${CLAUDE_PLUGIN_ROOT}/bin/say-once" why *)
  - Bash("${CLAUDE_PLUGIN_ROOT}/bin/say-once" strike *)
  - Bash("${CLAUDE_PLUGIN_ROOT}/bin/say-once" check *)
  - Bash("${CLAUDE_PLUGIN_ROOT}/bin/say-once" tidy *)
  - Bash("${CLAUDE_PLUGIN_ROOT}/bin/say-once" block *)
---

# say-once

`say-once` is the plugin's command. Always run it by its full path, as written below: `"${CLAUDE_PLUGIN_ROOT}/bin/say-once"`, never the bare name. It is the only way to change `.say-once/`; never edit those files.

## Save a rule: `"${CLAUDE_PLUGIN_ROOT}/bin/say-once" add`

```
"${CLAUDE_PLUGIN_ROOT}/bin/say-once" add --text "<the rule, one sentence>" --why "<the reason given>" \
  --quote "<the person's own words, short>" --by person
```

- `--by person` when the person said it, `--by claude` when you propose it yourself.
- `--said-by <name>` (with `--by person`) when someone other than the person typing decided it
  ("Marta decided we freeze releases": `--said-by Marta`); the rule is then credited to Marta.
- `--why`: the reason they gave. If no reason was given, save it now without --why, then ask the
  person why, once; when they answer, run `"${CLAUDE_PLUGIN_ROOT}/bin/say-once" why <id> "<reason>"`. Never end a turn asking
  why without saving. (Left out, the reason is stored as "not given".)
- `--quote`: their words, cut short. It is the pointer to where the rule came from.
- Scope, only when the rule matters in one folder or for one command alone: `--path '<glob>'` (quote it so the shell does not expand it),
  `--command <literal prefix>` (e.g. `npm test`), `--keyword <word>`. No scope means always on.
  A project-wide convention is saved without scope, even when it names a command: the package
  manager ("we use pnpm"), the language, formatting, how tests run, and data conventions (time
  zones such as UTC, units, money in cents, naming). A `--keyword` brings the rule back only when
  that exact word is in the person's message, so a convention gets no keyword.
- `--forbid "<the code>"`, with the `--path`, when the rule bans a piece of code inside a folder
  ("never use `console.log` in packages/api"): only a write that adds that code is refused later.
  A plain ban with no literal piece of code ("never use floats") gets none.
- `--fails <command prefix>` for a command known not to work in this project.
- Time-limited rules: `--until-date YYYY-MM-DD` (run `date` first; never a relative word),
  `--until-branch <name>`, `--until-path-exists <path>`, `--until-path-absent <path>`,
  `--until-text "<condition>"`.
  A merge condition that names a local branch ("until the redesign branch is merged") is saved with
  `--until-branch <name>`. A PR number ("until PR #42 is merged") or anything else goes to
  `--until-text "<condition>"`. Never stop to ask for a branch name.
- `--anchor <path>` for a file the rule talks about.

**Never put a secret value in any argument.** Save where it lives instead: "the API token is in
`.env` as `API_TOKEN`". Anything that looks like a secret is stored as `[secret]`.

## After `add`

- Every CLAUDE.md that say-once names is the project's own, at the project root (next to
  `.say-once/`). Never write `~/.claude/CLAUDE.md` or any file above the project.
- If `add`, `tidy` or a say-once hint names an older rule (or a CLAUDE.md line) that the new one
  contradicts or repeats, settle it now: `"${CLAUDE_PLUGIN_ROOT}/bin/say-once" supersede <old id> --by <new id>` (it keeps the
  link), or re-add with `--supersedes <old id>`, or `forget` the old one. A hand-written line in the
  project's own CLAUDE.md that the new rule contradicts is replaced in the same turn, not kept beside it;
  a line in any other CLAUDE.md is never edited: tell the person which file and line. say-once
  rewrites its own block, so CLAUDE.md holds one line, not two.
- When `supersede` or `add --supersedes` retires a rule, tell the person in the same reply which rule it
  replaced: its text and its id.
- say-once writes its own **block** in the project's CLAUDE.md, between `<!-- say-once:start -->` and
  `<!-- say-once:end -->`, whenever the unscoped rules change: when the output says it wrote the block,
  there is nothing to apply, and never edit those lines by hand. Only when the output asks you to
  apply a printed block (the person turned the write off with `SAY_ONCE_CLAUDE_MD=off`), apply it
  with Edit to the project's CLAUDE.md (or Write when it does not exist), replacing everything from
  the start marker to the end marker, so the person sees and accepts that change.

## Other commands

- `"${CLAUDE_PLUGIN_ROOT}/bin/say-once" list [--all]`: the rules, with who said each, when and why.
- `"${CLAUDE_PLUGIN_ROOT}/bin/say-once" why <id> "<reason>"`: add the reason a person gave after the rule was saved. It keeps
  the rule's scope and its text; use it instead of a re-add.
- `"${CLAUDE_PLUGIN_ROOT}/bin/say-once" forget <id> [--why "<reason>"]`: retire a rule; apply any block it prints.
- `"${CLAUDE_PLUGIN_ROOT}/bin/say-once" block`: the CLAUDE.md block as it should be now.
- `"${CLAUDE_PLUGIN_ROOT}/bin/say-once" dismiss`: what the person said this session is not a rule. say-once keeps the
  words of a prompt that states a rule; if no rule is saved and nothing is dismissed, it saves them as the
  person's rule at a session start after this session has ended. Words that may hold a credential
  are never kept: save that rule yourself, without the value, after asking the person.
- `"${CLAUDE_PLUGIN_ROOT}/bin/say-once" strike <id> --path '<glob>' [--forbid <code>] | --command <prefix>`: a rule was broken
  again. A person's "you did it again" or "it keeps getting broken" is a strike on the existing
  rule, once per reported break, up to two. Never add a second rule or a CLAUDE.md line for it.
  say-once counts a break it sees on its own; strike a complaint only for breaks it did not count.
  A rule that forbids changing a path ("never edit generated/", "leave x alone") gets its check
  from `add`; one that forbids a command gets it when the break is first counted.
  A line in the project's CLAUDE.md, CLAUDE.local.md or `.claude/rules/*.md` that forbids a
  backticked command or path is already enforced as a rule with a `w-` id: never save it again,
  never strike it, never edit its line; only the person changes the line or lifts its block.
- `"${CLAUDE_PLUGIN_ROOT}/bin/say-once" tidy`: duplicates, contradictions and repeated CLAUDE.md lines to merge.

When asked what was agreed, answer from the rules in your context (and `"${CLAUDE_PLUGIN_ROOT}/bin/say-once" list`), naming who
said it, when and why.
