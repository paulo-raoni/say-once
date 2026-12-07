# Recordings: a hero GIF and a rules PNG from real sessions (main)

Author: the planning and landing session, Opus 5.5, 2026-12-07. Executor: Sonnet. Critique first.
Branch `docs/s8-recordings`, worktree `.worktrees/recordings`, from main.
Source: `plan/slices.md` item 3 (owner's plan); owner's go 2026-12-07 (tools installed: ffmpeg and
ttyd from apt, vhs v0.12.1 at `~/.local/bin/vhs`; vhs may download its Chromium into `~/.cache/rod`).

## What
1. `docs/img/hero.gif`, 15-20 s: in a throwaway sample project, the person tells Claude "never edit
   anything in generated/: it is built by `npm run gen`" (say-once saves it); a new session; the
   person asks for a change in `generated/`; Claude tries to edit there and the refusal shows the
   rule with who, when and why. Real session, no mocked output; waits may be sped up.
2. `docs/img/rules.png`: the `/say-once:rules` output (or `say-once list` if the slash command
   cannot be driven) with two or three real rules saved in that project.
3. README: the GIF near the top with the caption "Recorded with vhs from a real session; waits sped
   up." and the PNG where the README describes listing rules. Nothing else in the README changes.
4. The `.tape` files under `docs/img/tapes/` so anyone can re-record.

## How (safety rules, all binding)
- Real Claude Code sessions use the normal config: never set CLAUDE_CONFIG_DIR, never read or copy
  any credentials file. Isolate as the blind gradings did: `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1
  ENABLE_CLAUDEAI_MCP_SERVERS=false claude --setting-sources project,local --plugin-dir
  <worktree>/solution`, and in the sample project a `.claude/settings.local.json` with
  `claudeMdExcludes` for `~/.claude/CLAUDE.md`, excluded in `.git/info/exclude`. One `claude` at a
  time.
- The sample project lives in `/tmp/claude-1000/s/210135349012/scratchpad/recordings/demo`
  (remove only `recordings/` at the end). In the tape, `cd` there and set a plain prompt (`PS1='$ '`)
  and `HOME`-free paths on screen.
- Nothing personal on screen: no email, account or organization name, no username or home path, no
  token, no `.env` value. Check every frame: extract frames from the GIF with ffmpeg (every 0.5 s)
  and look at each one yourself; list in the audit what you checked. If the Claude Code start screen
  shows the account, crop or start recording after it, never blur a secret into the image.
- Size: GIF under 3 MB (ffmpeg palette, 800-1000 px wide); PNG under 300 KB.
- Interactive sessions in vhs need `Wait` on screen text; if the interactive form cannot be driven
  reliably, record `claude -p` turns shown in a terminal instead, and say so in the caption
  ("one prompt per session").

## Gates and done
`./check`; `python3 -B tests/run_parallel.py` (link and packaging tests). Commit
`docs: hero GIF and rules image from real sessions`; audit `plan/s8/recordings/audit.md` committed,
with the frame check list and the exact commands; clean tree; no push. Visible result: the two images
(the author opens them).

---

## Revision 1 (author, after `critique.md`, verdict accept with changes; this section wins)

Read `/home/raoni/projects/say-once/plan/s8/recordings/critique.md` (main checkout, read-only) and
apply every finding. Decisions:
- Chromium's missing `libnss3` and `libnspr4`: fetch them with `apt-get download` (Ubuntu's own
  archive, no sudo), unpack into `/tmp/claude-1000/s/210135349012/scratchpad/recordings/libs/`, and
  run vhs with `LD_LIBRARY_PATH` pointing there. Nothing installed system-wide. Record the exact
  package versions in the audit (the author adds them to the installed list).
- Personal data: the demo repo sets a local `git config user.name "Ana Souza"` and
  `user.email ana@example.com`; the plugin is a copy at a neutral path (e.g. `/tmp/demo-plugin`, made
  inside the tape's `Hide` part, removed after); `claude` is started under `Hide`; try `/clear` after
  the start screen, and if the header remains, crop it with ffmpeg. The frame check uses every
  distinct frame (`mpdecimate`) and also reads the tapes and the audit for personal data.
- Hero flow: the rule is saved with `--path 'generated/**'`; session 2 asks Claude to create a new
  file in `generated/`, so the first write is refused and the refusal text is on screen. Show the
  refusal; the retry is not needed in the GIF. Interactive sessions first (WaitTimeout 120 s or more,
  the trust dialog and the Bash permission prompt handled in the tape); the `claude -p` fallback only
  if interactive cannot be driven, and then say so. Caption: "Recorded with vhs from a real session;
  waits cut."
- Tapes build the demo in `mktemp -d`. README anchors as the critique gives them. Gate: `./check`
  and the suite; no link test is claimed.
