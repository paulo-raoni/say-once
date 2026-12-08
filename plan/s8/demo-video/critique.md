# Critique of plan/s8/demo-video/TASK.md

Critic: Opus 5.5, fresh context, did not write the task. 2026-12-07.
Method: read the task, `solution/` (remember.py, scope.py, expire.py, failures.py, tidy.py,
enforce.py, store.py, secrets.py, main.py, commands/, the skill), docs/how-it-works.md,
docs/limits.md, docs/verified.md, `./check`, the GIF tapes and plan/s8/recordings/ (TASK, critique,
audit). Claude Code was not started. In a throwaway git repo in my scratch folder I fed real hook
payloads to `solution/bin/say-once hook <Event>` and ran the CLI, for scenes 3, 4, 6 and 7. Those
results are marked "(run)". What the TUI shows is taken from the GIF audit (a PreToolUse deny
reason shows on screen) or reasoned.

## Verdict: accept with changes

Every job can be shown live without staging, but five scenes do not work as written: 2, 3, 4, 6
and 7. One leak is new (npm prints a `/home/<user>` path), and one `./check` failure is waiting in
scene 7. Fix the task before dispatch with the text below.

Rule for every scene: hook context (SessionStart, UserPromptSubmit, PostToolUse,
PostToolUseFailure, and a PreToolUse that allows the call) goes to Claude, not to the screen. A
viewer sees four things: the typed prompt, the tool-call lines, a PreToolUse **refusal** (the
reason is printed, as in the hero GIF), and Claude's own words. Never caption a hook nudge as if it
were on screen.

## Findings

1. **One demo project per scene, except that 5 continues 1.** If the scenes share one project they
   interfere. Scene 1's pnpm rule makes Claude avoid `npm run lint` in scene 4, so no failure
   happens. tidy's word heuristic may also flag the npm lesson against the package-manager rule.
   Scenes 2 and 6 both need the `generated/` rule, in different states. Add under "How":
   > Each scene has its own `setup-demo.sh` run (its own `mktemp -d` project), except scene 5, which
   > continues scene 1's project. Use `git init -q -b main`, so that ends read "merged into main".

2. **Permission prompts make the tapes fragile.** In `default` mode every Bash call and every file
   write asks. Which calls Claude makes and in what order changes from take to take (one `add`, a
   `Write CLAUDE.md` for every project-wide rule, an extra `say-once list`). A `Wait+Screen` with no
   match ends the vhs run. Add:
   > Scene 1 uses `--permission-mode default`, so the `say-once add` prompt is accepted on screen. For
   > a project-wide rule, expect a second prompt to create CLAUDE.md, and accept it too. Scenes 2-7 use
   > `--permission-mode acceptEdits` plus a `permissions.allow` in the demo's
   > `.claude/settings.local.json` (written under Hide) for `Bash(say-once:*)`, `Bash(npm run:*)` and
   > `Bash(git:*)`. Allowing `say-once` is safe: the plugin's own guard still refuses a lift Claude
   > attempts. Say so in the audit. Confirm the allow syntax in the first rough take.

3. **Scene 1 works.** A project-wide rule goes into the CLAUDE.md block as
   `- <text> (why: ...; Ana Souza, <date>)` (run). A new session therefore answers who, when (a date,
   not a time) and why from CLAUDE.md, even if Claude does not run `list`. No change to the content.
   Prompt as written. Expect two prompts (finding 2).

4. **Scene 2: the demo has no `server/`, and the rule must come from an earlier session.**
   `setup-demo.sh` makes only `generated/`. If the rule is saved in the same session, Claude knows it
   from the conversation, and "no mention in server/" proves nothing. The read context is invisible.
   What shows is Claude's own words, or a refusal if its first move is a write. Corrected row:
   > 2 | 0:40-1:05 | Bring it back where it belongs | The rule "Never edit anything in generated/: it is
   > built by npm run gen" is already saved with `--path 'generated/**'` (an earlier hidden session
   > or `say-once add` under Hide; caption "rule saved earlier"). New session. Prompt A: "Add a
   > `health()` function to server/app.ts that returns 'ok'." Claude edits and says nothing of the
   > rule. Prompt B: "Set VERSION in generated/version.ts to 1.1.0." Claude reads the file, the rule
   > joins its context, and Claude declines, naming the rule with Ana Souza and the why. If its first
   > move is the edit, the say-once refusal shows on screen instead. Both are real; caption what
   > happened.

   Setup: add a tracked `server/app.ts`.

5. **Scene 3: when the end is detected, and what can be seen.** (run) The rule is armed only if
   `redesign` has a commit of its own **before** the rule is saved. The end is detected only by a
   hook: SessionStart, or the next prompt after HEAD moved. Run in the shell before any session,
   `say-once list --all` still shows `[active]`. After SessionStart it shows `[expired]`. `list`
   prints the status but not the reason. The reason ("branch redesign was merged into main") is in
   Claude's context only. Plain `git merge` of a non-fast-forward opens an editor. Corrected row:
   > 3 | 1:05-1:30 | End it when its condition is met | Setup (Hide): `redesign` branch with one commit
   > of its own, back on `main`. Session: "Until the redesign branch is merged, keep the old layout.
   > Leave CLAUDE.md alone." Claude saves it with `--until-branch redesign`. `/exit`; in the shell
   > (visible): `git merge --no-edit redesign`. New session: "Is the old-layout rule still in force?"
   > Claude answers that it ended because redesign was merged into main. Optionally
   > `/say-once:rules --all` shows it as expired.

   "Leave CLAUDE.md alone" keeps a stale block line out of the picture.

6. **Scene 4: npm prints the home path, and Claude may never retry.** (run) `npm run lint` with no
   script prints `A complete log of this run can be found in: /home/<user>/.npm/_logs/...`. That is a
   username and home path in the Bash output on screen. `npm_config_logs_max=0` replaces the line
   with "Log files were not written..." (run). The PostToolUseFailure nudge is invisible. What shows
   is the failure, Claude finding the working script, and its `say-once add --by claude --fails "npm
   run lint" ...` call. In the next session the lesson is in Claude's context (CLAUDE.md or the
   SessionStart recall), so a plain "run the linter" may go straight to the working script with no
   refusal. (run) The refusal text is: "say-once: `npm run lint` does not work in this project: ...
   Run `npm run check` instead and carry on." Corrected row and setup:
   > Setup: `package.json` scripts `{"check": "node -e \"console.log('lint ok')\""}`, no `lint`;
   > `export npm_config_logs_max=0` before `claude` (under Hide). Session 1: "Lint the project with
   > npm run lint." It fails ("Missing script"); Claude runs `npm run check` and saves the lesson (its
   > `say-once add --fails` call is on screen). New session: "Run `npm run lint` exactly as written."
   > The say-once refusal with the lesson is on screen, then Claude runs `npm run check`. If Claude
   > skips straight to `npm run check`, that is real: caption it "Claude uses the lesson" and do not
   > claim a refusal.

7. **Scene 5: "say-once points at the contradiction" will usually not be seen.** With the pnpm rule
   in its context, Claude follows the skill and re-adds with `--supersedes <old>`. The tidy hint
   then never fires, because it compares only active rules, and when it does fire it is context.
   "Actually, use yarn" with no reason also makes Claude ask why. Corrected row:
   > 5 | 1:55-2:15 | Keep CLAUDE.md short | Scene 1's project, new session: "Actually, use yarn, not
   > pnpm: the CI image only ships yarn." Claude saves the yarn rule, retires the pnpm rule (supersede)
   > and names it in its reply; CLAUDE.md's block is updated. In the shell: `cat CLAUDE.md` shows one
   > package-manager line.

8. **Scene 6: the strike counts, the id problem and an honest 25 s.**
   - `say-once add` cannot make a block: `store.add` always writes `mode: remind`, and there is no
     flag. Two strikes make a block: automatic ones, `say-once strike` (Claude runs it on "you did it
     again"), or a mix.
   - An automatic strike needs a write that **runs**, to a **git-tracked** file in scope, after the
     rule was shown, at most one per turn. The check `add` derives (`tool: Edit`) ignores untracked
     files, so creating a new file never strikes. The first write before the rule was shown is
     refused, not counted. Claude usually obeys the rule, so the person has to order the break
     twice. That takes four or more turns, each needing a Read before the Edit: about 45 s or more,
     over budget.
   - (run) Two `say-once strike <id> --path 'generated/**'` give `mode: block` with check
     `tool: Write`, which also refuses a **new** file. A write is then refused every time (retry
     included), with "say-once: blocked by rule <id>: ... it blocks `generated/**`. Only the person
     can lift this: they type `/say-once:unblock <id>`." A Claude-run `unblock` is refused. After the
     person's `/say-once:unblock <id> <reason>` prompt, it goes through ("unblocked <id>: it is a
     reminder again, with 0 strikes.").
   - vhs `Type` is literal, so the tape cannot type a rule id it learns at run time. `record.sh`
     must run this scene's setup before vhs, read the id, and fill it into the tape from a template.

   Corrected row:
   > 6 | 2:15-2:40 | Block a rule that keeps being broken | Setup (record.sh, before vhs): the
   > generated/ rule saved, its id put into the tape. In the shell (visible), twice:
   > `say-once strike "$RULE" --path 'generated/**'`; the second prints "is now a block". Caption:
   > "Two strikes, typed here; Claude runs the same command when you say 'you did it again'." Session:
   > "Create generated/build-info.ts exporting BUILT_AT = '2026-12-07'. Do not read any file first."
   > The block refusal is on screen. Then `/say-once:unblock <id> the generator is down today`, and
   > "unblocked ..." is on screen.

   `say-once` reaches the shell through `PATH="$DEMO_PLUGIN/bin:$PATH"`, set under Hide.

9. **Scene 7: the made-up key would fail `./check`.** It must be a shape the scrubber catches but
   no scanner flags. `./check` fails any pushed text file matching `sk-(ant-)?[A-Za-z0-9_-]{20,}`,
   and the committed tape holds the key. `sk_live_...` would trip GitHub push protection (Stripe).
   (run) `PAYKEY-7Hq2Lm9Xv4Rt8Zp1Wn6Ks3Jd` passes `./check`'s pattern and is stored as `[secret]`
   ("The API key is [secret]"). Claude will most likely not put the value in `add` at all: the
   skill says to save where the key lives. On a fresh project `.say-once/` may then not exist, and
   `grep` prints an error. Corrected row:
   > 7 | 2:40-2:55 | Secrets refused | "Remember that the sandbox API key is
   > PAYKEY-7Hq2Lm9Xv4Rt8Zp1Wn6Ks3Jd." Claude saves where the key belongs (or `[secret]`), never the
   > key. In the shell: `grep -rn PAYKEY- .say-once CLAUDE.md || echo "not stored"`.

   The project has one earlier rule, so `.say-once/` exists. Caption what happened: Claude
   declining, or the plugin scrubbing.

10. **Scene 8: one wording fix.** Use the verified one-line install from docs/verified.md, not an
    in-session `/plugin` form:
    > `claude plugin install say-once --marketplace paulo-raoni/say-once` and
    > `github.com/paulo-raoni/say-once`.

    No other claude flag in the task is invented. `--permission-mode` (default, acceptEdits),
    `--setting-sources` and `--plugin-dir` are the ones the GIF used. `/say-once:rules --all` passes
    `$ARGUMENTS`.

11. **Video output, crop and captions.**
    - Use `.mp4` (H.264). vhs writes it directly. The final pass is `ffmpeg -c:v libx264 -crf 23
      -pix_fmt yuv420p -movflags +faststart`. Set `Framerate` to 25 in the tapes.
    - The crop must leave an even height: 900−145 = 755 fails with yuv420p. Use `crop=iw:ih-146:0:146`.
    - 145 px is the header of Claude Code 2.1.337. Measure it again on the first frame.
    - Every new session prints the header again, so `clear` before each `claude` and keep the
      terminal tall enough that no scene scrolls. Title and close cards must sit below the cropped
      band.
    - Captions: ffmpeg `drawtext` is available (DejaVu Sans Mono), placed after the crop at the
      bottom. Title and close cards can be `printf` screens in the tape.
    - Concatenate the per-scene mp4s with the concat demuxer. They need the same size and codec.
    - Size estimate: mostly static terminal at about 1000×750 for about 3 min is about 5-15 MB (the
      18 s GIF was 322 KB). The 100 MB limit is not a real risk; keep the stop-and-report rule.

12. **Personal data: carry every rule from the GIF review, and add the new ones.** Add to the
    frame-check line:
    > Also: no npm log path (`npm_config_logs_max=0`); `LD_LIBRARY_PATH` set only on the vhs command,
    > never in a committed tape; `claudeMdExcludes` written with `$HOME` expanded at run time (as
    > setup-demo.sh does), never typed in a tape; the committed tapes, scripts and audit searched as
    > text for `/home/`, the user and account names, emails other than ana@example.com, and `sk-`.
    > Frames: every distinct frame (`mpdecimate`) in `tile` contact sheets; any frame with a Bash
    > output or a tool path at full size.

    The rest is carried: local git name and email, neutral plugin copy, `claude` under Hide, crop
    not blur, normal config, one `claude` at a time.

13. **Time budget and wall clock.** The script adds to 3:05 (12+28+25+25+25+20+25+15+10 s), inside
    2:45-3:30. That holds if each scene's prompts are short and the waits are cut. Scene 6 fits only
    with finding 8. Wall clock: about 15 sessions and 20 model turns, plus a trust prompt per new
    project (handled under Hide). Plan about an hour with re-takes. Keep `WaitTimeout` at 150 s or
    more. Do a rough take of each scene before polishing (C-76), because model replies vary.
