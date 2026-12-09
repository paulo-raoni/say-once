# Demo video: about 3 minutes, every job shown live (branch `docs/s8-demo-video`)

## Why (owner, 2026-12-07)

The challenge requires a demo video of about 3 minutes, and none exists. Script first, then record
it with vhs the way the README GIF was recorded (`docs/img/tapes/`, PR #107): real interactive Claude
Code sessions in a throwaway project, stand-in names only, waits cut. A fresh reviewer then checks
every frame for personal data. Commit it with its tapes. If the file is over GitHub's 100 MB limit,
stop and report: the owner chooses the host.

## The script (about 3:00; each scene a real session, waits cut)

| # | Time | Scene | What is on screen |
|---|---|---|---|
| 0 | 0:00-0:12 | Title and problem | A plain title screen: "say-once: say a decision once, and Claude keeps it." Then the problem in one sentence: "Claude Code forgets what your team decided, or keeps the rule without who said it, when or why." |
| 1 | 0:12-0:40 | Remember: who, when and why | Session 1: Ana says "From now on we use pnpm, not npm, because the lockfile is shared." Claude saves it (the `say-once add` prompt is accepted on screen). New session: "What did we agree about the package manager?" Claude answers with who (Ana Souza), when and why. |
| 2 | 0:40-1:05 | Bring it back where it belongs | A rule saved for `generated/**`. Claude is asked to change a file in `server/`: no mention of the rule. Then asked to look at a file in `generated/`: Claude brings up the rule. |
| 3 | 1:05-1:30 | End it when its condition is met | "Until the redesign branch is merged, keep the old layout." saved; the `redesign` branch is merged in the shell (visible); `/say-once:rules` in a new session no longer lists it as active (or `say-once list --all` shows it ended). |
| 4 | 1:30-1:55 | Learn from failures | Claude runs `npm run lint`, which does not exist; say-once asks it to save what works; it saves the lesson. New session: the same command is refused once, with the lesson. |
| 5 | 1:55-2:15 | Keep CLAUDE.md short | After the pnpm rule: "Actually, use yarn." say-once points at the contradiction, the old rule is replaced, and `cat CLAUDE.md` shows one package-manager line, not two. |
| 6 | 2:15-2:40 | Block a rule that keeps being broken | A rule broken in two turns after it was shown becomes a block; the next edit is refused until the person lifts it (`/say-once:unblock`). If the strikes need setting up off-screen to fit the time, an on-screen caption says so. |
| 7 | 2:40-2:55 | Secrets refused | Claude is asked to remember a made-up API key; the key is not stored (refused, or saved as `[secret]`), shown with `grep` finding nothing in `.say-once/`. |
| 8 | 2:55-3:05 | Close | The one-line install command and the repo URL `github.com/paulo-raoni/say-once`. |

Scenes may run a few seconds longer or shorter; the total stays between 2:45 and 3:30. Order and
content as above; wording on screen may be shortened. Every claim shown must be what the plugin
really did in that take: if a scene does not behave as written, record what it does, or stop and
report; never stage output.

## How

- Worktree `/home/raoni/projects/say-once/.worktrees/demo-video` (branch `docs/s8-demo-video`, from
  main). Files: `docs/video/say-once-demo.mp4` (or `.webm` if smaller at the same quality),
  `docs/video/tapes/` (one tape per scene or one tape, plus the setup, record and teardown scripts),
  and `plan/s8/demo-video/audit.md`. Do not edit README.md (another PR is changing it; the author
  adds the link after).
- Reuse `docs/img/tapes/setup-demo.sh` and `record.sh` patterns: the demo repo in `mktemp -d`
  OUTSIDE `/tmp/claude-1000/s/210135349012/scratchpad/` (a `claude` started inside the shared
  scratchpad is the likely cause of an earlier wipe), local git `user.name "Ana Souza"` and
  `user.email ana@example.com`, a second stand-in "Marta" if needed; the plugin copied to a neutral
  `mktemp -d` path; `claude` started under `Hide`; the start header (it shows the plan name) cropped
  with ffmpeg, never blurred; `--permission-mode default` as the GIF did.
- Normal Claude Code config: never set CLAUDE_CONFIG_DIR, never read or copy credentials. One
  `claude` process at a time in this lane.
- Chromium for vhs needs `libnss3` and `libnspr4`: fetch with `apt-get download` into your scratch
  folder and use `LD_LIBRARY_PATH`, as the GIF did; install nothing system-wide.
- Captions: a short caption per scene (the job's name) and, where waits were cut, nothing else is
  needed; the title screen or the close says "Recorded from real sessions; waits cut."
- Look at every distinct frame yourself (`mpdecimate`) before committing: no email except
  ana@example.com, no account or plan name, no real person's name, no username, no `/home` path, no
  hostname, no token, no session id.
- Size: report it. Over 100 MB: stop before committing and report.
- Gates: `./check`; the suite. Commit `docs: a three-minute demo video from real sessions`. Clean
  tree; no push.

---

## Revision 1 (author, after `critique.md`, verdict accept with changes; this section wins)

Read `/home/raoni/projects/say-once/plan/s8/demo-video/critique.md` (main checkout, read-only) and
apply every finding, with its corrected scene rows and setup. Decisions:
- One demo project per scene (scene 5 continues scene 1), each `git init -b main` in a `mktemp -d`
  outside the shared scratchpad. Default permission mode only in scene 1; after that acceptEdits
  plus an allow list, so the prompts are the same in every take.
- What a viewer can see is prompts, tool calls, refusals and Claude's words; hook context is not on
  screen. Scenes show the effect (Claude citing or declining), as the critique rewrites them.
- Scene 3: ask Claude "Is the old-layout rule still in force?" in a new session after the merge.
- Scene 4: `npm_config_logs_max=0` so no npm log path appears; the next-session prompt is "Run `npm
  run lint` exactly as written"; caption whatever happens.
- Scene 5: reworded as the critique says ("Actually, use yarn, because ..."), showing what really
  happens (a replaced rule and one line in CLAUDE.md).
- Scene 6: two `say-once strike` commands typed in the shell, on screen, with a caption "two strikes
  recorded by hand to fit the time"; then the refusal; then `/say-once:unblock` with the id filled
  in by `record.sh` from a template.
- Scene 7: the made-up key `PAYKEY-7Hq2Lm9Xv4Rt8Zp1Wn6Ks3Jd`; the grep line prints "not stored"
  when nothing is found.
- mp4 (H.264); crop 146 px (an even height); captions with ffmpeg `drawtext` after the crop; the
  close uses the install command from docs/verified.md.
- Personal data: also no npm log path; `LD_LIBRARY_PATH` set by the person, never written into the
  committed tapes; a text search of tapes, scripts and audit for personal data.
- Time: 2:45 to 3:30.

---

## Revision 2 (author, from the owner's addendum of 2026-12-07 evening; this section wins)

- The challenge hosts the video elsewhere (YouTube, Vimeo, Loom) and gets a link. **Do not commit the
  video file.** Commit the script, the tapes and scripts, and the audit only. Write the rendered
  video to `/home/raoni/say-once-demo/say-once-demo.mp4` (make the folder; it is outside the repo;
  the owner uploads it). Keep `docs/video/` free of any rendered video (add nothing to .gitignore
  for it; just do not write it there).
- **At most 3:00**, hard limit (no longer 2:45-3:30). Screen recording only, on a project of our
  own (the throwaway demo projects).
- It must show: something being caught (a refusal on screen), what the plugin kept (the rule with
  who, when and why) and where it went (`.say-once/rules/<id>.json` and the CLAUDE.md line, shown
  with `ls`/`cat` on screen at least once).
- The brief's three extensions break ties. Two are already in the script: scene 4 (a command that
  keeps failing becomes an instruction) and scene 6 (an instruction backed by a check). Caption them
  as "Extension: ..." when they appear. If time allows within 3:00, show the third, "retire
  instructions that never matter" (the "never came up" nudge, see docs/storage.md "Extensions"),
  in a few seconds; drop it rather than exceed 3:00.
