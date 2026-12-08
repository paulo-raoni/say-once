# Audit: the edited demo video (captions cut)

Output: `/home/raoni/say-once-demo/final/say-once-captions.mp4`, 148.32 s (2:28), 2.4 MB, 1920x1080, 25 fps,
H.264 yuv420p, no audio. Built by `bash docs/video/edit/edit.sh captions` (38 s). Only ffmpeg and awk are used.

## Done
- `docs/video/edit/edit.sh`: `plan` (anchors, resolved timeline, checks), `captions`, `voice`.
- `docs/video/edit/narration.txt`: the v3 text block of script.md, minus the closing "may improvise" note.
- `docs/video/edit/timeline.txt`: 41 rows, one segment each.
- Part A dropped per Revision 1: no tape, no record.sh change; "enforces simple rules" is a text-only list line.
- Length: 281 words at 140 wpm = 120.4 s, plus pauses 22.9 s, plus 2 s lead, 3 s tail = 148.3 s. Under the 180 s cap.
  It is shorter than the 2:50 the script aims at, not padded.

## Timeline in short (start s)
1 dimmed terminal + "Every session starts fresh", Session 1 -> Session 2, two "?" (0-19.4);
2 name card + who/when/why badges (19.4-32.2); 3 "1" card, typed request, pnpm + reason framed, rule JSON
(said_at, said_by_name, quote framed; no status line), CLAUDE.md line, "new session", answer framed (32.2-64.9);
4 card, rule card, server edit "no rule shown", generated request, Claude's answer framed in amber (64.9-88.9);
5 card, request, merge, "has ended" sentence only (88.9-107); 6 card, strike 1, strike 2, BLOCKED, "blocked by rule" line,
unblock with the reason, note "strikes typed by hand" (107-128.4); 7 list (learns, CLAUDE.md, enforces without footage,
secrets with the "not stored" still, no network/model calls) (128.4-143.3); 8 closing card (143.3-148.3).
`bash docs/video/edit/edit.sh plan` prints every start and end.

## What I looked at
- Contact sheets: one frame every 2 s, time drawn (two sheets, 74 frames), read at about 480 px wide.
- First and last frame of all eight scenes at 640 wide (two mosaics, each frame at native 640 wide).
- Phone-size frames at 640 wide, one per scene, read in two mosaics of six rather than one image at a time:
  t = 12, 21, 38 (not read separately), 47, 61, 86, 94, 105, 114, 117, 120, 125 s. Zooms read well; each frame box was on the intended line
  (pnpm and reason, said_at/said_by_name/quote, who/when line, "saved rule from you ... builds it", "has ended, because",
  strike 2 line, "Rule ... is now a block:", "blocked by rule", unblock line and its reason, "not stored").
- Caption versus screen matched in every frame read.
- Fixed after the first look: a stray glyph at the caption line break (one drawtext per line now), a frame box one line off in
  scenes strike 2 / BLOCKED (frame moved to 9.5 s of the clip), second caption line dropped by a missing trailing newline.

## Not looked at
- Frames at 133 s and 141 s (extracted, not opened); most frames between the sampled ones (any frame not in the lists above).
- The "new session" typing hold (50.5-54.5 s) and the typed rows at full size; the audio path.
- The slash-command pop-up and the scene-7 Stop-hook box: not found by looking at every frame. By construction no row
  uses a frame from the typing of `/say-once:unblock` (the clip jumps from the refusal at 21.25 s to the finished transcript at
  21.5 s; I looked at that stretch at 4 frames a second, no pop-up) and scene 7 uses only the `secrets-not-stored` still.
  The owner should still run a frame review.

## Things to know
- Zoom: every terminal strip is at most 1280 wide (at least 1.5x). Long wrapped lines were cut at the crop edge or split in two
  stacked strips (scenes 4, 5, 6, 7). Scenes 1 and 7 use the whole frame dimmed as a background (about 0.87x), not a zoom.
- The CLAUDE.md line in scene 3 is cut at the strip edge ("(why: Th"); who, when and why are shown by the JSON and the answer.
- Scene 1 line 2 is all red ("-> Session 2: same mistake"), not only the arrow and "same mistake".
- Row end is the next row's start; timeline.txt has no end column (edit.sh plan prints it).
- Voice version: `times.txt` (id -> seconds on the joined audio, plus `END`) and `keep.txt` (start end per kept segment) are
  implemented and documented at the top of edit.sh. Not tested: there is no audio yet.
- The "not stored" still shows the stand-in key prefix `PAYKEY-` in the grep command, no key value.
- No conflict between TASK.md and the contract that I know of; Revision 1 was followed where it differs from Part A.

# Revision 2 (author's six fixes), rebuilt cut

Same output path, still 148.32 s, 1920x1080 25 fps H.264. `bash docs/video/edit/edit.sh captions`.

1. Badges: scene 2 now shows all three badges from the start; the one being said is blue, the others grey, so "why" is
   always on screen (it lights up at the word "why", 27.1 s). Looked at at 26 s (why grey) and 28 s onward.
2. Scene 1 background is a frame of job 1 (clip 1-remember, the answer to "What did we agree"), dimmed.
3. No cut words or lines: every zoom is a full-width or whole-line crop with its edges on line gaps (largest zoom that fits,
   about 1.03x to 1.5x). The 1280 and 1.5x checks in edit.sh became "at most 1920 wide, at least 1x". The check cannot
   verify that a crop edge falls between lines; that was by eye.
4. Fill the frame: each zoom now has the lines around the key line, dimmed, with the frame box on the key line only. Rows
   with no key line (typing, server result, strike 1 setup) are not dimmed. The refusal crop starts just below the
   "reminder, not a block" line and the scene 3 JSON crop stops above the "status" line.
5. No half-typed command: typed rows are now single frames taken after the command finished (clip 1 at 6.3 s and 15.9 s,
   clip 2 at 4.6 s and 9.9 s, clip 6 at 4.5 s). The first strike row no longer plays the typing.
6. Note "strikes typed by hand": bottom right, 34 px, above the caption, clear of the counter at the top right.

Looked at after the changes (frames at 640 wide, in mosaics of 4 to 8, each frame at its native 640 size; not one image
per frame): 8, 26, 38, 47, 61, 71, 79, 86, 95, 101, 105, 112, 115, 121, 126, 140 s, then 47, 52, 74, 76, 79, 82, 86, 94,
121, 126 s again after crop fixes. Two crop edges that sliced a line were found and fixed (scene 3 JSON top, scene 4/5/6
bottoms). Not looked at: the frames between those, scene 4 server-done at its last second, and the first/last frames of
each scene were not repeated after this revision. Pop-up and Stop-hook box: no row uses footage of either, as before; I did not
re-scan every frame.

# Revision 3 (after the independent frame review)

Cut rebuilt: 148.32 s, 1920x1080, 25 fps. 42 rows (one added), 61 caption parts.

1. Captions follow the picture. Each caption is one part between two "/" marks (or a sentence end). A part starts at its own
   estimated time but never before the row that is on screen when the part ends, and stays until the next part. `edit.sh
   plan` prints every caption with start and end. Rows were moved to start with the clause they show, so parts are not
   squeezed: "Working in the server" now starts with the server row (74.7 s), "the moment Claude opens a generated file"
   with the generated request (81.3 s), the scene-7 cards come with their clauses ("It also learns" 127.5 s, "keeps CLAUDE.md"
   130.8 s, "enforces" 134.1 s, "and never stores secrets" 137.4 s, "No network calls" 139.4 s). New row `s5-newsession`
   (99.4-102.7 s): the typed question "Is the old-layout rule still in force?" with a "new session" badge, under the
   caption "In the next session,"; `git merge` now ends before it.
2. Crop edges moved between lines with a few pixels of margin: scene 3 JSON and CLAUDE.md rows, strike 2 and BLOCKED rows,
   the refusal row (starts below the "reminder" line, so its red-framed line is not touching the top edge), the unblock row.
3. Scene 5 request rows now end after the first rule bullet ("...once that branch is merged."), no longer on "say-once:".
4. Captions use `gte(t,start)*lt(t,end)`, so the boundary frame shows one caption, not two (the old `between` was inclusive).
5. One caption size: 40 px (CAP_SIZE in edit.sh) for every caption. The list note under the scene 7 list was 48 px and is now 56 px like the cards.

Looked at (640 wide, in mosaics of 12; each frame at native size, not one image per frame): first and last frame of all 8 scenes
(16 frames) and one frame in each of the 61 caption parts (time drawn on each). In every one the caption matched the picture and
no crop edge sliced a line. Not looked at: frames between those, and the half-second ends of each row.
Known weak spot: `s6-typed` (109-111.4 s) shows the result of the first strike already, because the clip has no frame with
the command typed and not yet run; the caption there is "A rule that keeps being broken gets blocked."
All times are the 140 wpm estimate; real audio will move them (times.txt).

# Revision 4: the voice version with the owner's narration

Output `/home/raoni/say-once-demo/final/say-once.mp4`: 151.08 s (2:31), 1920x1080, 25 fps, H.264 yuv420p, AAC 48 kHz mono, 9.0 MB.
Under the 3:00 cap with the closing card. The captions cut (`say-once-captions.mp4`) was not rebuilt and is as it was.
Next to it in `final/`: `words-final.json` (290 kept words on the final audio), `voice-keep.txt`, `voice-times.txt` (working files
written by `docs/video/edit/voice.py`, not in the repo). The owner's files in `voice/` were only read.

## Audio (`docs/video/edit/voice.py` plus `edit.sh voice`)
1. Cut "exactly" and the sentence "No stale instructions left behind." at the word timestamps.
2. Pauses longer than 0.8 s shortened to 0.8 s (pauses found with ffmpeg silencedetect, -38 dB, since the transcript's word
   starts often sit inside the pause: a start inside a silence is moved to the silence's end). A pause next to a cut keeps 0.8 s in all.
3. 25 ms fades at every join, then `atempo=1.1` (pitch kept). 1.15 was not needed.
4. Every word timestamp shifted through 1-3 into `words-final.json`. First word at 2.000 s (the 2 s lead is padded with silence);
   last word ends at 148.10 s; video ends 151.08 s (3.0 s tail); the audio stream ends at 148.39 s, before the video.
The transcript spellings ("Cloud Code", "PM", "Kipsclaw", "redesigned", "3.", "4.") are matched by order and position (`ANCHORS` in voice.py).

## Picture
`voice-times.txt` keys every timeline row to a spoken word plus a word shift (`ROWS` in voice.py), so the cards and boxes follow
the spoken text, not the v3 estimate. Where the voice differs from v3, rows follow what is said: Two ("tries to edit a generated
file ... Claude stops, with the rule and the reason, before the edit happens": the request is typed at "But the moment", Claude's
answer is framed from "Claude stops"), "One strike, two strikes" (strike 1 at "One", strike 2 at "two"), "Enforce ... and refuses to
store secrets" (the card keeps the script-check text "Enforces simple rules ..." and "Never stores secrets"). All on-screen fixes of
script-check.md "v2 audio kept, fixed on screen" are kept: "Every session starts fresh", Claude's answer framed (not a refusal),
the "has ended" sentence only, "strikes typed by hand" and the "blocked by rule" line, the scene 7 cards over the "not stored"
frame (no Stop-hook box), the scene 3 JSON without status lines. No narration captions burned; cards and notes stay.
Shortest rows: s5-rule-to-redesign 1.7 s, s6-strike2 0.9 s, s6-card 1.2 s (the voice says "4." and goes on).

## Anchor and picture check (10 anchors; 1 s of the final audio from 0.05 s before the anchor)
I cannot hear audio and no transcriber was installed, so each snippet was checked for speech (mean level, silence start) and the
anchor time against the shifted word timestamps, not by listening. The owner or the author should listen to confirm.
| anchor word | final time | on screen then | snippet |
|---|---|---|---|
| same (same mistake) | 10.06 s | s1-mistake: "Session 1 ... Session 2: same mistake" | speech all through, -18 dB |
| Say (say-once is a plugin) | 18.38 s | s2-name: name card, three grey badges | speech, -15.6 dB |
| One | 31.47 s | s3-card: "1 · Remember who, when and why" | only the tail of the word (-37 dB): the transcript's start for "One" is about 0.3 s late |
| PM (pnpm) | 42.91 s | s3-pnpm: pnpm and the reason framed | speech, -17 dB |
| who (who said it) | 63.41 s | s3-who: the answer with its who/when line framed | speech, -17 dB |
| generated (a generated file) | 83.15 s | s4-version-typed: "Set VERSION in generated/version.ts" | speech, -15 dB |
| ended | 104.80 s | s5-ended: Claude's "has ended" sentence framed | speech, -17 dB |
| block | 115.62 s | s6-blocked: BLOCKED counter, "now a block" line framed | speech, -18.6 dB |
| learns | 128.46 s | s7-learns: "Learns from failed commands" | speech, -14 dB |
| Say (closing "Say once") | 144.88 s | s8-close: closing card | speech, -17 dB |
Weak spot: the transcript's word times are about 0.3 s off in places, so a card can lead or lag its word by that much.

## Looked at
One frame per timeline element (41 elements, 0.6 s after each row's start, 640 wide, in four mosaics of up to 12 frames at native
size, not one image per frame): all matched their row and their spoken idea; crops unchanged since Revision 3. Not looked at: the
closing card in this build (same row as in the captions cut), and frames between the sampled ones.

## Revision 5 (voice version timing and crop fixes)

Rebuilt `say-once.mp4` (151.08 s). Changes: voice.py holds `s6-strike2` at least 1.2 s and `s3-file` at least 2.5 s (the next row starts later when the voice would cut them short); the "1" card now holds to its phrase end (36.58 s), the rule card for generated/ waits for "This rule is scoped" (70.07 s), Claude's answer appears at 61.59 s (target 61.43 s, about 0.16 s late), the CLAUDE.md line follows the JSON by 2.5 s. timeline.txt: JSON highlight boxes made taller so `said_at` underscores show; refusal crop top edge moved down so the "This is a reminder" line is gone.

Looked at (one 640 px mosaic of 12 frames, plus the JSON frame at full size): 35.5, 37.2, 49.5, 50.5, 51.3, 59.5, 61.6, 69.5, 70.4, 114.2, 115.3, 117.5. All six spots match; underscores read as such at full size. Not listened to (no transcriber), so audio timing rests on the word timestamps.
