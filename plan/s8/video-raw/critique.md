# Critique: plan/s8/video-raw/TASK.md

Verdict: **accept with changes**. Findings 1 to 4 must be fixed before dispatch; 5 to 11 are
smaller and can be fixed in the same edit.

Checked: every tape, `record.sh`, `setup-demo.sh`, `captions.txt`, `title.txt` and `close.txt` on
origin/main; `plan/s8/demo-video/audit.md` on origin/main; `plan/s8/demo-video/TASK.md` in the main
checkout; README's six-jobs table; `solution/commands/rules.md`; the work log entry `7862cb0`; vhs
v0.12.1, ffmpeg 8.0.1 and ttyd are installed (the vhs binary has `Hide`, `Show`, `Padding`,
`CursorBlink`, `Wait`). I ran no vhs and no Claude Code. The claims about what Claude Code draws (the
pop-up, the start header, the echo of a slash command) could not be checked without a recording, so
they are open questions for the executor's frames.

## Must fix

1. **Step 4 contradicts itself on the placeholder.** It says "The 1000x804 placeholder build stays as
   it is" and "Never overwrite `$HOME/say-once-demo/say-once-demo.mp4`". But today `record.sh build`
   writes exactly that file (`"$out/say-once-demo.mp4"`, line 56), with a 146 px crop and
   `s=1000x804` cards. Once the tapes are 1920 wide, that path makes a broken file in the placeholder's
   place. Say instead: `build` writes only into `$out/raw/`; the old output line and the 1000x804
   cards are removed; the `record.sh` header says the 2:47 placeholder came from the tapes as of
   origin/main `884a2fc` and can no longer be rebuilt from this version.

2. **The slash-command fix as worded can still show the pop-up.** "Wrap the typing of every slash
   command in `Hide`/`Show`" reads as Hide, Type, Show, Enter. In Claude Code the matching list
   stays open while the input is a bare command such as `/say-once:rules` (no arguments), so the
   first frames after `Show` would still show it. Tell the executor exactly: `Hide` before the
   `Type`, then `Enter`, then the `Wait+Screen` for the answer, and `Show` only after it. The viewer
   then sees the command in the transcript echo and the answer, not the typing. Whether Claude Code
   echoes the command is not checked here: the executor confirms it on the frames just after each
   `Show`. This affects scene 6 (`/say-once:unblock`, typed on screen today) and the new scene 5
   shot. Do not suggest Escape to close the list: in Claude Code, Escape can also clear the input.

3. **The new `/say-once:rules` shot needs the second-turn wait.** It is the second turn in the
   scene 5 session, so the yarn answer's `done m:ss` is already on screen. A plain
   `Wait+Screen /done \d+:\d+/` returns at once. It must use the two-match form that scenes 2 and 6
   use, `/(?s)done \d+:\d+.*done \d+:\d+/`. Also say that re-recording scene 5 means recording scene
   1 again first, as `record.sh`'s header says, since 5 continues 1's project.

4. **Step 1 points at a file that is not on origin/main.** `plan/s8/demo-video/TASK.md` is untracked
   in the main checkout (`?? plan/s8/demo-video/`), so it is not in a worktree made from origin/main
   (C-48). Give its absolute path in the main checkout to read only, or copy in the few lines that
   still matter. Most of Revisions 1 and 2 is already in the tapes; what still matters is: at most
   3:00, no video in the repo, stand-in data only, `LD_LIBRARY_PATH` never written into a tape, and
   an even crop height.

## Smaller

5. **The shell scenes' blank lines must clear the new crop.** Scenes 3, 5, 6 and 7 run
   `clear; printf '\n' x9` so that shell output starts below the cropped header band. Today that is
   9 x 15 px plus padding, which clears 146 px. At FontSize 26-28 the crop will be about 250-270 px,
   so the count must be checked again on a shell frame and raised if it falls short, or the first
   typed command is cut off. The task should say so.

6. **Write the size math down, and settle the caption band at 1080p.** Output size is the tape's
   Width x Height: the old build was Height 900 - crop 146 + band 50 = 804, which confirms it. So
   set Width 1920 and Height = 1080 - band + crop, and keep the crop even. "Captions as now" leaves
   the band at 50 px and the text at fontsize 20, which is proportionally about 25% smaller at
   1080p. Choose the band and font size, for example 70 px and 28. Clips and stills use the same
   band height as plain padding. Changing the terminal width may also change Claude Code's start
   header layout, which the step-2 re-measure covers.

7. **Clips need a frozen first frame.** Every scene's first frame after `Show` is followed at once
   by typing, so there is no calm second at the start. Say how: ffmpeg
   `tpad=start_mode=clone:start_duration=1` (and `stop_mode=clone` at the end, as now). Consider
   `Set CursorBlink false` in the tapes so held frames really are still. It is optional.

8. **Name all seven clips.** Only `1-remember` and `6-block` are named. List all seven so the
   executor does not invent names, for example `2-bring-back`, `3-end`, `4-learn`, `5-short`,
   `7-secrets`.

9. **The "Why" quote is not verbatim, and "re-rendered" needs one honest line to the owner.** The
   work log entry (`7862cb0`) holds a paste summary drafted by a planning session ("the recording at
   1920x1080"). It does not hold the owner's own words, and it does not say "the same recording". Say
   "from the work log's summary" rather than "verbatim".

   On substance, the author's decision is sound. The literal "same recording re-rendered at
   1920x1080" cannot be made well. The 2:47 video is 1000x804 (about 1.24:1), so upscaling gives
   blurred text in a 1343x1080 picture with side bars, not a 1920x1080 picture. The new take differs
   in more than resolution: the replies change, there is a new `/say-once:rules` shot, and the
   `/say-once:unblock` typing is no longer visible. The owner must hear this in one plain line
   (O-09) with the delivery: "The 1080p video is a new take from the same scripts, not the old one
   scaled up, because scaling would blur and box it; the replies differ a little." Ask the executor
   to list per scene what differs from the placeholder, so that line is true.

10. **Length is tight.** 2:47 now, plus the `/say-once:rules` shot (about 6-8 s) and its caption
    hold, comes close to the 3:00 limit. The task should say what gives way if it runs over, for
    example a shorter final hold on scene 5's `grep` or shorter end pads.

11. **Watch for dropped frames at the larger size.** vhs captures a 1920 x ~1300 canvas through
    headless Chromium, which is heavier than 1000x900. The contact sheets in step 6 should also look
    at a typing stretch for skipped or duplicated frames. This is a note, not a requirement.

## Scope

Nothing is built beyond the ask. The `/say-once:rules` shot is needed for still 3 (no scene shows
it today). The pop-up fix removes this machine's own command names, a privacy defect. The 1080p
title and close cards are needed so the whole video can be joined with `-c copy`. The narration's
list of clip and still times is a small help that serves item 4. Committing the audit departs from
canon C-07 but follows this repository's own practice (83 audits on origin/main), so it is not a
finding.

## Checked and true

- vhs v0.12.1: `Hide`/`Show`, `Set Width/Height/FontSize/Padding/CursorBlink`, `Wait+Screen` with
  regex (already used by the tapes). ffmpeg 8.0.1 has `crop`, `pad`, `tpad`, `drawtext`, `tile` and
  PNG output, so clips, stills and contact sheets work as described.
- The scenes map to the jobs as stated: README's table, rows 1-6, matches captions 1-6, and scene 7
  is secrets.
- `/say-once:rules` exists (`solution/commands/rules.md`). Scene 5's allow list (`Bash(*say-once*)`)
  and acceptEdits cover its Bash call. The command line on screen shows a `/tmp/demo-plugin.*`
  path, which is fine.
- `.worktrees/` is gitignored.
- 380-420 words is about 2:45 at about 150 words a minute.
