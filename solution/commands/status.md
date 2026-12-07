---
description: Show whether say-once works in this project: Python, folders, and how many rules
allowed-tools:
  - Bash("${CLAUDE_PLUGIN_ROOT}/bin/say-once" status *)
---

Run this with Bash and show the person its output exactly, inside a code block. Do not reword it, do not turn it into bullets, and do not add or drop a line. Only if the output reports a problem, add one short line after the block.

Command:

```
"${CLAUDE_PLUGIN_ROOT}/bin/say-once" status $ARGUMENTS
```
