# Audit: docs/s8-readme-extensions

Claims added and their source (facts.md section, or plan/look.md "Verified (2026-12-08").
- README Install: in-session form verified. look.md Verified 2026-12-08, Claude Code 2.1.339.
- docs/verified.md and limits.md troubleshooting: same source; `--marketplace` in-session form kept not verified (it was not run).
- README table rows 1-3: names verbatim, facts.md section 4; one-line effects from docs/storage.md Extensions. Video column: job 4 and job 6 in footage, none for retire (task text).
- Row "Enforce rules already written in CLAUDE.md": facts.md section 3 (backticked command or path ban, strike 1 of 2, block at 2). "or say use X, not Y" and "named on a card": TASK.md, script-check.md last section.
- Row "Rules come back after a compaction": facts.md section 1 (shown marks cleared; unscoped rules missing from block listed; CLAUDE.md reloaded by Claude Code). "In the video: no" per task.
- Not verified live: that Claude Code sends source=compact to plugin hooks (facts.md section 1, last paragraph). The README row does not claim a live session.
- docs/limits.md subagent line: facts.md section 2 table (blocks and path refusals: docs plus code; keyword reminder and Stop note do not; session_id sharing unknown). Not run live.
- README was 86 lines; to stay near the limit, the Limits and What it writes bullets became short paragraphs, the Troubleshooting section was folded into More, the rules.png image became a link, and the Windows sentence was shortened. Six-jobs table untouched. The sentence on hand-written CLAUDE.md rules under the table was replaced by the Extensions row.
- Windows sentence no longer says "(the Native Windows group)"; the link still goes to Known limits.

## Revision 1
The line cap was dropped. README.md was rebuilt from main with only three changes: the one-line in-session install, the Extensions table, and the removed CLAUDE.md sentence. The reshaping in the earlier lines (Limits, What it writes, Troubleshooting, More, rules.png, Windows sentence) is restored word for word. `git diff main -- README.md` shows only those three. The docs/ changes stay.

## Revision 2
Applied the six wordings of TASK.md Revision 2: compaction row (details link dropped; "checked by running the hooks, not yet in a live session", facts.md section 1), the line above the table, the "Turn a command that keeps failing" row now "named on a card (over a dimmed still of job 4)" (job 4 has no footage in the cut), the CLAUDE.md row wording, the subagent line in docs/limits.md (facts.md section 2) and the in-session install line in docs/limits.md.

## Revision 3
README "In the video" column: every cell is "to confirm".
docs/verified.md versions and sources:
- shell install forms 2.1.336 and 2.1.337: plan/look.md:11
- in-session install 2.1.339: plan/look.md:17
- permission behaviour (claude -p) 2.1.337: plan/s8/permission-check.md:3 and :146
- first blind grading 2.1.337: plan/s7/blind-grading.md:175
- second blind grading: version not recorded (plan/s8/blind-grading-2.md has no version)
- live end-to-end runs as such: version not recorded; only the first grading's battery has a version (above)
- native Windows look 2.1.336: plan/s8/windows/look-audit.md:4
