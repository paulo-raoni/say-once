# W6: say what native Windows needs, in the user docs (branch `feat/win-native`)

Author: the planning and landing session, Opus 5.5, 2026-12-07. Executor: Sonnet. Docs only, no code.

## Why
W1-W5b made the plugin run on native Windows under Git Bash (Git for Windows). The user docs on the
branch still say "Native Windows: not yet ... with Git Bash it is not supported (it needs `fcntl`)",
which is no longer true there. This step makes them true for the branch, without claiming more than
was checked. The branch reaches main only after the Windows CI column is green and the owner's live
check passes (`plan/s8/windows/`), so the text must be right at that moment, and must not claim the
live check happened.

## Exactly what changes (worktree `/home/raoni/projects/say-once/.worktrees/win-native`)
1. `README.md`, the "Native Windows" paragraph (about line 38) and the line after it ("Built for
   macOS and Linux ..."): native Windows needs Git for Windows (its Git Bash runs the hooks, as
   Claude Code itself recommends) and Python 3.9 or later found as `py -3`, `python` or `python3`
   (the Microsoft Store stub is skipped). Without Git Bash: unchanged, every hook exits 0 and prints
   nothing, say-once is off (keep the ADR 0018 link). What was checked: the test suite on Windows in
   CI, through Git Bash. What was not: a live run inside Claude Code on Windows. WSL2 keeps working.
2. `README.md` known-limits line "Native Windows is not supported." and the "Not verified" sentence
   about line 124: the same facts, in one line each.
3. `docs/limits.md` and `docs/verified.md`: the matching entries. Read them first; change only the
   Windows lines and add what the step-1 facts require, including the Windows-only limits already
   decided on the branch (read `plan/status.md` "Decided while Paulo was away", lines starting W2 and
   W4, on the branch).
4. Any other user doc (`docs/*.md`, `solution/**/README*`, `solution/skills/**/SKILL.md`) that says
   native Windows is not supported or needs `fcntl`: `grep -rn -i "windows\|fcntl"` and fix each
   that the branch made untrue. Leave ADRs as they are (they record what was decided then).

Every claim must be checked against the branch's code (`solution/bin/say-once`,
`solution/lib/say_once/`) or CI (`.github/workflows/tests.yml`); write in the audit, for each
sentence you add, the file and line that makes it true. Facts that only the owner's live check can
confirm are written as not verified.

Not in this step: `plan/look.md` (the author adds the owner's live-check steps), code, tests.

## Gates
`./check` green; `python3 -B tests/run_parallel.py` green (docs tests check links and wording).

## Done
Commit `docs: say what native Windows needs` on `feat/win-native`; audit
`plan/s8/win-w6/audit.md` committed; clean tree; nothing pushed. Visible result: the README section
as rendered text, pasted (only that paragraph) into the audit.

---

## Revision 1 (author, after `critique.md`, verdict accept with changes; this section wins)

On hold until both of these are true: the owner has answered the three Windows questions in
`plan/waiting-for-paulo.md`, and a Windows CI run on the branch's final code commit is green. Reason
(critique finding 3): the docs must describe a branch whose Windows column passes, and two of the
Windows limits (redaction (b), mode 0600) depend on those answers. When it starts, apply every change
in `critique.md`: "the tests start the wrapper through Git Bash" (not "CI checks it through Git
Bash"); Claude Code using Git Bash cited from its docs; Python on the PATH that Git Bash sees;
`CLAUDE_CODE_GIT_BASH_PATH` in one line; W2 and W4 are not limits; the limits are whatever the owner
decided; `docs/storage.md` mode-0600 lines in scope; the gates replaced by the critique's grep, the
link and anchor check, and the per-sentence file:line table.
