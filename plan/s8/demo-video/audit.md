# Audit: demo video (docs/s8-demo-video)

Per TASK.md Revision 1 and Revision 2. The video is NOT in the repo: it is at
`~/say-once-demo/say-once-demo.mp4` (outside the repo, for the owner to upload).

- Length 2:47 (167 s), 1.7 MB, 1000x804 H.264. Over 100 MB: no. At most 3:00: yes.
- Committed: `docs/video/tapes/` (setup, teardown, record.sh, seven scene tapes, captions, title and close
  text) and this file. No rendered video anywhere in the tree.
- Each scene is a real interactive session in its own `mktemp -d` project (git `Ana Souza`,
  `ana@example.com`), normal Claude Code config, one `claude` at a time, start header cropped (146 px).
  Scene 1 ran in default mode; later scenes use acceptEdits plus an allow list in the demo's
  `.claude/settings.local.json` (`say-once`, `npm run`, `git`, read-only shell commands, the say-once skill).
- What really happened per scene: 1 rule saved and written to CLAUDE.md (the permission prompts are on
  screen); a new session answered who, when, why. 2 rule saved earlier off screen (`say-once add` in setup);
  server edit with no mention; for generated/ Claude declined, citing the rule (no id or name of Ana in
  its words). 3 rule with `--until-branch`; `git merge redesign` typed in the shell (a fast-forward);
  new session said the rule ended. Claude also saved a second rule from "leave CLAUDE.md alone".
  4 (Extension) lint lesson saved by Claude; next session the say-once hook refused `npm run lint`
  with the lesson on screen. 5 yarn replaced pnpm; `cat CLAUDE.md` shows one line; `ls .say-once/rules`
  and the rule JSON (with the session id line filtered out by a visible `grep -v`). 6 (Extension) two
  `say-once strike` typed by hand (caption says so); the write was refused; `/say-once:unblock` then the
  write went through. 7 Claude declined to save the key; `grep` found nothing, printed "not stored".
- Deviations from the task: the scene 1 prompt adds "Save it for the whole project, in CLAUDE.md too."
  because without it Claude often scoped the rule to npm/pnpm commands (no CLAUDE.md line, which scene 5
  needs). Scene 6 id is read by record.sh from a project it makes first. The third extension ("never came
  up" retirement) is not shown: it did not fit the budget with the rest.
- Captions, title and close come from `captions.txt`, `title.txt`, `close.txt`; "Recorded from real
  sessions; waits cut." is on the title and the close.
- Frame check: I looked at contact sheets of the final video (a frame every 3 s with duplicates dropped,
  13 sheets, plus the raw scene sheets at 2 s) and found no email other than ana@example.com, no account
  or plan name (the header with the plan is cropped), no real name, no username, no /home path, no
  hostname, no token, no session id (the first take of scene 5 showed one; it was re-recorded with the
  filter). Paths on screen are /tmp/demo.XXXXXX. Frames between the samples (typing states) were not each
  viewed. Text search of tapes and scripts: only the public repo URL matches.
- Not verified: that a take repeats; model replies vary (see record.sh header).
- Side effect: each demo folder was trusted once, which adds entries to the user-level Claude state
  file for `/tmp/demo.*` paths. Not touched by me.
