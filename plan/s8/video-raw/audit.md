# Audit: 1080p raw material (docs/s8-video-raw)

Per TASK.md and Revision 1. Nothing binary is in the repo; the material is in
`~/say-once-demo/raw/`. The 2:47 placeholder `~/say-once-demo/say-once-demo.mp4` was not touched
(same size and time stamp as before; `record.sh build` no longer has a line that writes it).

## Result

- `raw/say-once-demo-1080p.mp4`: 1920x1080, H.264, yuv420p, 25 fps, 02:50.8, 3.65 MB, captions on.
  4271 frames in 170.84 s, so no frame lost over the whole file.
- `raw/clips/`: `1-remember`, `2-bring-back`, `3-end`, `4-learn-from-failures`, `5-keep-short`,
  `6-block`, `7-secrets` (.mp4), all 1920x1080, 15 to 32 s, no caption band (the band area is the
  background colour), 1 s of frozen first frame before and 1 s of frozen last frame after.
- `raw/stills/`: 1920x1080 PNGs, no band: `rule-saved`, `rules`, `claude-md-one-line`, `refusal`
  (the block in scene 6, with its reason), plus extras `unblock-in-transcript`, `secrets-refused`,
  `secrets-not-stored`. The frame times are in `docs/video/tapes/stills.txt` (they belong to this take).
- Header crop re-measured at FontSize 27 on a first frame of Claude Code 2.1.337: header text ends at
  about y=185, crop 200 px (even). 1010 px picture + 70 px caption band = 1080. Caption 28 px text.
  The `record.sh` comment and size math are updated. Claude Code updated itself to 2.1.339 in the
  middle of scene 1 (visible only in the cropped header); the crop still holds.
- Over 3:00: the first build was 3:04.9. Per Revision 1 item 10 I cut the hold at the end of each
  scene from 4 s to 2.5 s (captions.txt), nothing else; title and close cards stay 7 s.
- Narration: `plan/s8/video/narration.md`, 413 words, about 2:45 at 150 words a minute. Revision 2 fixes applied after the independent frame review: secrets row no longer claims the key was stored nowhere (the grep skips .git and .claude, and Claude keeps the key for the session), the 00:59.8 start, "a single rule line", the unblock row no longer claims typing that is cut, "cites" the rule, the scene 4 row says Claude runs npm run lint again and it fails, and the secrets row names the Stop hook note.

## What differs from the placeholder take (item 9)

- All scenes: 1920x1080, FontSize 27, cursor blink off, a 1 s still hold after the first Show, so each
  scene opens on a still screen. Replies differ as usual.
- Scene 1: Claude saved the rule and wrote CLAUDE.md as before. Scene 2: Claude cited the saved rule
  and offered three ways forward (the first take of this run asked with a pick-list instead and the
  tape timed out, so scene 2 was recorded again). Scene 3: both rules saved again; Claude also noted
  that the second rule still points at a CLAUDE.md that does not exist. Scene 4: the hook stopped the
  first `npm run lint` with the saved reason; Claude then ran it because it was asked for exactly that
  command (so the caption "refused next session" is true for the first attempt only). Scene 5: new
  `/say-once:rules` shot, second answer in its session, waited with the two-answer wait. Scene 6: the
  write was blocked, `/say-once:unblock` typed under Hide, the write then went through.
  Scene 7: Claude kept the key for the session, did not save it, said it is a credential.
- Blank lines before the shell stretches of scenes 3, 5, 6, 7: 9 became 6 (a first try at 5 put the
  text at the very top edge of the crop; at 31.5 px a line, 6 gives about 80 px of room).
- Slash commands (scene 5 rules, scene 6 unblock): order Hide, Type, Enter, wait for the answer, Show;
  no Escape.

## What I saw

- Contact sheets of the final 1080p video, one frame every 2 s with the time drawn (4 sheets, 85
  frames): title, all seven scenes and the close card. Contact sheets of every clip (frames at 0, 0.8,
  1.4 s and at the end minus 1.4, 0.8, 0.1 s): first and last frames are still in all seven (identical
  triplets). The six stills viewed full size in one sheet, and the secrets still at 720p.
- Slash-command pop-up: I viewed 4 frames a second across the unblock stretch of scene 6 (18 to 22 s)
  and the rules stretch of scene 5 (4 to 9 s): no list on any of them, and the command shows in the
  transcript afterwards (`/say-once:rules`, `/say-once:unblock ...` on the grey line). Because both are
  typed while recording is hidden, the typing itself is not in the file at all. I did not view every
  frame.
- Personal data: on what I viewed I saw only Ana Souza, `/tmp/demo.*` paths and the stand-in key
  `PAYKEY-...`; no email, plan name, user name or `/home` path (the header is cropped). I did not view
  every frame; the author runs the frame-by-frame review.
- Typing stretch (item 11): 8.0 to 12.5 s of the 1080p video, scene 1: 113 frames at 25 fps with no
  gap in the time stamps; 110 distinct frames, one run of 3 equal frames, so 2 repeated frames in 4.5 s.
  vhs types a character every 25 ms against a 40 ms frame, so 1 or 2 characters appear per frame; that
  is how the typing looks, not a drop. No dropped frame found.

## Not looked at, not verified

- Frames between the sampled ones (every 2 s, and 4 per second in the two pop-up stretches).
- That a take repeats: replies vary, the first scene 2 take failed the wait.
- Gates: `./check` all good; `python3 -B tests/run_parallel.py` 64 modules, 1413 tests, 0 failures (2 skipped, not mine).
- Side effect: each demo folder was trusted once in the user-level Claude state for `/tmp/demo.*`;
  not touched. I unpacked libnss3 and libnspr4 from the Ubuntu archive into a scratch folder for
  Chromium (removed at the end).
