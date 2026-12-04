---
name: say-once
description: Save, list and retire the project's agreed rules with the say-once CLI. Use when the person states a decision, preference, constraint or correction ("from now on", "we decided", "never", "always ... because"), or asks what was agreed, who said it, or why.
---

# say-once

`say-once` is on PATH in Bash. It is the only way to change `.say-once/`; never edit those files.

## Save a rule: `say-once add`

```
say-once add --text "<the rule, one sentence>" --why "<the reason given>" \
  --quote "<the person's own words, short>" --by person
```

- `--by person` when the person said it, `--by claude` when you propose it yourself.
- `--why`: the reason they gave. If they gave none, ask once; if they still give none, leave it out
  (it is saved as "not given").
- `--quote`: their words, cut short. It is the pointer to where the rule came from.
- Scope, only when the rule is about specific things: `--path <glob>`, `--command <literal prefix>`
  (e.g. `npm test`), `--keyword <word>`. No scope means always on.
- `--fails <command prefix>` for a command known not to work in this project.
- Time-limited rules: `--until-date YYYY-MM-DD` (run `date` first; never a relative word),
  `--until-branch <name>`, `--until-path-exists <path>`, `--until-path-absent <path>`,
  `--until-text "<condition>"`.
  A condition about a branch being merged ("until the redesign branch is merged") is saved with
  `--until-branch <name>`, never `--until-text`.
- `--anchor <path>` for a file the rule talks about.

**Never put a secret value in any argument.** Save where it lives instead: "the API token is in
`.env` as `API_TOKEN`". Anything that looks like a secret is stored as `[secret]`.

## After `add`

- If `add`, `tidy` or a say-once hint names an older rule (or a CLAUDE.md line) that the new one
  contradicts or repeats, settle it now: `say-once supersede <old id> --by <new id>` (it keeps the
  link), or re-add with `--supersedes <old id>`, or `forget` the old one. For a hand-written
  CLAUDE.md line, propose removing it. Then apply the printed block, so CLAUDE.md holds one line,
  not two.
- If it prints a **block** for CLAUDE.md, apply it with Edit (or Write when CLAUDE.md does not
  exist), replacing everything from `<!-- say-once:start -->` to `<!-- say-once:end -->`.
  The person sees and accepts that change. say-once never writes CLAUDE.md itself.

## Other commands

- `say-once list [--all]`: the rules, with who said each, when and why.
- `say-once forget <id> [--why "<reason>"]`: retire a rule; apply any block it prints.
- `say-once block`: the CLAUDE.md block as it should be now.
- `say-once tidy`: duplicates, contradictions and repeated CLAUDE.md lines to merge.

When asked what was agreed, answer from the rules in your context (and `say-once list`), naming who
said it, when and why.
