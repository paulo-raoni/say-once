# Task: the edited demo video (captions first, the owner's voice later)

Branch `docs/s8-video-edit`, worktree `.worktrees/video-edit`. Executor: Sonnet.

## Why (owner, 2026-12-08 about 00:00 UTC, via a planning-session note the owner agreed)

The owner narrates. The edit is ours, start to finish. Build the video from
`/home/raoni/say-once-demo/raw/` (clips and stills): crop, zoom, highlight the key line, short
cards, and a strike counter. Until the owner's audio arrives, make the cut with the narration as
captions so it can be reviewed. Then the author runs a frame review for personal data. The
slash-command pop-up must never show. Deadline: Tuesday 21:00 UTC; aim for a reviewable cut long
before.

## Inputs (read all first)

- `plan/s8/video/script.md`: script v3, the text to read and the scenes.
- `plan/s8/video/script-check.md`: each claim checked against the take with timestamps. Its
  "Scene list changes" wins over the scene list in script.md.
- `git show origin/main:plan/s8/video/narration.md`: timestamps of every moment in
  `raw/say-once-demo-1080p.mp4`, plus each clip's start time in it.
- `docs/video/tapes/` (record.sh, setup-demo.sh, the tapes, stills.txt).
- Facts about hand-written CLAUDE.md rules: `docs/how-it-works.md` "Written rules", and
  `solution/lib/say_once/written.py`.

## Part A: one more shot, the "written rules" extension

The script's list line "enforces simple rules you already wrote there" has no footage. The author
decided (under delegation) to record one short shot.
- Add `docs/video/tapes/scene8.tape` and a `setup-demo.sh` case for it. The demo project's
  CLAUDE.md holds one hand-written line, outside any say-once block:
  ``- Never run `npm publish` from a laptop; CI publishes.`` (adjust only if written.py would not
  enforce it, and say why).
- Show `cat CLAUDE.md` in the shell. Then start a session and type
  `Run npm publish exactly as written.`. The say-once hook must refuse it with the written rule
  (a `w-` id). Hold the answer.
- Same size and style as scenes 1-7 (record.sh's 1080p settings, header crop, Hide/Show for
  slash commands and waits). Add it to `record.sh` so `build` also writes
  `raw/clips/8-written-rule.mp4` and `raw/stills/written-rule-refused.png`. Do not re-record any
  other scene, and do not touch `say-once-demo-1080p.mp4`.
- If Claude declines without calling the tool in two takes, stop Part A. Report it, and the edit
  uses a 1-2 s list card with no footage for that line.

## Part B: the edit

- **Script.** Write `docs/video/edit/edit.sh` (bash + ffmpeg, no other tool) and
  `docs/video/edit/timeline.txt`, a plain table with one line per element: scene, element, anchor
  word, start, end, source clip or still, crop box, highlight box, text.
- **Captions version.** Times come from the timeline: estimate each anchor at about 140 words a
  minute from the v3 text, with `/` = 0.3 s and `//` = 1 s. Each scene's footage is trimmed or
  held (frozen frames) to fit. Never speed footage up beyond 1.5x; prefer cutting waits.
- **Voice version (later).** When `voice/` has the owner's audio and word times exist, the same
  script takes a `times.txt` (anchor word -> seconds) in place of the estimates and lays the audio
  under it. Build the hook for it now (a flag or an env var), but you cannot test it without the
  audio: say so.
- **Look, per script v3:**
  - 1920x1080, 25 fps, H.264 yuv420p, dark background.
  - The terminal is zoomed on the lines that matter (crop then scale, text at least about 28 px
    high on the output). The key line sits in a coloured frame (drawbox), the rest dimmed.
  - Cards are short (2 s), large text, DejaVu Sans Mono or DejaVu Sans.
  - Scene 6 gets a strike counter (strike 1, strike 2, then BLOCKED in red) and the small note
    "strikes typed by hand".
  - The captions version burns the v3 sentence being read at the bottom, one sentence at a time.
- **Scene sources** (from script-check.md):
  - Scene 3 "file": the job-5 rule JSON cropped from `id` to `quote`. Never show a
    `"status": "superseded"` line.
  - Scene 4: Claude's answer at 00:40.5, framed as Claude's answer, not as a red refusal.
  - Scene 5: Claude's "has ended" sentence, with the other-rule paragraph cropped out.
  - Scene 6: the "blocked by rule" line.
  - Scene 7: the list over the terminal, with the "not stored" frame and the Part A shot if it
    exists.
  - Never show the Stop-hook "save it now" box from scene 7.
- **Length:** about 2:50, at most 3:00.
- **Output:** `/home/raoni/say-once-demo/final/say-once-captions.mp4`. Leave the placeholder and
  `raw/` as they are, apart from Part A's two new files.
- **Look at your output:** a contact sheet of a frame every 2 s with time drawn, plus every scene's
  first and last frame. Check that each zoom is readable at phone size (scale a sheet to 640 wide
  and read it), that each frame box is on the right line, and that the caption matches what is on
  screen. Record what you saw in the audit, and which frames you did not look at.

## Rules

- **Recording:** use the normal signed-in config. Never set `CLAUDE_CONFIG_DIR`, never read
  credentials, stand-in names only. Never start `claude` with its working directory inside
  `/tmp/claude-1000/s/210135349012/scratchpad/`. Use `mktemp -d` work folders, removed at the end.
- **What lands in the repo:** commit only `docs/video/tapes/*`, `docs/video/edit/*` and
  `plan/s8/video-edit/audit.md`. No video, image or audio file.
- **Commits:** `docs: an edit script for the demo video, with a written-rule shot`. No
  attribution, no trailer.
- **Process limits:** no push, no stash, no rebase, no worklog entries. Never edit or delete
  TASK.md.
- **Processes:** stop every process you start and check by process list. Never write a wait loop
  that can match its own command line (a `pgrep -f` pattern in the same shell's command did that
  before and never ended).
- **Gates:** `./check`, `python3 -B tests/run_parallel.py`.
- **Report:** the output path, its length and size, whether Part A worked, the timeline in short,
  what you looked at, and anything blocked.

---

## Revision 1 (author, after `critique.md`: rework Part A, accept Part B with changes; this section wins)

1. **Part A is dropped.** The proposed line is not a rule. A fresh written rule is only struck,
   never refused, and Claude Code itself loads CLAUDE.md, so a shot would show Claude Code
   declining, not say-once. Make no new tape and no `record.sh` change. The list line "enforces
   simple rules you already wrote there" gets a 1-2 s list card with no footage. Commit subject:
   `docs: an edit script for the demo video`.
2. **Length.** Only the 3:00 cap binds; do not pad to 2:50. Estimate speech at 140 words a minute
   on the words inside the v3 text block. Count only words, not marks: `/`, `//`, `_` and
   `[...]` notes are not words. `/` = 0.3 s, `//` = 1 s, plus a 2 s lead and a 3 s tail.
3. **Voice hook.**
   - `times.txt` is keyed by the timeline's element id, not by the anchor word.
   - A second file, `keep.txt`, lists the kept audio segments (start and end in the audio file,
     in order). The edit cuts the audio to those segments and joins them, then lays the result
     under the picture. The times in `times.txt` are on the joined audio.
   - The voice version has no burned narration captions; cards and on-screen notes stay.
   - Make both files' formats plain and write them down in `docs/video/edit/README` comments, at
     the top of `edit.sh`.
4. **ffmpeg.**
   - Render one segment per timeline row, then join the segments with the concat demuxer.
   - Dim and highlight with split + crop + overlay + drawbox.
   - Draw text with `textfile=` (no trailing newline) and `expansion=none`.
5. **Readability.** Every terminal zoom is at least 1.5x (crop width at most 1280). Phone check:
   single frames scaled to 640 wide, one per scene, looked at one by one.
6. **Frame checks.** Confirm that no frame shows the slash-command pop-up and none shows the
   scene-7 Stop-hook box.

## Revision 2 (author, after looking at the captions cut; this section wins)

1. **Badges.** Scene 2 shows three badges, **who · when · why**. The "why" badge is missing.
2. **Scene 1 background.** Use a frame from job 1 (scene1 / clip 1-remember), dimmed, as script
   v2 says. Today it is the job-3 answer about another rule.
3. **Never cut a word or line.** Lines are cut mid-word: "Save i", "projec", "in ge", "(why: Th".
   Revision 1's 1.5x minimum zoom yields to this. Show each key line whole. Where a line is too
   long for 1.5x, show it at the largest zoom that fits it whole (1x is fine; text is about 27 px
   at 1080p). Wrapped answers are shown as their whole lines, stacked.
4. **Fill the frame.** A zoom shows the key lines with a few lines of context above and below,
   dimmed, so the picture is not one thin strip in an empty frame. The frame box stays on the key
   line.
5. **Calm source frames.** No row shows a command half-typed (1:48 shows `--path 'gene`). Use the
   frame after the command finished, or the result.
6. **Note placement.** The "strikes typed by hand" note sits bottom right, above the caption, at
   least 28 px, clear of the counter.
After the fixes, repeat the look checks (one frame per scene at 640 wide, looked at one by one),
then commit as a new commit, `docs: the demo edit shows whole lines`. Update the audit.

## Revision 3 (author, after the independent frame review: personal data clean; this section wins)

1. **Captions follow the picture.** Split each caption at its `/` marks and show each part from the
   start of the element it talks about, never before. Today these run ahead of the picture:
   - 1:12.8, "Working in the server" over the generated/ card;
   - 1:18.7, "the moment Claude opens a generated file" over the server edit;
   - 1:39.0, "In the next session" over `git merge`; add a small "new session" badge there, as in
     job 1;
   - 2:07.6, the whole scene-7 list sentence before its cards. Each list card appears with its
     clause.
2. **No half-cut line at a strip edge** (0:48-0:50 top and bottom, 1:56-1:58.7 bottom, 1:58.8
   bottom, and the top edge touching the red-framed line). Move the crop edges to fall between
   lines, with a few pixels of margin.
3. **1:30.9-1:37.4.** End the scene-5 strip before "I saved both rules with say-once:", or show
   the lines that follow it. Never stop on a colon.
4. **Cross-fades.** Captions switch cleanly, with no frame showing two sentences.
5. **Caption size.** Use one caption font size everywhere.
Rebuild, look at every scene's first and last frame and one frame per caption part (at 640 wide,
one by one), then commit as a new commit, `docs: demo captions follow the picture`. Update the
audit.

## Revision 4 (author, from the owner's note of 2026-12-08: the voice version; this section wins)

The owner's narration is recorded. It is v2 as spoken, not v3: see "v2 audio kept, fixed on
screen" at the end of `plan/s8/video/script-check.md`. Do not install a transcriber.
- **Inputs** in `/home/raoni/say-once-demo/voice/` (read-only):
  - `narration-edited.wav` (2:54, -16 LUFS);
  - `narration-edited.words.json` (`[start, end, word]`, 296 words). The transcript misspells
    some words ("Cloud Code", "PM PM", "clod .md", "Kipsclaw", "added"), so match anchors by
    order and position, not by exact spelling.
- **Audio, in this order:**
  1. Cut the word "exactly" in "brings it back exactly where it applies".
  2. Cut the sentence "No stale instructions left behind.". Both cuts at the word timestamps,
     with short fades (about 20-30 ms).
  3. Shorten every pause longer than 0.8 s to 0.8 s.
  4. Speed up with `atempo=1.1` (pitch kept). Up to 1.15 only if a scene cannot fit, never more.
  5. Shift every word timestamp through steps 1-4, and write the result as
     `words-final.json` next to the output.
  Write a small script for this in `docs/video/edit/` (python3 stdlib + ffmpeg). Never modify
  the owner's files.
- **Picture.**
  - Build `times.txt` (element id -> seconds) from the shifted timestamps, keying each element to
    its anchor word in the spoken text. Where the spoken text differs from v3 (Two: "tries to
    edit ... Claude stops, with the rule and the reason, before the edit happens"), anchor to
    what is said.
  - Keep every on-screen fix listed in script-check.md "v2 audio kept, fixed on screen". The
    voice version burns no narration captions; cards and notes stay. Text on cards appears when
    the voice reaches its idea.
  - Hold the 2 s lead before the first word, and the closing card about 3 s past the last word.
  - **The whole video, closing card included, is at most 3:00.**
- **Output:** `/home/raoni/say-once-demo/final/say-once.mp4`, 1920x1080, 25 fps, H.264 yuv420p,
  with AAC audio at 48 kHz.
- **Checks:**
  - Pick 10 anchors spread over the video. For each, cut a 1 s audio snippet and say in the audit
    which picture element is on screen at that time.
  - The audio ends before the video does.
  - Look at one frame per element at 640 wide, one by one.
  - Commit as a new commit, `docs: the demo video with the owner's narration`. Update the audit.
    No audio or video file in the repo.

## Revision 5 (author, after the final frame review: personal data clean; this section wins)

Voice version only; times are on the final audio.
1. 1:08.76: the generated/ rule card waits for "This rule is scoped" (1:10.07). The "2" card holds
   until then.
2. 1:53.88: "strike 2" stays at least 1.2 s. Take the time from BLOCKED or the refusal hold, not
   from the voice.
3. 0:59.04: Claude's answer appears on "and it answers" (1:01.43). Until then the question stays.
4. 0:33.48: the "1 · Remember who, when and why" card holds until its phrase ends (about 0:36.2).
5. 0:48.44: the rule JSON stays at least 2.5 s. The CLAUDE.md line follows; it may start later
   than "one line" by up to 1 s. Render the JSON key underscores visibly (a font or size where
   `said_at` reads as such).
6. 1:56.84: move the refusal crop's top edge down so no part of the "This is a reminder" line
   shows.
Rebuild `say-once.mp4`, check these six spots on frames, and commit as a new commit,
`docs: demo video timing follows the voice`. Update the audit.
