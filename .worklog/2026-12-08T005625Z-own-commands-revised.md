**Their words:**
(none since the last entry; only a helper-agent report arrived)

**What I did:**
- The Opus critique of the own-commands task said "accept with changes".
  - Claude Code's hook docs say UserPromptSubmit receives a typed command line as typed, not its expanded body. The four typed forms trip no cue on main (it ran them through cue_strength). status.md's body alone is only a weak cue, which never blocks.
  - So the likely cause is a stale "pending" flag from an earlier strong prompt whose Stop never ran, or state shared when the session id is not a UUID.
  - It asked for a stop gate, a state check in the live run, no exemption for the skill, and matching only on the first line.
- I wrote Revision 1: an own command clears the pending flag and adds no nudge; one test per command with a stale flag (which fails on main); the skill and mixed prompts still count; a stop gate if the live run shows another cause.
- Started a Sonnet executor on it.

**Files changed:** plan/s8/own-commands/TASK.md (Revision 1; main checkout and worktree), plan/s8/own-commands/critique.md (by the critic).

**Where it stands:** Not finished. The fix is being built. The video timing fixes are running. The install check waits on folder trust.
