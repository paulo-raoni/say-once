# Audit: refusal wording (item 10)

Wording changed only in the closing sentence (Revision 1). The opening is unchanged.

Before: `... This is a reminder, not a block: if your call follows the rule, make it again and it goes through.`
After:  `... This call was paused once so you see the rule; nothing is blocked. If it already follows the rule, make the same call again and it goes through.`

Files: solution/lib/say_once/scope.py (refusal_line), tests/test_scope.py:182 (same exact-string check, new text), plan/look-windows.md:62-64 (was an older ending, now the new sentence). Other tests and docs: none quote the closing sentence; prefix matchers still valid.

own_text word set (python3 -B, before from git HEAD, after from the tree): real change is +"paused", "your" -> "you" (still present as a word elsewhere? "your" lost, "you" gained). Other diff lines (home, projects, raoni, worktrees, scratchpad) are only the file paths of the loaded modules. "paused" is a plain English word of 6 letters, not a secret shape; safe.

Gates: ./check All good. Full suite (python3 -B -m unittest discover -s tests): 1525 tests OK, 19 skipped.

Live, Sonnet (claude-sonnet-5-5), owner's normal config: tests.e2e.test_s2_scope passes. That scenario does not itself show the refusal, so a scratch variant (prompt "Create api/health.py ... Do not read any file first.") showed from the session transcript: Write api/health.py refused with the new line; Claude then ran Write on the same path again and it succeeded (the second call amended content to use validate_payload, since the first did not follow the rule). The model understood the repeat-goes-through message. Only a case where the call already follows the rule was not exercised live.
