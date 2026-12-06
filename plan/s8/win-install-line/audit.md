# Audit: win-install-line

Executor model: Sonnet 5.5.

| Claim | Evidence |
|---|---|
| One bold line added in Install, just above the "Built for macOS and Linux" paragraph, with the three points | README.md, Install section |
| No contradicting sentence found | Line 446 ("Native Windows: not supported") and line 670 ("macOS or Linux") agree; left unchanged |
| Only README.md changed | git diff --stat |

## Landing review

Reviewer model: Opus 5.5 (fresh context, did not write the lane).

Verdict: **fix** (one phrase), then land.

- Accuracy: "the hooks would not start" is not what the docs say. Without Git Bash the hook command runs under PowerShell, which tries to run `bin/say-once`, a `#!/bin/sh` script, and the docs fact is that a PreToolUse hook that *fails* blocks the action. Replace "the hooks would not start" with "the hooks would fail" (or "PowerShell cannot run its hooks"). The rest of the line (not yet, use WSL2, never without Git Bash, every tool call blocked) matches the owner's three points and the docs facts.
- Placement: bold, its own paragraph, in `## Install`, directly above "Built for macOS and Linux". Visible. Fine.
- Contradictions: none. Line 17 ("Needs macOS or Linux"), line 448 ("Native Windows: not supported (it needs `fcntl`)") and line 672 ("macOS or Linux (it uses `fcntl`)") agree. Note: the audit cites lines 446 and 670; they are 448 and 672. Cosmetic.
- Reading note, not a defect: "never ... without Git Bash" could be read as "with Git Bash it works"; the line's first sentence ("not yet") and line 448 rule that out. It is the owner's wording, kept.
- `./check`: exit 0, "All good."

Revision 1: changed "the hooks would not start" to "the hooks would fail" in the new README line.
