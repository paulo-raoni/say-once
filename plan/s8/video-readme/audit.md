# Audit: logo, demo video and video timestamps in the README

## Owner items and where they are
- Logo: `<picture>` (dark: logo-on-dark.png, light: logo-on-light.png, width 300) is the first lines of README.md.
- Images copied (copy only, source untouched) to docs/img/: logo-on-light.png, logo-on-dark.png, mark-128.png, social-preview.png. The README does not reference the last two.
- Video: thumbnail link, "Watch the 2:32 demo (YouTube)" line and the owner's `<sub>` sentence sit right after the hero GIF and its caption.
- "In the video" column: added to the jobs table; Extensions table updated; secrets/network links appended to the "It makes no network calls" paragraph.
- CI row: now 16 jobs, names the lint job, cites the main run after PR #125.

## Mapping
| Place | Timestamp |
|---|---|
| Job 1 | 0:32 (t=32) |
| Job 2 | 1:07 (t=67) |
| Job 3 | 1:31 (t=91) |
| Job 4 | 2:09 (t=129) |
| Job 5 | 2:12 (t=132) |
| Job 6 | 1:47 (t=107) strikes and block; unblock at about 2:03 (t=123) |
| Ext: failing command to instruction | 2:09 |
| Ext: back an instruction with a check | 1:47 |
| Ext: enforce rules in CLAUDE.md | 2:17 (t=137) |
| Secrets paragraph | secrets 2:20 (t=140), no network 2:22 (t=142) |
Retire and compaction rows keep "not shown in the video; tested by ...".

## What the images showed
- logo-on-light: say-once mark (yellow speech bubble, red bookmark) and "say-once" wordmark in dark text on transparent background.
- logo-on-dark: same mark, wordmark in white (invisible on a light viewer, expected).
- mark-128: the mark alone.
- social-preview: dark card with logo, "say a decision once, and Claude keeps it" and github.com/paulo-raoni/say-once.
No personal data or secrets on any of them.

## CI check
`gh api .../runs/48079408866/jobs`: 16 jobs, all success (lint (ruff, mypy) plus 15 matrix jobs); head sha aa4a7b2 (PR #125 merge), run attempt 4, conclusion success.

## Render check
Rendered with GitHub's markdown API (gfm). Seen: `<picture>` with the dark source and light img at width 300; thumbnail link (maxresdefault.jpg); the "Watch" line; the `<sub>` sentence verbatim. Tables: jobs table 3 columns in all 7 rows, Extensions 3 in all 6 rows, Measured 2 in all 5 rows. Not looked at in a browser; the dark/light switch and thumbnail loading only the owner can confirm on GitHub.

## Gates
`./check`: All good.
