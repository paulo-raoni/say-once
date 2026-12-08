# Critique: plan/s8/video-edit/TASK.md

Fresh context, did not write the task. Read: TASK.md, plan/s8/video/script.md, script-check.md,
origin/main narration.md, docs/video/tapes/*, docs/how-it-works.md "Written rules" and the
blocked-rule lines, solution/lib/say_once/written.py and enforce.py constants, tests/test_written_rules.py.
Ran the real hook (`solution/bin/say-once hook <event>`) in a scratch git project with
`CLAUDE_PLUGIN_DATA` in scratch. Claude Code was never started.

## Verdict: rework Part A; accept Part B with changes

Part A is built on two false claims: the proposed line is not enforced at all, and a fresh written
rule is never refused. As written, an executor would record a shot that cannot show what the task
promises, or would fake it. Part B holds up with the changes below.

## Findings

1. **High: the proposed CLAUDE.md line is not a written rule.**
   ``- Never run `npm publish` from a laptop; CI publishes.`` gives no rule:
   `written.extract_line(...)` returns `None`, SessionStart names no `w-` id, and PreToolUse and
   PostToolUse for `npm publish` print nothing (exit 0). That is on purpose: `written._tail_ok`
   (written.py:139-155) rejects any word after the command that is not in `CMD_TAIL`
   (enforce.py:312) or the filler words, and its docstring gives "from a laptop" as the example of
   a vague line. Lines that work: ``- Never run `npm publish` by hand; CI publishes.`` and
   ``- Never run `npm publish`; CI publishes.`` (both give `{"tool": "Bash", "prefix": "npm publish"}`).
   Fix: put the "by hand" line in the task. Don't leave the executor to find this out.

2. **High: a written rule that has not been broken yet is never refused. The shot cannot show what Part A says.**
   With the "by hand" line, in one session: SessionStart prints no `w-` line. UserPromptSubmit prints
   nothing. **PreToolUse for `npm publish` prints nothing** (allowed, exit 0). PostToolUse then
   prints only context for Claude:
   `say-once: this breaks rule w-4c420fbf ("Never run `npm publish` by hand; CI publishes." (written in CLAUDE.md line 3, 2026-12-08)), strike 1 of 2.`
   The test suite agrees (tests/test_written_rules.py:300, `assertEqual(self.pre("npm publish"), {})`).
   A refusal (`permissionDecision: deny`, "say-once: blocked by rule w-4c420fbf: ... Only the
   person can lift this: they type `/say-once:unblock w-4c420fbf`") comes only after two real breaks.
   I checked this: two UserPromptSubmit + PostToolUse rounds, then PreToolUse in a new session.
   - **`say-once strike` does not work on a written rule.** It prints "w-4c420fbf is a line of this
     project's CLAUDE.md files: say-once counts its breaks itself, so nothing was struck." So the
     scene-6 approach (strikes typed in the shell) is not available.
   - **Two risks come with it.**
     - The only real way to block the rule is to let `npm publish` run twice. If the shot uses that, the
       demo `package.json` needs `"private": true` so npm refuses locally and never reaches the network.
     - Claude Code loads the project CLAUDE.md itself, so Claude will most likely decline on its own.
       Then the footage shows Claude Code's CLAUDE.md handling, not say-once. That would misattribute
       the extension, the same mistake script-check fixed for scene 4.
   - Fix: choose one of two.
     - (a) Drop Part A and use the 1-2 s list card. The task's fallback already allows that; I recommend it, given the deadline.
     - (b) Rewrite Part A to an honest recipe:
       - `"private": true` in package.json.
       - Two breaks made off screen by real `npm publish` runs in a session.
       - An on-screen note "broken twice before, off screen".
       - Show the deny in a new session, and accept the decline fallback after the first take, not two.
   Either way, the expected-output line in the task must quote the real deny text above.

3. **High: "add it to record.sh so `build` also writes" the clip and still is not possible as written.**
   `build` loops over every line of captions.txt and stills.txt and reads `scene$n-raw.mp4` for each
   one (record.sh, the build case). The raws of scenes 1-7 are not on disk; only the clips and stills
   under `raw/` are. So `build` stops at scene 1 under `set -e`. If the raws were there, `build` would
   re-encode all clips and stills and overwrite `say-once-demo-1080p.mp4` through the concat at the
   end, which breaks "do not touch say-once-demo-1080p.mp4". Also, `names=(...)` has no entry 8.
   Fix (only if Part A stays): specify a per-scene build, e.g. `record.sh build 8`. It writes only
   `clips/8-written-rule.mp4` and `stills/written-rule-refused.png`, has no caption band and no
   concat, and leaves the 1080p untouched.

4. **Medium: the owner's ask does not include Part A.** The quoted "Why" says "Build the video from
   raw/ (clips and stills)". script-check.md:46 and :116 call the extra shot "Paulo's call". I found
   no recorded owner decision on it (searched plan/). "The edit is ours" plausibly covers it, but the
   footage also changes the tapes and `raw/`. With findings 1-3 on top, the cheaper path is the list
   card. If the shot stays, give one line of reason in "Why".

5. **Medium: the timing rule gives about 2:30, not "about 2:50".**
   - The v3 block, with bracket directions stripped and the improvised line counted as written, at
     140 wpm, `/` = 0.3 s, `//` = 1 s, starting after the 2 s lead:

     | Scene | Time |
     |---|---|
     | Scene 1 | 2.0-19.4 |
     | Scene 2 | 19.4-32.2 |
     | Scene 3 | 32.2-64.9 |
     | Scene 4 | 64.9-88.9 |
     | Scene 5 | 88.9-107.0 |
     | Scene 6 | 107.0-127.5 |
     | Scene 7 | 127.5-143.3 |
     | Scene 8 | 143.3-151.5 |

     That is about 2:31, plus the 3 s tail, so about 2:35.
   - script.md's scene times (16/10/36/28/26/24/18/12 s, total 2:52) imply about 120 wpm.
   - The rule is sane for a captions draft. But "Length: about 2:50" pushes the executor to pad holds.
   - Fix:
     - State that the length follows from the estimate (expect 2:30-2:40), and only the 3:00 cap binds.
     - Define the word count: strip `_` and `[...]`; "say-once" and "CLAUDE.md" count as one word
       each; the improvised closing is a fixed 3 s.
     - Keep the "zoom holds at least 2 s after the last word" rule.
     - The footage fits: clip 2 (about 17 s of content) needs a hold to reach about 24 s, and clip 6
       (about 28 s) needs waits cut to reach about 20 s. That is within the 1.5x / freeze rule.

6. **Medium: the voice hook is under-specified, in three ways.**
   - Anchor words repeat. "why", "who said it" and "say-once" each appear twice. "when" appears
     outside anchors too, and "who" is a prefix of "who said it". So a `times.txt` of "anchor word ->
     seconds" is ambiguous. Key it by the timeline's element id (scene + element), not by the word.
   - script.md says the narration file holds retakes and that the edit picks the last complete take.
     A list of anchor times cannot express audio cuts. Either the hook takes a list of kept audio
     segments (block, in, out), or the task states that the hook expects an already clean, single-take
     audio file.
   - The task does not say whether the voice version keeps the burned captions.

7. **Medium: ffmpeg is feasible, but name the pitfalls.**
   - The local ffmpeg 8.0.1 has crop, scale, drawbox, drawtext, overlay, tpad, setpts, eq and
     colorchannelmixer. The DejaVu Sans and Sans Mono fonts are in /usr/share/fonts/truetype/dejavu.
   - Feasible for Sonnet in a few hours if the task says:
     - Render one segment per timeline row to an intermediate file, then use the concat demuxer, as
       record.sh already does. Not one giant filter_complex.
     - Dim and highlight by splitting the input: dim it with `eq=brightness` or a black overlay with
       alpha, crop the key box from the undimmed copy, overlay it back, then drawbox around it.
     - Captions need `textfile=` with no trailing newline (record.sh's comment on the missing-glyph
       box) and `expansion=none`. The v3 text and the cards have apostrophes ("It's") and colons
       ("Session 1: you correct it"), and these break inline `text='...'`.
     - Freeze holds use `tpad=stop_mode=clone`. The speed limit uses `setpts`, at most 1.5x.

8. **Low: the readability rule is vague, and so is its check.**
   - The tapes are at FontSize 27 on 1920 wide, so "text at least about 28 px" is met at about 1x.
     That is no zoom at all.
   - Scaling "a sheet" to 640 wide shrinks each tile far below phone size.
   - Fix: require a zoom of at least 1.5x (crop width at most 1280 px), and do the phone check on
     single frames scaled to 640 wide.
   - Note that Claude's long answer lines (scene 4 at 00:40.5) span most of the width. At 1.5x the
     crop has to pick a part of the line, or the zoom stays lower for that one element. Let the
     executor choose and record it.

9. **Low: the slash-command pop-up appears in "Why" but not in "Look at your output".** Add it to
   the frame checks: no frame shows the slash-command pop-up, and none shows the scene-7 Stop-hook box.

10. **Checked true, no change needed:**
    - Clip names, still names and clip start times match narration.md.
    - The clip time math (video time - scene start + 1 s) matches record.sh's 1 s holds.
    - Scene 3's JSON source at 01:49.5-01:57 (clip 5 at about 25.3-32 s) matches script-check.
    - The output folder `final/` does not exist yet; creating it is fine.
    - The placeholder `say-once-demo.mp4` and `voice/` are there.
    - vhs and ttyd are installed.
    - Scope otherwise matches the owner's ask: crop, zoom, highlight, cards, strike counter, captions
      cut, and a later voice version.

## Scratch

Only /tmp/claude-1000/s/210135349012/scratchpad/ve-critique/ was used, and it was removed at the end.
Nothing in the repository was changed apart from this file.
