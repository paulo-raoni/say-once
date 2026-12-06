---
description: List the rules say-once keeps for this project, with who said each and why
allowed-tools:
  - Bash("${CLAUDE_PLUGIN_ROOT}/bin/say-once" list *)
---

Run this with Bash and show the person the result as a short list (rule, why, who, when):

```
"${CLAUDE_PLUGIN_ROOT}/bin/say-once" list $ARGUMENTS
```

Pass `--all` to include retired and superseded rules.
