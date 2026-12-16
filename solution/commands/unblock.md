---
description: Lift a say-once block on a rule; only the person can (see /say-once:rules for ids)
argument-hint: <rule id> [the reason]
disable-model-invocation: true
allowed-tools:
  - Bash("${CLAUDE_PLUGIN_ROOT}/bin/say-once" unblock *)
  - Bash("${CLAUDE_PLUGIN_ROOT}/bin/say-once" list *)
---

The person is lifting the block on a say-once rule. Their words: $ARGUMENTS

The first word above is the rule id; the rest, if any, is their reason. Run with Bash:

```
"${CLAUDE_PLUGIN_ROOT}/bin/say-once" unblock <id> --why "<the person's reason>"
```

Leave `--why` out if they gave no reason. If no id was given, run
`"${CLAUDE_PLUGIN_ROOT}/bin/say-once" list` first and ask which rule to unblock. If the output
asks you to apply a printed CLAUDE.md block, apply it with Edit to the project's own CLAUDE.md.
