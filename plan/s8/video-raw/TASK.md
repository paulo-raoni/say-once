# Task: raw material for the owner's final demo video

Branch `docs/s8-video-raw` from origin/main, worktree `.worktrees/video-raw`. Executor: Sonnet.

## Why (owner's addendum, 2026-12-07 evening, drafted by a planning session and agreed by the owner)

The 2:47 video at `/home/raoni/say-once-demo/say-once-demo.mp4` stays as a placeholder; do not
change or move it. The owner cuts the final video in their own tool, narrating over the screen
recording. They need the raw material in `/home/raoni/say-once-demo/raw/`, outside the repo:

1. The same recording at 1920x1080.
2. One clip per job (six) plus secrets refused, each starting and ending on a calm frame.
3. PNG stills, 1920x1080, of the key moments: the rule saved, the refusal, `/say-once:rules`, and
   CLAUDE.md with one line instead of two.
4. The narration script, `plan/s8/video/narration.md`, timed to the new 1080p recording: one
   sentence per moment, about 2:45 when read at a normal pace.

Same rules as before: stand-in names only (Ana Souza, `/tmp/demo.*`), and a fresh frame-by-frame
review for personal data (the author runs it, not you).

## Decided by the author

- vhs records live sessions, so "re-rendered" means **recorded again from the same tapes** at
  1920x1080. Upscaling the 1000x804 video would blur the text. The replies will differ a little,
  and the narration is timed to the new take, not the old one.
- Scenes map to jobs as in README's six-jobs table: scene n = job n for n = 1..6, scene 7 = secrets.

## What to do

1. Read `docs/video/tapes/` (all of it), `plan/s8/demo-video/TASK.md` (Revisions 1 and 2 win there)
   and `plan/s8/demo-video/audit.md` on origin/main. The tools are already installed: vhs, ttyd,
   ffmpeg, and Chromium in `~/.cache/rod`. If Chromium lacks libnss3/libnspr4, use the
   `LD_LIBRARY_PATH` note in `record.sh`.
2. Tapes: set 1920x1080 output. Choose Width, Height and FontSize so the cropped picture plus the
   caption band is exactly 1920x1080 and text reads at 1080p, about FontSize 26-28. Re-measure the
   header crop (the Claude Code start header with plan and folder is cropped away, never blurred)
   on the first frame, and update the comment in `record.sh`. Title and close cards become
   1920x1080 too.
3. Do not change any scene's prompts, except two things:
   (a) Add a `/say-once:rules` shot. At the end of scene 5, after the yarn rule is saved, type
   `/say-once:rules` in the same session before `/exit`, and hold the answer.
   (b) Never let the slash-command pop-up show. The review of #115 saw the recording machine's own
   commands (`/ship`, `/slides`) for two or three frames. Wrap the typing of every slash command in
   `Hide`/`Show`, or otherwise make sure no frame shows the pop-up list.
   A take that shows what its caption says is kept. Record a scene again only when it does not.
4. `record.sh build` must also write, into `$SAY_ONCE_OUT/raw/` (default
   `$HOME/say-once-demo/raw/`):
   - `say-once-demo-1080p.mp4`: the whole video, 1920x1080, H.264, yuv420p, 25 fps, captions as
     now, at most 3:00.
   - `clips/1-remember.mp4` ... `clips/6-block.mp4` and `clips/7-secrets.mp4`: one per scene, no
     caption band burned in (the owner captions in their tool), but still 1920x1080 (pad the band
     area with the background color instead). Each starts and ends on a calm frame: a still screen,
     no cursor mid-typing, at least 1 s held at each end.
   - `stills/`: 1920x1080 PNGs, no caption band, at least these four:
     - `rule-saved.png`: Claude's answer naming the saved rule in scene 1;
     - `refusal.png`: the refusal with its reason in scene 4, or the block in scene 6;
     - `rules.png`: the `/say-once:rules` answer;
     - `claude-md-one-line.png`: `cat CLAUDE.md` with one say-once line in scene 5.
     Name any extra still by what it shows.
   The 1000x804 placeholder build stays as it is. Never overwrite
   `$HOME/say-once-demo/say-once-demo.mp4`.
5. `plan/s8/video/narration.md` (new file, in the repo):
   - A table with columns `start`, `end`, `on screen`, `say`.
   - Times in mm:ss.s, read from the new `say-once-demo-1080p.mp4` (check them against frames).
   - One sentence per moment. About 2:45 at a normal pace means about 380-420 words in total; give
     the count.
   - Plain words, the jobs named as in README's table, no claim the video does not show.
   - Under the table, list the clip and still files with their start times in the 1080p video.
6. Look at your own output with contact sheets (ffmpeg tile) of every clip and of each still. Write
   in the audit what you saw, and say which frames you did not look at.

## Rules

- **Recording:** use the normal signed-in `claude` config. Never set `CLAUDE_CONFIG_DIR`, never read
  or copy any `.credentials.json`, never show secrets. Demo projects are made by `setup-demo.sh`
  under `/tmp/demo.*`.
- **Scratch:** `SAY_ONCE_WORK` is a `mktemp -d` folder outside
  `/tmp/claude-1000/s/210135349012/scratchpad/`. Never start `claude` with its working directory
  inside that scratchpad. Remove the work folder and every demo project at the end.
- **What lands in the repo:** commit only `docs/video/tapes/*`, `plan/s8/video/narration.md` and
  `plan/s8/video-raw/audit.md`. No video, PNG or other binary.
- **Commits:** one commit, `docs: 1080p raw material and a narration script for the demo video`. No
  AI attribution, no trailer.
- **Process limits:** do not push; never edit or delete TASK.md; no stash, no rebase, no worklog
  entries.
- **Processes:** stop every vhs, ttyd, Chromium and ffmpeg you started, and check by process list
  that they are gone.
- **Gates:** `./check` and `python3 -B tests/run_parallel.py`.
- **Report:** reply with the length, sizes and file list of `raw/`; the narration word count and
  read length; what you looked at; and anything blocked.

---

## Revision 1 (author, after `critique.md`, verdict accept with changes; this section wins)

1. **Build output.** `record.sh build` writes only into `raw/`. Remove the line that writes
   `say-once-demo.mp4`. Say in the header that the 2:47 placeholder came from commit 884a2fc's
   tapes.
2. **Pop-up.** For every slash command (scene 6 `/say-once:unblock`, the new scene 5 shot), the
   order is `Hide`, `Type`, `Enter`, the wait for the answer, then `Show`. Do not use Escape.
   Confirm on frames that the command shows in the transcript afterwards and that no frame shows
   the list.
3. **The rules shot** is the second answer in its session: use the two-answer wait from scenes 2
   and 6. Re-recording scene 5 means recording scene 1 first.
4. **Task files.** `plan/s8/demo-video/TASK.md` and its audit are not on origin/main. Read them at
   `/home/raoni/projects/say-once/plan/s8/demo-video/TASK.md` (read-only) and in the commit history
   of `docs/video/tapes` (the audit landed with #115:
   `git show origin/main:plan/s8/demo-video/audit.md`).
5. **Blank lines.** Re-check the blank-line count in scenes 3, 5, 6 and 7 against the new crop.
6. **Size math.** Write it in record.sh: Width 1920, Height = 1080 - band + crop, crop even. Choose
   a caption band and caption font size that are proportionate at 1080p (about 70 px band, 28 px
   text).
7. **Calm ends.** Clips get frozen calm frames with `tpad=start_mode=clone` and
   `stop_mode=clone`, about 1 s at each end. `Set CursorBlink false` is allowed.
8. **Clip names.** `1-remember`, `2-bring-back`, `3-end`, `4-learn-from-failures`,
   `5-keep-short`, `6-block`, `7-secrets` (`.mp4`).
9. **What differs.** The audit lists what differs per scene from the placeholder take.
10. **Over 3:00.** If the 1080p video runs over 3:00, shorten the holds at the end of scenes first,
    then the title and close cards (minimum 4 s). Never cut a scene's content.
11. **Frames.** Check one typing stretch at 1920 wide for dropped or doubled frames, and say what
    you found.

---

## Revision 2 (author, after the independent frame review: clean; narration fixes; this section wins)

Change only `plan/s8/video/narration.md`. No re-recording and no tape change.
1. 02:34.0: "...finds nothing, so say-once did not save it." Do not claim it was never stored
   anywhere: the grep skips `.git` and `.claude`, and Claude keeps the key for the session.
2. Move the 00:59.0 row's start to 00:59.8, and the previous row's end to match.
3. 01:37.5: "a single rule line", not "a single line".
4. 02:17.5: do not claim typing that is cut. Use "With slash unblock and a reason, ...".
5. 00:38.0: "cites the saved rule", not "quotes".
6. 01:17.0: say that after the refusal Claude runs `npm run lint` again and it fails. 02:25.2: name
   the Stop hook note briefly, or say nothing false about it.
Keep the total about 380-420 words and update the count. Amend nothing: make a new commit,
`docs: narration matches the 1080p take`. Update the audit. No push.
