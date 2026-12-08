**Their words:**
[pasted: the owner's note, drafted by a planning session from their notes and agreed by them, about 10 lines.
- Bug from the Windows look, not Windows-only: after /say-once:status the Stop hook said "The person stated a decision this turn and nothing was saved", though no decision was stated. The trigger is the command's own prompt text, read by the decision cue as the person's words; the README's first step runs /say-once:status.
- Fix before the freeze: say-once's own slash commands (status, rules, forget, unblock, any other) must never count as a decision. Check every one, with a test per command. One reviewer round, then merge under the usual rule.
- Confirm in one line whether it happens on Linux.]

**What I did:**
- Read the code: remember.on_UserPromptSubmit runs the decision cue on the payload's prompt and sets "pending"; on_Stop then blocks. status.md's body has wording a cue can trip. Nothing in it is platform-specific.
- Created worktree fix/s8-own-commands from main. Wrote the task:
  - reproduce live on Linux first, with `claude -p` on the normal config, capturing what the prompt hook receives for each of the four commands;
  - a fix in remember.py for the forms found, mixed prompts still counting;
  - a test per command plus a guard for new commands, each seen failing;
  - the live check repeated after the fix.
- Started a fast Opus critique of the task, since the feature freeze is at 03:00 UTC.

**Files changed:** plan/s8/own-commands/TASK.md (main checkout and worktree copy).

**Where it stands:** Not finished. The critique runs, then the executor. The final video review also runs. The install check waits on the owner's folder-trust answer.
