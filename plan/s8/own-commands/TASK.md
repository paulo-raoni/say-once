# Task: say-once's own slash commands never count as a decision

Branch `fix/s8-own-commands`, worktree `.worktrees/own-commands`. Executor: Sonnet. Before the
feature freeze, Tuesday 03:00 UTC.

## Why (owner, 2026-12-08 about 00:50 UTC, from their Windows look)

After `/say-once:status`, the Stop hook said "The person stated a decision this turn and nothing
was saved". No decision was stated. The trigger is the command's own prompt text ("Do not reword
it, do not turn it into bullets...") read by the decision cue as the person's words. It is not
Windows-only. The README's first step runs `/say-once:status`, so a judge sees this first.
The owner asks:
- say-once's own slash commands (status, rules, forget, unblock, and any other in
  `solution/commands/` or the skill) must never count as a decision;
- check every one of them;
- add a test per command;
- confirm whether the same happens on Linux.

## Facts

- `remember.on_UserPromptSubmit` (remember.py:575) runs `cue_strength(payload["prompt"])`. On a
  strong cue it sets `pending`, and `on_Stop` (remember.py:673) then blocks with `STOP_BLOCK`.
- The commands are `solution/commands/{status,rules,forget,unblock}.md`, and the skill is
  `solution/skills/say-once/SKILL.md`.
- Which text reaches UserPromptSubmit for a slash command is NOT known here. It may be the typed
  `/say-once:status ...` line, the expanded command body, or both. Find out before fixing (step 1).

## What to do

1. **Reproduce on Linux, live, before any change.**
   - Make a `mktemp -d` project outside `/tmp/claude-1000/s/210135349012/scratchpad/`, with
     `git init`.
   - Run `claude -p "/say-once:status" --plugin-dir <worktree>/solution` with the normal config
     (never set CLAUDE_CONFIG_DIR, never read credentials).
   - Capture what the UserPromptSubmit hook received. A temporary debug line that appends the
     payload's `prompt` to a file in the scratch project is fine. Revert it, and prove the
     revert with `git diff`.
   - Record whether the Stop block fired (its text in the output, or a rule saved under
     `.say-once/rules`).
   - Repeat for `/say-once:rules`, `/say-once:forget` with no arguments, and
     `/say-once:unblock` with no arguments.
   - Write the captured `prompt` forms and the results in the audit.
2. **Fix in `remember.py`.**
   - A prompt that is one of say-once's own commands sets no `pending` and gets no NUDGE.
   - Recognise it in the forms step 1 found: the typed `/say-once:<name>` form, the expanded
     body, or both.
   - Derive the command names and bodies from `solution/commands/*.md` at run time, or from one
     constant list. Do not hard-code text that can drift from the .md files without a test
     catching it.
   - Arguments typed after the command (an unblock reason, a forget id) are part of the command,
     not a decision.
   - A person's own prompt that merely mentions `/say-once:rules` in a sentence with a real
     decision ("from now on we use pnpm; also run /say-once:rules") still counts as a decision.
   - Keep the change to remember.py. Touch the .md files only if step 1 shows it is needed, and
     say why.
3. **Tests**, in a new `tests/test_s8_own_commands.py`, one per command (status, rules, forget,
   unblock), plus:
   - the mixed prompt above still counts;
   - a guard test that fails if a new file appears in `solution/commands/` without a matching
     test.
   - Each test must be seen failing before the fix; record it in the audit.
4. **After the fix,** repeat step 1's live `/say-once:status` run and show that no Stop block
   fires.

## Rules

- Never weaken or remove an existing assertion.
- `secrets.own_text` must not grow. Compare the sorted word set on main and on the branch, using
  `python3 -B`.
- Import cycles: no new import of scope from store, or of tidy from remember.
- Gates: `python3 -B tests/run_parallel.py` and `./check`.
- One commit: `fix: say-once's own commands never count as a decision`. No attribution, no push,
  no stash, no worklog entries. Never edit or delete TASK.md.
- Remove every scratch project and process you made, and check by process list.
- Report: the prompt forms found, the Linux result before and after, the gates, and anything
  blocked.

---

## Revision 1 (author, after `critique.md`, verdict accept with changes; this section wins)

**Diagnosis.** Claude Code's hook docs say UserPromptSubmit receives a typed command line as typed,
not its expanded body. `/say-once:status` and the other three trip no cue on main (checked with
cue_strength). The likely cause is a stale `pending`: a strong prompt earlier in the same session
whose Stop never ran (Esc, an error), or state shared through `session-unknown.json` when the
session id is not a UUID (main.py:109-110). Then the next Stop blocks, even after
`/say-once:status`.

1. **Step 1 (Linux, live) also covers state.**
   - Before running, record whether say-once is installed in the normal config
     (`claude plugin list`). If it is, both copies' hooks run; say so in the audit.
   - Read the data folder's `session-*.json` before and after each run. In `-p` mode a Stop block
     makes Claude carry on, so `pending` in the state file is the signal, not the output.
   - Add a run that reproduces the stale case: a strong prompt first, then `/say-once:status`.
     If the strong turn cannot be interrupted live, do it at the hook level: UserPromptSubmit
     with a strong prompt, no Stop, then UserPromptSubmit `/say-once:status`, then Stop.
   - Record which case blocks.
2. **Fix** (replaces step 2's matching rules).
   - In `on_UserPromptSubmit`, a prompt whose first line is `/say-once:<name>` (optionally with
     arguments) is one of say-once's own commands. `<name>` comes from the file names in
     `solution/commands/*.md` at run time.
   - For such a prompt: clear `pending` (and the pending count that goes with it), add no NUDGE,
     and return.
   - Do not exempt the skill (`/say-once:say-once ...` can carry a real decision).
   - Do not match body text, unless step 1 shows a body arriving.
   - Do not change what happens to `pending` on any other prompt, or on compaction.
3. **Tests**, one per command: with `pending` set by an earlier strong prompt, the command clears
   it and the following Stop does not block (fails on main). Also:
   - the command with arguments (`/say-once:unblock r1 the generator is down`) behaves the same;
   - `/say-once:say-once from now on we use pnpm` still sets `pending`;
   - the mixed prompt from step 2 above still sets `pending`;
   - the guard test for new command files.
4. **Stop gate.** If step 1 shows a different cause, for example the body arriving and tripping a
   strong cue, fix that cause instead, under the same tests' intent, and explain it in the audit.
   If no case blocks at all, stop and report without building.
