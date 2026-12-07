# S8 slice "guard-unquote": the secret check reads a quoted word the way the shell does

Read this file first; it is the only source of truth. Planner: Opus 5.5, on main.

Source: W5's landing review on `feat/win-native` (`plan/s8/win-w5/audit.md`, finding 3). Author's
decision under the owner's standing rule (it makes a secret check stricter; recorded in
`plan/status.md`).

Why: `guard.unquote(word)` (guard.py:871-873) removes every quote and every backslash. The shell
does not: inside single quotes a backslash is literal; inside double quotes it escapes only `$`,
backquote, `"`, `\` and a newline; outside quotes it escapes the next character. So a quoted word
holding a backslash names a different file to say-once than to the shell. On Windows,
`cp 'C:\Users\me\outside.txt' CLAUDE.md` names a file that does not exist, and the secret check
before the command misses what is copied into CLAUDE.md. On POSIX the same holds for a file name
with a backslash in it. Callers: guard.py (lines 949, 959, 1016, 1019, 1120, 1128) and backstop.py
(616, 620).

## Setup
Branch `fix/s8-guard-unquote`, worktree `.worktrees/guard-unquote`, from main. Audit
`plan/s8/guard-unquote/audit.md`, committed, model recorded. Owns `unquote` in
`solution/lib/say_once/guard.py` only, and a new test file. Not backstop.py (it calls the same
function). Not `feat/win-native` (it merges main later). Never `git stash`. Do not push.

## Attack cases first (write them as tests before the fix, watched failing where they should)
1. `'a\b'` gives `a\b`; `"a\b"` gives `a\b`; `a\b` (unquoted) gives `ab`; `"a\"b"` gives `a"b`;
   `"a\\b"` gives `a\b`; `'it'"'"'s'` gives `it's`; `a'b c'd` (one word) gives `ab cd`.
2. Through the real PreToolUse hook on POSIX: a file whose name holds a backslash, holding a fake
   secret built at runtime, copied into CLAUDE.md with the name in single quotes: refused (today:
   missed). The same with double quotes. Unquoted and escaped (`a\\b` in the command): refused.
3. Every existing guard and backstop test stays green unchanged.
4. A word the shell would not accept (an unclosed quote) falls back to today's behaviour (strip all
   quotes and backslashes), so nothing that is checked today stops being checked.

## Change
`unquote` follows the shell's quoting rules above, Python 3.9 stdlib, no `shlex` change of
behaviour elsewhere.

Mutation, prediction first: make `unquote` strip backslashes inside single quotes again.

## Gates
`python3 -B tests/run_parallel.py`, `SAY_ONCE_TEST_NO_GIT=1`, `tests/run-py39`, `./check`.
Conventional Commits (`fix:`), no attribution, clean tree. Aim for 1.5 hours.

---

## Revision 1 (author, after `plan/s8/guard-unquote/critique.md`, verdict accept with changes; this section wins)

Read the critique in full at `/home/raoni/projects/say-once/plan/s8/guard-unquote/critique.md` (main
checkout, read-only) and apply every change it asks, including the smaller wording ones: the
fallback also covers a word ending in a lone backslash; all three forms of case 2 are expected to
fail today; the `cp "it's.txt" CLAUDE.md` hook case; the "stricter only" regression tests (`\cp`
still `cp`, `> '/dev/null'` still read-only, `> "\/dev/null"` not read-only); no `shlex`;
backslash-newline; the W5 audit lives on `feat/win-native` only. New test file:
`tests/test_s8_guard_unquote.py`. Full gate commands: `python3 -B tests/run_parallel.py`,
`SAY_ONCE_TEST_NO_GIT=1 python3 -B tests/run_parallel.py`, `tests/run-py39`, `./check`.

**Part 2, the four misses the critique found (author's decision: same class, secret handling, in
this slice).** After part 1 is committed, as its own commit: `cp a\ b.txt CLAUDE.md`,
`cp it\'s.txt CLAUDE.md`, `c\p ab.txt CLAUDE.md`, `cp ab.txt CLAUDE.m\d`, each with a fake secret
built at runtime, through the real PreToolUse hook: refused. Owns, for part 2, the word splitting and
command-name matching in `guard.py` as far as these need; every existing test unchanged; only
stricter. If part 2 needs more than about 2 hours, stop after part 1, write in the audit what part 2
needs, and say so. Mutation for part 2, prediction first: undo the escaped-space handling.

---

## Revision 2: the fix round (author, after the landing review in the audit; this section wins)

Read "## Landing review" in `plan/s8/guard-unquote/audit.md`. Fix finding 1: `Bash.alias` (or
wherever the edits are applied) never applies two edits that overlap; when they would, keep the
original text of that span and run each edit's check separately, so a refusal from either stands.
Hook tests that must be refused: `CL"AUDE".md;cp secret.txt CLAUDE.md` and
`C''L''A''U''D''E.md; cp secret.txt CLAUDE.md` (fake secret built at runtime), watched allowed on
this branch before the fix and refused on main. Finding 3's holes are not in this slice (a follow-up
slice). Add "## Fix round" to the audit. One fix round: commit, clean tree, gates as before.
