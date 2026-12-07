# learn-compound: a failed compound command is learned from its failing part (main)

Author: the planning and landing session, Opus 5.5, 2026-12-07. Executor: Sonnet. Source: blind
grading 3, triaged in `/home/raoni/projects/say-once/plan/s8/grading-3-triage.md` (read-only; read "Slice A" and the finding it cites).
Branch `fix/s8-learn-compound`, worktree `.worktrees/learn-compound`, from main.

What: in `solution/lib/say_once/failures.py`, when a Bash call fails, the lesson nudge is based on
the segment that failed (for `ls app; python3 app/cli.py hello` the python call), not the first
segment. Exactly as the triage's Slice A describes, nothing beyond it. Keep every existing behaviour
for single commands; read-only segments before the failing one never produce a nudge of their own.
Exit (visible result): a PostToolUseFailure hook payload for `ls app; python3 app/cli.py hello Ana`
with the ImportError gets the nudge naming the python command; the output pasted in the audit.
Tests: that payload and two more compound shapes (`cd x && cmd`, `a || b` where b fails), each
watched failing on main; existing failures tests unchanged. Mutation with prediction first, revert,
prove nothing remains. Gates: `python3 -B tests/run_parallel.py`, `./check`. Commit
`fix(learn): learn from the failing part of a compound command`; audit
`plan/s8/learn-compound/audit.md` committed; clean tree; no push. Scratch only in
`/tmp/claude-1000/s/210135349012/scratchpad/learn-compound/`.

---

## Revision 1 (author, after `/home/raoni/projects/say-once/plan/s8/grading-3-critique.md`, "learn-compound": accept with changes; this section wins)

Apply every learn-compound finding in the critique. Above all: the fallback (the one segment that is
neither a skip word nor read-only) runs only when the error names no segment and no error line starts
with a read-only or skip segment's own word followed by a colon (`ls:`, `cat:`, `bash: line 1: cd:`);
test `ls nope && npm run build` with an `ls:` error gets no "npm run build failed" nudge. Replace the
`cd x && cmd` test (main already handles it) with shapes that fail on main, as the critique lists. Add
`pwd` to the read-only list (`pwd && python3 ...` nudges about python, not pwd).
