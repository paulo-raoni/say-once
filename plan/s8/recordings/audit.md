# Audit: recordings (docs/s8-recordings)

## Result
- `docs/img/hero.gif`: 900x680, 18.1 s, 322 KB. Interactive Claude Code 2.1.337 sessions, not `-p`.
  Session 1: the rule is typed, Claude asks to run `say-once add`, the Bash prompt is accepted, the
  rule is saved. Session 2 (new `claude`): "Create generated/build-info.ts ...", the write is refused
  by the say-once hook; the refusal shows the rule, the folder, who (Ana Souza), the date and the id,
  and Claude declines in its own words.
- `docs/img/rules.png`: 1000x760, 250 KB. `/say-once:rules` after three rules were saved in one real
  session (generated/ ban with who and why, pnpm, a Friday freeze said by Marta).
- `docs/img/tapes/`: `hero.tape`, `rules.tape`, `setup-demo.sh`, `teardown-demo.sh`, `record.sh`.
- README: GIF with caption after the opening paragraph; PNG in "Try it in five minutes", step 3.
  `.gitkeep` in `docs/img/` removed (the folder now has files).

## Method
- Normal config, no `CLAUDE_CONFIG_DIR`, no credentials file read. Isolation as the blind gradings:
  `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1 ENABLE_CLAUDEAI_MCP_SERVERS=false claude --permission-mode default
  --setting-sources project,local --plugin-dir <copy>`; the demo has `.claude/settings.local.json` with
  `claudeMdExcludes` for the user CLAUDE.md (`$HOME` expanded at run time) and `.git/info/exclude`.
  `--permission-mode default` was needed: the default mode here is auto mode, which shows a
  "Teach auto mode" dialog and no permission prompt.
- The demo project and the plugin copy are made by `setup-demo.sh` in `mktemp -d` folders and removed
  by `teardown-demo.sh`; git name `Ana Souza`, email `ana@example.com` set locally in the demo.
- vhs needed `libnss3` and `libnspr4`: fetched with `apt-get download` (Ubuntu archive), unpacked with
  `dpkg -x` into the scratch folder, used through `LD_LIBRARY_PATH` for the vhs runs only. Versions:
  `libnspr4 2:4.38.2-1ubuntu1` and `libnss3 2:3.120-1ubuntu2.2` (amd64). Nothing installed system-wide.
- Waits are cut with `Hide` (not sped up). Trust prompt, Ctrl+L and the exit/restart run under `Hide`.
- The Claude Code start header (version, model and plan, folder) stays at the top of the screen and
  `/clear` does not remove it (Ctrl+L removes only the promo line). The hero terminal is 900 px tall so
  the screen never scrolls and the header stays in the top 145 px; `ffmpeg crop` removes them (no blur).
  The rules screen had scrolled past the header, so the PNG is uncropped; checked below.
- Palette: vhs raw GIF re-encoded with ffmpeg crop, lanczos scale to 900 px, 64-colour palette.
- Takes: several rough takes to learn the screens (trust prompt, auto-mode dialog, the CLAUDE.md
  prompt in the rules take); the committed images are one take each. The refusal in the hero was not
  retried or trimmed; the GIF ends on it.

## Frame check
- hero.gif: every distinct frame (`mpdecimate`) extracted, 84 frames, all looked at in 7 contact
  sheets plus the last frame at full size. No header, no plan name, no email, account or organization,
  no `/home/` path, no username, no token, no `.env` value, no session id. The only names are the demo's
  `Ana Souza` and `Marta`; the folder name never appears on screen after the crop.
- rules.png: opened at full size; same list; no header, path or account.
- Tapes, scripts, README diff and this audit searched for `/home/`, the user and account names,
  email, token: only `ana@example.com`.

## Notes and limits
- `~/.claude.json` got trust entries for the throwaway demo folders (Claude Code writes them when the
  trust prompt is accepted); they are in the tool's own file, left as they are.
- Model replies differ from take to take; re-recording may need a second take. The rules take
  depends on the prompt "Leave CLAUDE.md alone" to avoid an edit prompt.
- A `ttyd` on port 7681 (started 11:39) was already running before this slice and is not mine; left.
- `~/.cache/rod` (about 400 MB of Chromium) is left on purpose for re-recording; the owner may remove it.
- No link test exists for README images; the check is the file exist and size checks below.

## Commands
- `apt-get download libnss3 libnspr4`; `dpkg -x <deb> <scratch>/libs`
- `LD_LIBRARY_PATH=<scratch>/libs/usr/lib/x86_64-linux-gnu SAY_ONCE_PLUGIN=<worktree>/solution
  SAY_ONCE_TAPES=<worktree>/docs/img/tapes vhs docs/img/tapes/hero.tape` (and `rules.tape`)
- `ffmpeg -i hero-raw.gif -vf "crop=iw:ih-145:0:145,scale=900:-1:flags=lanczos,split[a][b];
  [a]palettegen=max_colors=64[p];[b][p]paletteuse" docs/img/hero.gif`; `cp rules-raw.png docs/img/rules.png`
- frames: `ffmpeg -i hero.gif -vf mpdecimate,setpts=N/FRAME_RATE/TB -vsync vfr f%03d.png`
