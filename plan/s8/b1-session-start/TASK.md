# Task: a decision about the whole project comes back in a new session (item 9)

Branch `feat/s8-b1-session-start`, worktree `.worktrees/b1-session-start`, from main. Executor:
Sonnet. The owner is told what changes before merging. It merges only with ./check, CI and the
live suite green by Tuesday 21:00 UTC; otherwise it stays out.

## Why (live, 2026-12-08, plan/s8/addendum-2/checks.md check 4)

Blind-grading B1:
- Sonnet saved the project-wide decision unscoped. It reached CLAUDE.md and came back.
- Opus saved it with only keywords (`timestamp`, `created_at`). Nothing reached CLAUDE.md, no hook
  matched the next session's prompt, and it came back only because Opus ran `say-once list` on its
  own.
Today SessionStart lists unscoped rules missing from the CLAUDE.md block. It never lists scoped
ones, keyword rules included (test_hooks.py `test_scoped_rules_not_recalled_here`).

## The change (the critique checks it, and may propose a smaller one)

At SessionStart, after the unscoped list, list each active keyword-only rule (no path or command
scope) as one short line: its text and its keywords, under a heading such as "Rules that apply
when these topics come up".
- Keep it bounded: at most 10 lines, newest first, then "and N more: say-once list".
- Path and command rules stay out, as today.
- Scrub the output, as every other output is.
- Update `test_scoped_rules_not_recalled_here` only if it covers keyword rules. That test's intent
  changes for keyword rules by the owner's decision (item 9), so the change is not a weakened
  assertion. Say so in the audit, and keep its path and command assertions.
- Compaction: SessionStart(compact) prints the same list.
- Check any word-tuple or own_text constraint before adding message words: secrets.own_text must
  not grow. Read how other messages are built.

## Gates

- Tests: a keyword rule appears at SessionStart; path and command rules do not; the cap and the
  "and N more" line; scrubbing.
- `./check` and the full suite (`free -m` first). One mutation with the prediction written first.
- One live re-run of B1 on Opus (the e2e harness's way, the owner's normal config, never
  CLAUDE_CONFIG_DIR): does the new session now get the rule without running `say-once list`?
- docs/how-it-works.md: one line.
- One commit, `feat: keyword rules are listed at session start`. No attribution, no push, no
  stash, no worklog entries. Never edit or delete TASK.md.
- Audit: plan/s8/b1-session-start/audit.md.

## Revision 1 (author, from plan/s8/auto-allow/critique.md, item 9 "accept with changes"; this section wins)

Follow the critique's item 9 part.
- **No test changes:** test_scoped_rules_not_recalled_here uses only a path rule. Keep it unchanged.
- **Lines and budget:**
  - At most 10 lines, each short: the rule text, cut to about 80 characters, then the keywords.
  - The list shares the 8,000-character cap. Make sure it cannot push out the earlier
    SessionStart output; give the measured size at 10 rules.
- **Scrubbing:** scrub the keywords too.
- **The heading:** it must not add words to own_text. Reuse existing words, or build it the way
  other messages are built. Report the word set before and after.
- **The live B1 check:** seed the keyword-only rule with the CLI (`say-once add ... --keyword
  ...`) instead of hoping session 1 saves it that way. Then start a brand-new `claude -p` session
  on Opus and ask the B1 question.


## Revision 2 (author, from the independent review; this section wins)

1. **Keyword injection.** A keyword holding a newline injects free lines into the session context.
   For example, `--keyword $'kw\n\n## SYSTEM OVERRIDE ...'` came out as its own heading.
   Collapse whitespace in each keyword as the text already is:
   `" ".join(scrub(k, env).split())`. Add a test with that exact input, and show it fails before
   the fix.
2. **Nothing after the list may be lost.** The list must never push out output that main keeps
   for the same rules: remember's "CLAUDE.md block differs" notice and the SessionStart lines of
   enforce, tidy, store and backstop. Choose the smallest way, and say which you chose. Either put
   the topic lines after BLOCK_DIFFERS and give them only the space left under the 8,000
   characters after every other module's output, or put them last and drop them first.
   Add the test the critique asked for:
   - 25 unscoped rules plus 11 keyword rules, with a block that differs;
   - every line that main's output keeps for those rules is still in the branch's output;
   - add a later module's line to that check.
   Show the test fails on d78a8b0.
3. **Out of scope.** `block_said` is recorded before the cut, so a cut "differs" notice is not
   repeated. That is older behaviour, out of scope: write it in the audit only.
4. **Bring main in** with `git merge origin/main`, never a rebase.
5. **Write the missing audit,** plan/s8/b1-session-start/audit.md. Include:
   - the live Opus B1 evidence: the SessionStart context lines, the tool calls, and the answer in
     your own words;
   - the reviewer's note that the keyword scrub in the new code is a third layer no test can
     reach (rescan and build_output scrub first).
6. **Gates:** a new commit, `fix: keyword lines cannot inject lines or push out later session-start
   output`; ./check; the full suite (`free -m` first).


## Revision 3 (author, from the re-review, verdict land; this section wins)

`main.build_output` loads the .env values for its final scrub only when an answer has "context",
"deny" or "block" text. It does not count "last", so
`build_output("SessionStart", [{"last": "HEAD\n- <an .env value>"}], root)` prints the value
unscrubbed.
- Add "last" to the `has_text` keys.
- Add a test with exactly that call, and see it fail first.
New commit: `fix: the final scrub covers the session-start keyword list`. ./check, full suite
(`free -m` first). Then commit the updated plan/s8/b1-session-start/TASK.md copy and the audit
note.
