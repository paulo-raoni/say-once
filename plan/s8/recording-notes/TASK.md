# Recording notes: three small text fixes (branch `docs/s8-recording-notes`)

Owner's answers of 2026-12-07 to the #107 review notes. Worktree
`/home/raoni/projects/say-once/.worktrees/recording-notes`. Text only; nothing re-recorded.

1. README.md:15 caption: "*Recorded with vhs from real sessions; waits cut.*"
2. docs/img/tapes/hero.tape:1-2: the comment says record.sh sets LD_LIBRARY_PATH; it does not
   (record.sh:5-6 tells the person to set it). Correct the comment to say what record.sh sets and
   that LD_LIBRARY_PATH is the person's to set when Chromium needs it.
3. docs/img/tapes/record.sh, by the crop at line 15-19: the 145 px stays (owner); add one comment line
   saying why it is a fixed number (the header height of the Claude Code version recorded, 2.1.337) and
   what to change when a new version's header is taller or shorter (the 145 in the crop filter, after
   looking at the first frame).

Gates: `./check`; `bash -n` on record.sh. Commit `docs: correct the recording caption and tape
comments`; write `audit.md` beside this file in the worktree (a few lines); clean tree; no push.
Never edit this TASK.md.
