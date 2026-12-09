# Can a plugin approve its own command: findings

**Their words:** none since the last entry.

**What I did:** An Opus helper agent answered from the docs and from `claude plugin validate`, with no sign-in. It says a plugin cannot ship a standing allow rule. A skill's `allowed-tools: Bash(say-once *)` is documented and pre-approves the command for the turn that skill runs in. A PreToolUse hook can also return allow, but that is a self-approval the person never sees as a rule. It also found that three of the plugin's commands grant any Bash command for their turn. I wrote both questions into plan/waiting-for-paulo.md and changed nothing, as the owner asked.

**Files changed:** plan/waiting-for-paulo.md; plan/s8/permission-check.md (written by the agent). Both are uncommitted on the main checkout.

**Where it stands:** waiting for the owner on the two questions. The hook speed fix executor is still running.
