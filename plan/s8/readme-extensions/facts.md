# say-once: compaction, subagents, hand-written CLAUDE.md rules, extensions (facts)

Read on `main` at /home/raoni/projects/say-once (solution/lib/say_once/, tests/, docs/). Hook runs
were made in a scratch git project with CLAUDE_PLUGIN_DATA in the scratchpad; Claude Code was not
started. Line numbers are from `main` as read on 2026-12-07.

## 1. Compaction

Short answer: after a compaction say-once re-serves every active rule, but by three different
routes. It does not reprint all of them at once.

What SessionStart with `source == "compact"` does:
- remember.py:141 `COMPACT_RESETS = ("shown", "refused", "fails_refused")`; remember.py:536-539
  clears those keys from the session state. This means every scoped rule's first in-scope write is
  refused again, every read gets the reminder again, and a failing-command rule is refused once
  again.
- expire.py:46 `COMPACT_RESETS = ("asked", "stale_md", "head", "nudged")`; expire.py:999-1001
  clears them, so the "holds until ..." questions, the stale-path CLAUDE.md lines and the "did it
  end?" nudges are asked again.
- remember.on_SessionStart (remember.py:536-572) runs the same way for every source. It prints
  the PROTOCOL line and "Agreed rules for this project (say-once; not in CLAUDE.md)": every
  active **unscoped** rule whose line is not already in the CLAUDE.md block on disk
  (`store.block_rules` with `in_block_on_disk`, store.py:376-382 and 439-445). It covers the 25
  newest rules in the block and any older ones left out of it.
- An unscoped rule that IS in the CLAUDE.md block is not reprinted. It comes back because Claude
  Code reloads CLAUDE.md after compaction. Official hooks docs, InstructionsLoaded `load_reason`:
  "The `"compact"` value fires when instruction files are re-loaded after a compaction event"
  (code.claude.com/docs/en/hooks).
- Scoped rules (path, command or keyword) are never printed at SessionStart, whatever the source
  (test_hooks.py `test_scoped_rules_not_recalled_here`). They come back on the next matching call
  or prompt, because their "shown" marks were cleared.
- The "block differs" line is said once per distinct block in each session. It is not repeated
  after a compaction (test_hooks.py `test_block_differs_said_once_per_block`).
- enforce.on_SessionStart returns nothing on compact (enforce.py:1033-1034). It reloads the
  written rules first. Test: test_written_rules.py `test_compaction_says_nothing_and_loses_nothing`.

Tests that pin this:
- test_hooks.py `test_compact_resets_shown`: shown, refused and fails_refused are cleared on
  compact, kept on resume, and `pending` is kept.
- test_s8_seen_and_dupes.py `test_after_a_compaction_the_first_edit_is_refused_again`.
- test_expire.py `test_compact_resets_own_keys` and `test_text_asked_once_capped_with_count`.
- test_backstop.py `test_compact_does_not_swallow_a_new_hit_into_the_baseline`.
- No test I found asserts that an unscoped rule missing from the block is listed in the compact
  SessionStart output. The code has no source branch there, and my run below shows it is listed.

My hook run (rules: unscoped "Use pnpm, not npm"; scoped "API handlers use snake_case" on
`api/**`):
- Block NOT in CLAUDE.md:
  - startup printed PROTOCOL, then "Agreed rules ... (not in CLAUDE.md): - Use pnpm, not npm
    (...; id r20261208-f2a485)", then "the agreed-rules block in CLAUDE.md differs from the store".
  - compact printed the same PROTOCOL and the same rule list, without the "differs" line (it was
    already said in this session).
  - Neither printed the scoped rule.
- Block appended to CLAUDE.md: startup and compact both printed only the PROTOCOL line. The rule
  is left to the reloaded CLAUDE.md.
- Scoped rule, PreToolUse Write `api/x.py`:
  - first call: denied with "before this, the rule for `api/**`: ...";
  - second call: passed;
  - after a SessionStart compact: denied again;
  - same call with a different session_id: denied (the marks are per session_id).

Not verified: that Claude Code really sends `source: "compact"` to plugin SessionStart hooks
after an auto-compaction in a live session. The docs list `compact` as a matcher value, but I
started no session.

## 2. Subagents

From the official docs (code.claude.com/docs/en/hooks and /sub-agents):
- "Hooks from settings files, managed policy settings, and plugins also run inside subagents.
  When a subagent calls a tool, tool events such as `PreToolUse` and `PostToolUse` fire the same
  configured hooks as in the main conversation, and the input carries the `agent_id` and
  `agent_type` ... that identify the subagent." (hooks, "Hook locations")
- `agent_type` is "Present when the session uses `--agent` or the hook fires inside a subagent."
- SubagentStart and SubagentStop exist:
  - SubagentStart can return `additionalContext`, "added to the subagent's context at the start
    of its conversation".
  - SubagentStop gets `stop_hook_active`, `agent_id`, `agent_type`, `agent_transcript_path` and
    `last_assistant_message`. It can block with a `reason`, and the subagent receives that text.
- Stop: "Runs when the main Claude Code agent has finished responding." For subagents,
  SubagentStop fires instead.
- session_id: the docs never say outright whether a subagent's hook input carries the parent's
  session_id. They point that way:
  - The SubagentStop example has `session_id: "abc123"` with the transcript at
    `.../abc123/subagents/agent-def456.jsonl`.
  - The sub-agents page says transcripts live at `{sessionId}/subagents/`, the parent's session.
  - I treat "same session_id as the parent" as likely, not confirmed.
- UserPromptSubmit: the docs give no trigger for a subagent's own task prompt. The only one they
  name is "A background subagent reporting back to the session that started it" (that fires in
  the parent).
- Subagent context: "every level of the CLAUDE.md hierarchy the main conversation loads ... The
  built-in Explore, Plan, and web-fetch agents skip this." The docs do not say SessionStart
  output reaches a subagent.

What say-once does here:
- It registers only SessionStart, UserPromptSubmit, PreToolUse, PostToolUse,
  PostToolUseFailure and Stop (solution/hooks/hooks.json; main.py:21-22 EVENTS). It registers no
  SubagentStart or SubagentStop.
- No code reads `agent_id` or `agent_type`. A grep of solution/ finds nothing.
- Per-session marks are keyed by the payload's `session_id`: main.py:111-117 and state.py:24-28
  (`session-<id>.json`).

Mechanism by mechanism:

| Mechanism | Inside a subagent | Basis |
|---|---|---|
| First-use refusal (scope.on_PreToolUse, scope.py:618-639) | Fires on the subagent's tool calls (the docs say PreToolUse runs there), but it is skipped when the rule is already marked "shown" for that session_id. If the subagent shares the parent's session_id, a rule the parent already saw is not refused or reminded to the subagent, whose fresh context never saw it. If the subagent hits it first, the parent is not refused later. That the deny reaches the subagent model is not stated in the docs; it is implied by "fire the same configured hooks". | Docs + code; no live run |
| Block (enforce, mode "block", BLOCK_LINE) | Works. The mode is in the rule file, not in session state, so any PreToolUse call that breaks it is denied, subagent included. | Docs + code |
| Check-backed refusal (`--forbid`, written-rule checks) | The block side works like Block. Strike counting (enforce._count, enforce.py:923-968) needs `_in_context` (global, shown, or named this turn, enforce.py:582-584) and a once-per-turn STRUCK cap. Both are session-keyed, so a subagent shares or splits them with the parent depending on session_id. | Code; session_id unknown |
| Keyword reminder (scope.on_UserPromptSubmit, scope.py:642-658) | Does not reach a subagent. It fires only on a UserPromptSubmit, which is the person's prompt in the main conversation. The reminder goes into the parent context, and the "shown" mark it sets may then suppress the rule's path reminder in a subagent that shares the session_id. | Docs (no such trigger listed) + code |
| Path reminder on read, refusal on write (scope.on_PreToolUse) | Same as the first-use refusal: it fires, but the per-session dedupe can hide it from the subagent. | Docs + code |
| Stop-hook "save it" note (remember.on_Stop, remember.py:673-679; tidy.on_Stop) | Does not run for a subagent. Stop fires only for the main agent, and say-once has no SubagentStop hook. `pending` is set only by the person's prompt, so the parent's own Stop still gives the note. | Docs + hooks.json |
| SessionStart rule list and PROTOCOL | Not shown to a subagent as far as the docs say (no SubagentStart hook). A non-built-in subagent loads CLAUDE.md, so it sees the say-once block and hand-written lines. Explore and Plan do not. | Docs |

Cannot be known without a live run:
- whether a subagent's payload session_id equals the parent's;
- whether a PreToolUse deny or additionalContext text reaches the subagent model as it does in
  the main conversation;
- whether a subagent's own auto-compaction sends a SessionStart `compact` (if not, its marks are
  not cleared).

## 3. Rules written by hand in CLAUDE.md (outside the say-once block)

What say-once does with them, exactly:
1. **Enforces some of them as `w-` rules, without importing them** (written.py, module docstring
   at lines 1-17).
   - Files read at the project root only: CLAUDE.md, .claude/CLAUDE.md, CLAUDE.local.md, and
     .claude/rules/*.md (top level, at most 20). Not read: nested CLAUDE.md files, files above
     the root, ~/.claude, rules files with `paths:` front matter, files over 256 KiB, and `@`
     imports.
   - Only lines that clearly ban a backticked command, git flag or path become rules (extractors
     at written.py:185-264). Example: "Never run `npm publish` by hand."
   - The id is `w-` plus a hash of the normalized line. No copy of the line is stored.
   - Such a rule starts in remind mode. A call that breaks it gets "strike 1 of 2"; the second
     strike makes it a block (enforce._count_written, enforce.py:970-1004, STRIKES_TO_BLOCK = 2 at
     enforce.py:35).
   - After that, PreToolUse denies the call, and only `/say-once:unblock w-...` or the person
     changing the line lifts it. An edit that would drop the line is refused (enforce._line_guard).
   - Live run: PostToolUse with `npm publish` printed "this breaks rule w-883cade2 ("Never run
     `npm publish` by hand." (written in CLAUDE.md line 3, no date)), strike 1 of 2". The next
     turn printed "strike 2 of 2. The rule is now a block". The next PreToolUse was denied.
   - Lines that are not a clear ban of a backticked command or path (prose preferences) are not
     enforced.
2. **Refuses to save a duplicate.** `say-once add` fails with "not saved: <file> line N already
   says this, and say-once enforces it as rule w-..." (remember.py:316-319).
3. **Checks a new rule against hand-written lines for a possible contradiction or repeat**
   (tidy.py).
   - After `say-once add`, PostToolUse prints "rule X may contradict line N of CLAUDE.md "...": if
     it does, propose removing line N" (tidy.py:405-410).
   - Stop then blocks once to have it settled (tidy.on_Stop).
   - `say-once tidy` lists lines that repeat or may contradict a rule (tidy.py:342-352).
   - Only the root CLAUDE.md is compared (tidy.hand_lines, tidy.py:182-189). The script never
     decides; it points out pairs.
   - Live run: `tidy` printed "line 4 "Always use npm to install packages." may contradict rule
     r20261208-f2a485 "Use pnpm, not npm"". After adding a third rule, PostToolUse printed the
     "may contradict line 4 of CLAUDE.md" line.
4. **Flags stale paths.** At SessionStart, "CLAUDE.md line N names `x`, which no longer exists;
   it may now be `y`. Propose an edit" (expire.py:960-990, at most 5).
5. **Flags secrets** in instruction files: "<file> line N holds what looks like ..."
   (backstop.py:482).
6. **The strike cue** tells Claude to save a broken hand-written prose rule first with
   `say-once add`, then strike it (enforce.py:648-653).

What it does not do:
- It never imports, edits or moves a hand-written line.
- It does not enforce prose rules that do not name a backticked command or path.
- It does not reprint hand-written lines at SessionStart; CLAUDE.md is loaded by Claude Code
  itself.
- It does not compare against nested CLAUDE.md files or ~/.claude/CLAUDE.md.

Possible README line: "say-once enforces lines you already wrote in CLAUDE.md that ban a
backticked command or path: it reminds you, counts breaks, and blocks after two. It also flags
lines that a new rule may contradict, lines that repeat a rule, and lines that name paths that are
gone. It never edits them."

## 4. Extensions (docs/storage.md, section "Extensions", lines 91-104), names verbatim

- **Retire instructions that never matter**
- **Turn a command that keeps failing into an instruction**
- **Back an instruction with a check**
