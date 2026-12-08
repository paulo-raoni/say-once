# Critique: plan/s8/own-commands/TASK.md

Verdict: **accept with changes**. Step 1, reproducing the problem before any fix, is the right
first step. But the "Why" section names a cause that the code and Claude Code's docs both rule
out. Steps 2 and 3 assume that cause, so as written they could produce a fix and tests that change
nothing. The task needs a stop gate after step 1 and a second hypothesis to check.

Checked on main at 310a7d6, with Claude Code 2.1.339 installed (not started).

## Findings

1. **The claims about the code are correct.** `on_UserPromptSubmit` is at remember.py:575 and runs
   `cue_strength(payload.get("prompt"))`. Only a `strong` result sets `pending` (lines 579-583).
   `on_Stop` is at :673 and returns `STOP_BLOCK` when `pending` is set. The commands are exactly
   `status`, `rules`, `forget` and `unblock`. Hooks are registered in `solution/hooks/hooks.json`,
   one dispatcher per event. The only other Stop block, `backstop.on_Stop`, carries a different
   message, so the text the owner saw comes from remember's `pending`.

2. **The stated cause cannot produce a Stop block.** I ran `cue_strength` with `python3 -B` from
   `solution/lib` on each input:
   - typed `/say-once:status`, `/say-once:rules`, `/say-once:forget` and `/say-once:unblock`: all `None`
   - body of status.md, with or without `$ARGUMENTS`: **`weak`**, because of "Do not". A weak cue
     gets the NUDGE only and sets no `pending`, so it never causes a Stop block.
   - status.md read whole, frontmatter included: `strong`, from the description "...works **in
     this project**...". Claude Code is not known to send frontmatter as a prompt.
   - bodies of rules.md, forget.md and unblock.md, whole or body only: `None`
   - SKILL.md: `strong` ("from now on", "in this project", "never ..."). Typed, it arrives as
     `/say-once:say-once`, which is `None`.

   So "Do not reword it..." does not explain what the owner saw, whatever form arrives.

3. **The official docs settle the prompt form.** The UserPromptSubmit input section of
   code.claude.com/docs/en/hooks says: "When the prompt is a skill or custom command you typed,
   such as `/deploy staging`, the hook receives that line as you typed it rather than the expanded
   skill content." The expanded form goes to a separate event, `UserPromptExpansion`, which
   say-once does not register. On a current Claude Code, the prompt is therefore
   `/say-once:status` followed by any arguments, and that gives `None` (finding 2). Step 1 still
   has to confirm this live, but its likely result is "no block reproduces on Linux".

4. **Required change: add a stop gate after step 1.** If no captured form gives `strong` and no
   Stop block fires, the executor must not build the fix in step 2. It writes the finding in the
   audit and stops. Step 3's rule that "each test must be seen failing before the fix" cannot be
   met for the typed forms: they are already `None` on main. As written, the executor either
   breaks that rule or invents a failure.

5. **Required change: give step 1 a second hypothesis, a stale `pending`.** `pending` is cleared
   only by a save or by `on_Stop`. A prompt with no cue (remember.py:577) leaves it as it was. If
   an earlier strong prompt in the same session never reached Stop (Esc, an API error, a crash or
   a closed window), the next turn's Stop blocks, even after `/say-once:status`. This fits a
   person trying the plugin for the first time.

   A second route: when `session_id` is not a UUID, state goes to a shared `session-unknown.json`
   (main.py:109-110). A leftover `pending` there would then leak between sessions.

   Step 1 should do two things:
   - read `CLAUDE_PLUGIN_DATA/<digest>/session-*.json` before and after each run;
   - ask the owner for the exact Windows sequence, i.e. what came before `/say-once:status` in
     that session.

   Clearing `pending` on every new prompt would change backstop behaviour that existing tests
   rely on (`test_compact_resets_shown` keeps `pending` across compaction on purpose). That is a
   direction question for the owner, not an executor's call.

6. **If a strong cue does reproduce, the planned fix is the smallest safe one, with two cuts:**
   - **The skill should not be in the exempt list.** A person who types
     `/say-once:say-once from now on use pnpm` is stating a decision, and the cue should still
     count it. Exempt only the four `commands/*.md`.
   - **Recognise only the typed form unless step 1 shows the body arriving.** Match a prompt
     whose first line, stripped, is `/say-once:<name>` with `<name>` taken from the
     `commands/*.md` file names. Then skip the cue. Matching on body text drifts from the .md
     files and is not needed if finding 3 holds.

7. **The prefix "hole" is not a real risk.** A person who types `/say-once:status from now on use
   pnpm` sends the trailing words to `say-once status` as `$ARGUMENTS`, so it is not a natural way
   to state a decision. The person is also the one with authority over rules: a missed cue only
   loses a reminder and unlocks nothing.

   One case can carry a reason: `/say-once:unblock <id> <reason>`. The unblock command records that
   reason itself, so exempting it is correct. Prompts that Claude Code itself sends to the hook (a
   subagent report, a `/loop` iteration, a message from another session) could in theory start with
   `/say-once:`, but at worst that suppresses a reminder. The task's own mixed-prompt test (the
   command mentioned mid-sentence) still counts as a decision, as long as the match is anchored to
   the start of the prompt.

8. **Minor points on the task text:**
   - Step 1 runs `claude -p` with `--plugin-dir`. If say-once is also installed in the owner's
     normal config, both copies' hooks run and the results mix. The task should say to check
     `claude plugin list` (or the equivalent) first and record it.
   - Step 1 asks for Stop-block text "in the output". In `-p` mode a Stop block makes Claude
     continue rather than printing the reason, so `pending` in the session file is the reliable
     signal (finding 5).
   - The guard test, which fails when a new `commands/*.md` has no matching test, is fine.
