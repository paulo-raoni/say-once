---
description: Retire a say-once rule by id (see /say-once:rules for ids)
argument-hint: <rule id> [--why "reason"]
disable-model-invocation: true
allowed-tools:
  - Bash("${CLAUDE_PLUGIN_ROOT}/bin/say-once" forget *)
  - Bash("${CLAUDE_PLUGIN_ROOT}/bin/say-once" list *)
---

Retire the rule with Bash:

```
"${CLAUDE_PLUGIN_ROOT}/bin/say-once" forget $ARGUMENTS
```

If no id was given, run `"${CLAUDE_PLUGIN_ROOT}/bin/say-once" list` first and ask which rule to
retire. say-once updates its block in the project's own CLAUDE.md itself; only if the output asks you to apply a printed block, apply it with Edit to the project's own CLAUDE.md, so the person can accept it.
