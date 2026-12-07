# Critique of plan/s8/recordings/TASK.md

Critic: Opus 5.5 (fresh context, did not write the task). 2026-12-07.
Method: read the task, `solution/` (scope.py, remember.py, store.py, common.py, commands/), README,
`./check`, `try-plugin`, tests list; ran vhs v0.12.1 on a trivial `echo hi` tape. Claude Code was
not started, so every claim about the live TUI below is reasoned, not seen.

## Verdict: accept with changes

The goal and the safety rules are sound. Five things in the task are wrong or missing and would
put personal data on screen or produce a hero GIF with no visible refusal (findings 1-5). Fix them in
the task before dispatch.

## Findings

1. **vhs cannot record on this machine as it stands (blocker, fixable without root).** vhs downloaded
   Chromium to `~/.cache/rod/browser/chromium-1321438` (about 400 MB, still there; the owner allowed
   it), then failed: "could not start browser: browser exited unexpectedly". `ldd` shows `libnss3.so`,
   `libnssutil3.so`, `libsmime3.so`, `libnspr4.so` missing; the others are present. `sudo` needs a
   password. What works, tested: `apt-get download libnss3 libnspr4`, `dpkg -x` each into a scratch
   folder, export `LD_LIBRARY_PATH=<that>/usr/lib/x86_64-linux-gnu`, then run vhs. The trivial tape then
   made a GIF and a 900x500 PNG. The task must give this step (or the owner runs
   `sudo apt install libnss3`), keep the libraries in the scratchpad, and keep `LD_LIBRARY_PATH` out
   of the committed tapes.

2. **The "who" field shows the owner's git name.** `remember.py:327` fills `said_by_name` from
   `git config user.name` when Claude does not pass `--said-by`. The global user.name is set on this
   machine. It then shows in the refusal (`scope.body`: "the person (<name>), <date>; id ...") and in
   `say-once list` / `/say-once:rules`. The task must have the demo repo set a local
   `git config user.name "Ana"` (or similar), and list that in the frame check.

3. **The home path shows in the tool-call lines.** `/say-once:rules` runs
   `"${CLAUDE_PLUGIN_ROOT}/bin/say-once" list`, and the TUI shows the Bash call with the expanded
   path, `/home/<user>/projects/say-once/.worktrees/recordings/solution/bin/say-once`. That would be in
   rules.png. The typed `claude ... --plugin-dir <worktree>/solution` line has the same path. Fix: load
   the plugin from a copy at a neutral path (such as `<scratchpad>/recordings/plugin/solution`), and
   type the `claude` start line under `Hide`, or through a short shell function defined under `Hide`.
   "HOME-free paths" in the task is not specific enough to catch either case.

4. **As written, the hero flow will most likely show no refusal.** These things are in the code:
   - A refusal only comes for a rule with a path scope (`scope.on_PreToolUse`). "Never edit anything
     in generated/" saved without `--path 'generated/**'` is project-wide. It goes to SessionStart
     context and CLAUDE.md, and no write is refused. The first prompt must make Claude save it with
     `--path 'generated/**'`, as README step 4 does. Or the executor checks the rule JSON after
     session 1 and re-takes if the path is missing.
   - The refusal comes only on the first write before the rule was shown. A Read, Glob, Grep or `ls`
     in `generated/` shows the rule as context first, and then nothing is refused. Also, a
     `--keyword generated` together with a prompt containing "generated" adds it at prompt time.
     Claude Code's Edit needs a Read of the file first, so "change a file in generated/" usually
     goes Read (context), then Claude declines, and nothing say-once wrote is on screen. The session-2
     ask should make Claude write without reading, for example "create generated/version.ts
     exporting VERSION = '1.2.0'". Claude still decides on its own, so expect some re-takes.
   - The deny text ends "Retry if your change follows it", and the retry goes through. Claude may
     retry and write the file. The GIF must stop at the refusal and Claude's decline; a take where it
     retries is re-recorded, not trimmed into a false ending.
   - The refusal shows who, when (date only), why and the rule id. It does **not** show the session.
     The task asks only for who, when and why, so that is fine; do not caption it as showing the
     session.
   - Whether the TUI shows a PreToolUse deny reason in full, collapsed or cut short could not be
     checked without starting Claude. The executor confirms it in a first rough take (C-76) before
     polishing.

5. **Interactive mode in vhs is plausible; the `claude -p` fallback weakens the hero.** vhs v0.12.1
   has `Wait[+Screen][@timeout] /regex/`, `Type`, `Enter`, `Ctrl+`, `Hide`/`Show`, `Screenshot`,
   `Set Width/Height` (pixels), `Set WaitTimeout`, `Set Framerate`, and output to gif/webm/mp4. That
   is enough to drive an Ink TUI in ttyd/xterm.js. Needed in the task:
   - `Set WaitTimeout` at 120s or more (the default is 15s, and model turns are longer).
   - `Wait+Screen` for the trust dialog on a fresh folder.
   - `Wait` for the Bash permission prompt for `say-once add`, then accept it. User settings are off,
     so nothing pre-allows it.
   - `/exit` and a fresh `claude` under `Hide` for "a new session".
   With `-p`, the hook's deny reason never reaches the terminal: only Claude's final text does. Also,
   `say-once add` is denied unless `--allowedTools 'Bash(say-once add:*)'` is passed. If it falls back,
   the caption must say the refusal is shown in Claude's words. The task should name interactive as
   the plan and `-p` only after a failed rough take, with the reason in the audit.

6. **The start screen.** The Claude Code welcome header can show the model, the plan ("Claude Max" or
   similar) and, in some versions, the account email or organization. It also shows the cwd. The
   custom status line is off, because user settings are excluded by `--setting-sources
   project,local`. The TUI writes into normal scrollback, so the header stays on screen after `Show`
   until it scrolls away. "Start recording after it" does not remove it. Concrete fix: start
   `claude` under `Hide`, wait for the input box, and check whether `/clear` or Ctrl+L removes the
   header. If neither does, cut the top rows with ffmpeg `crop` and say so in the audit. Never blur.
   The cwd under `/tmp/claude-1000/s/...` holds no name, but a shorter neutral path reads better.

7. **"Waits sped up" is not what vhs does.** `Set PlaybackSpeed` is global and would speed up typing
   too. The workable form is `Hide` during each model wait and `Show` when the answer is there, which
   cuts the wait. Change the caption to "Recorded with vhs from a real session; waits cut." or say how
   only the waits are sped up (ffmpeg `setpts` on chosen ranges; more work, not needed).

8. **A `Screenshot` as the last command of a tape is dropped (seen).** The trivial tape wrote no PNG
   until a `Sleep 500ms` followed the `Screenshot`. Say so in the task, or the PNG step looks
   flaky. `Screenshot` gives the PNG directly at the tape's Width/Height; a 900x500 dark terminal
   was 7.5 KB, so the 300 KB limit is easy to meet.

9. **Size.** vhs already builds the GIF with ffmpeg palettegen, so a separate "ffmpeg palette" pass
   is only needed if the result is over 3 MB. The spinner redraws all the time, and that drives the
   size up: `Hide` during waits plus `Set Framerate 15-20` should keep 15-20 s at 900 px well under
   3 MB. Make "re-encode only if over 3 MB" explicit, and give `Set Width 900`, `Set FontSize 14-16`,
   so the TUI gets about 90-100 columns.

10. **The frame check.** Frames every 0.5 s can miss a frame that is on screen for less than 0.5 s,
    which is exactly what a `Hide`/`Show` edge or a header redraw produces. Extract every distinct
    frame instead (`ffmpeg -i hero.gif -vf mpdecimate,setpts=N/FRAME_RATE/TB -vsync vfr f%03d.png`),
    which for a cut-down 20 s GIF is still a few dozen frames. Look at each one, and look at rules.png.
    Name the checks: email, organization or plan, git name, `/home/`, username, token, `.env` value,
    session id. Also check the committed `.tape` files and the audit for the same, because they are
    text in the repo. Looking is right here: nothing can grep a GIF. Extraction plus looking at every
    distinct frame is enough.

11. **The tapes must be re-recordable by anyone (item 4).** A tape that `cd`s into
    `/tmp/claude-1000/s/210135349012/scratchpad/...` is useless to others and puts a session-specific
    path into the repo. Use a setup tape or script (`Source` or a `Hide` block) that makes the demo
    project in `mktemp -d`: git init, local user.name, `generated/` with a file, `.claude/settings.local.json`
    with `claudeMdExcludes`, `.git/info/exclude`. Point the tape at the plugin through an environment
    variable. The tape must not contain the `claudeMdExcludes` value if it is the owner's home path;
    write `~/.claude/CLAUDE.md` with `$HOME` expanded at run time.

12. **README placement.** The task says "near the top" and "where the README describes listing
    rules". Give exact anchors so the executor does not choose:
    - GIF and caption go after the opening paragraph (ends "a block that only you can lift.") and
      before the install code block.
    - rules.png goes in "Try it in five minutes", step 3, after "Run `/say-once:rules` to see the rule,
      who said it, when and why.". It is indented three spaces so it stays inside the list item.
    Relative paths `docs/img/hero.gif` and `docs/img/rules.png`; `docs/img/` already exists with
    a `.gitkeep`. Remove the `.gitkeep` or leave it; say which.

13. **The gates.** "Link and packaging tests" is not accurate. `tests/test_s8_macos_links.py` is about
    symlinks, and no test checks README image links. `python3 -B tests/run_parallel.py` (the whole
    suite) is still the right gate. Add a one-line check that both README image paths exist and the
    sizes are within the limits (`stat -c %s`). `./check` runs `claude plugin validate`, which is a
    `claude` call but not a session, so it is fine.

14. **What is not built beyond the exit is fine.** No plugin code changes, and the README change is
    small. The `/say-once:rules` command exists (`solution/commands/rules.md`). It has Claude run
    `say-once list` and show "a short list (rule, why, who, when)", so the PNG shows Claude's
    rendering of real output, not the raw lines. That is real, but expect the format to vary between
    takes. `say-once list` typed in the shell (fallback) prints `_describe` lines plus `scope`/`check`
    lines verbatim; it needs the plugin's `bin/` on PATH under `Hide`.

15. **Cleanup.** `~/.cache/rod` (about 400 MB) now exists, made by this critique's trial run. Report it
    in the audit as left on purpose for re-recording, or remove it at the end; the owner's call. The
    extracted nss libraries were in the critic's scratch folder, which is removed; the executor makes
    its own.
