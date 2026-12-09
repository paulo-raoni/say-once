**Their words:**
[pasted: the owner's note, drafted by a planning session from their notes and agreed by them, about 15 lines.
- Run part 1 of plan/look.md (the in-session install forms) with an agent driving an interactive claude in tmux, on the normal config. Never copy credentials; no new CLAUDE_CONFIG_DIR.
- Work in /tmp/look-install. Record whether say-once is installed first, and restore it exactly at the end. Remove the folder and the tmux session.
- Picking "install" in the /plugin menus is fine. On a folder-trust or permission prompt, stop and tell the owner.
- Steps 2-4 as written, with exact outputs recorded in plan/look.md.
- If both forms work, mark them verified in the README and docs/verified.md. Skip part 2.
- Run it alongside the video, file-disjoint.]

**What I did:**
- Read plan/look.md part 1 on main. Checked that tmux and claude 2.1.339 are present, and that /tmp/look-install and any tmux session do not exist yet.
- Started a Sonnet agent to run it with the owner's rules:
  - record the plugin state first;
  - uninstall it to start clean;
  - the two /plugin forms in tmux, then /exit and a new session with /say-once:rules;
  - stop on any trust or permission prompt;
  - restore the state exactly and remove the folder and the session.
  Results go to a scratch file; I write plan/look.md and the docs change from it.

**Files changed:** none yet.

**Where it stands:** Not finished. The install check and the voice version of the video are running.
