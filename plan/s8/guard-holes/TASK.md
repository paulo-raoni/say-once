# S8 slice "guard-holes": four ways a secret still reaches CLAUDE.md through Bash

Read this file first; it is the only source of truth. Planner: Opus 5.5, on main after the
guard-unquote slice lands (read `git log`).

Source: the landing review of guard-unquote (`plan/s8/guard-unquote/audit.md`, finding 3). Author's
decision under the owner's standing rule (it makes the secret check stricter; recorded in
`plan/status.md`). Each hole is on main today and was on main before guard-unquote.

## The attack cases (write them as hook tests first, through the real PreToolUse hook, a fake secret
built at runtime; each must be seen allowed on main before the fix)
1. `cp -t . other.txt; cp secret.txt CLAUDE.md`: an earlier copy into `.` hides the later sources
   (the most serious one).
2. A backslash-newline between words: `cp secret.txt \`, newline, `CLAUDE.md`.
3. `$'...'` quoting: `cp $'secret.txt' CLAUDE.md`, and an escape inside it (`$'sec\x72et.txt'`).
4. An escaped operator inside a file name: `cp a\;b.txt CLAUDE.md` where `a;b.txt` holds the secret.

## Setup
Branch `fix/s8-guard-holes`, worktree `.worktrees/guard-holes`, from main. Audit
`plan/s8/guard-holes/audit.md`, committed, model recorded. Owns `solution/lib/say_once/guard.py`
(word splitting, `cp`/`mv` destination and source handling) and a new test file
`tests/test_s8_guard_holes.py`. Never `git stash`. Do not push.

## Change
Make each case refused, only stricter: every existing test unchanged; a refusal from any pass stands;
when a form cannot be read with confidence (for example `$'...'` with an escape the code does not
decode), refuse a write to an instruction file rather than allow it, and say so in the reason. Show
for each fix that the matching benign command (the same shape without a secret) is still allowed.
Time a 10 KB command before and after: no noticeable slowdown.

Mutation, prediction first: undo the fix for case 1.

## Gates
`python3 -B tests/run_parallel.py`, `SAY_ONCE_TEST_NO_GIT=1 python3 -B tests/run_parallel.py`,
`tests/run-py39`, `./check`. Conventional Commits, no attribution, clean tree. Aim for 3 hours;
if a case needs much more, do the others and write what it needs in the audit.

Also, from the guard-unquote re-review (`plan/s8/guard-unquote/audit.md`, "## Re-review"):
5. A test that holds the second alias form: `"A.md" > out; echo <token> > out2` with `A.md` a symlink
   to CLAUDE.md is refused; checking only the first form (`aliases()[:1]`) must fail it.
6. `bash -c '...'` / `sh -c '...'` holding a copy into CLAUDE.md, and a backslash-newline before a
   quoted or symlinked destination: refused.

---

## Revision 1 (author, after `plan/s8/guard-holes/critique.md`, verdict accept with changes; this section wins)

Title: six cases plus globs, not four. Read the critique in full at
`/home/raoni/projects/say-once/plan/s8/guard-holes/critique.md` (main checkout, read-only) and apply
every change it asks: the named function at fault per case (case 1 per-segment `targets` and
`dest_dirs` in `Bash.sources`, in all three orders the critique lists; case 2 `Parsed` and
backslash-newline; case 3 decode `$'...'` and `$"..."` exactly, no general fallback; case 4 the raw
gate in `bash_writes_instruction`/`_copied_secret`, including the quoted `cp 'a;b.txt' CLAUDE.md`;
case 6 `bash -c`, `sh -c` and `eval`, read as a further form whose refusal stands). The "refuse when
not read with confidence" clause is replaced by the critique's closed list. Author's decision on
globs: **case 7**, `cp secr*.txt CLAUDE.md` refused when a file the glob matches in the project holds
a secret, benign globs (`cp templates/rules/*.md .claude/rules/`) still allowed; add about one hour.
Also: the backstop read-only regression test; case 5's docstring; the mutation prediction written out;
POSIX-only marks for backslash and symlink tests. The decision is recorded in `plan/status.md` by the
author. Base: main after PR #96 merged (check `git log` for it; stop if it is not there). Aim for 4
hours; a halfway note in the audit.

---

## Revision 2: the fix round (author, after the landing review in the audit; this section wins)

Read "## Landing review" in `plan/s8/guard-holes/audit.md`. Fix:
1. Case 3: decode `$'...'` exactly for characters above 0x7F (`\u`/`\U` as the character, `\x` and
   octal as bytes through `os.fsdecode`), in sources and destinations, and drop the "above 0x7F is
   refused" rule. Anything still not decodable (`\c`) in a destination word refuses the write to an
   instruction file; in a source word as now. Tests: `cp secret.txt $'é.md'` with `é.md` a symlink to
   CLAUDE.md refused; `cp $'café.txt' CLAUDE.md` with a clean file allowed; the audit's wrong sentence
   about it corrected.
2. Case 6: `bash -c -- '...'` and `sh -c -- '...'`: skip the `--`. Test refused.
3. Timing: expand each distinct glob once per command; record the 1100-word, 300-file case before and
   after.
Finding 4 (`test_b1_glob_forms`) stays as it is: it pins the backstop's own check, and changing it is
not this slice's. The remaining holes go to `plan/status.md` (author). Add "## Fix round" to the
audit. One fix round: commit, clean tree, gates as before.
