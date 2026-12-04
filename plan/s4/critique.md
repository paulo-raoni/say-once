Verdict: accept with changes

Critique of `plan/s4/TASK.md`, read against main at 25dd655 (S1 and S2 merged), README job 6,
`plan/slices.md`, `plan/testing.md` and the lanes in flight (`plan/s3`, `plan/s5`, `plan/s6`).

## Claims about main: what holds

Every named claim holds:
- the `check`, `mode` and `strikes` schema (`store.py:168-184`);
- `SAVE_WORDS` with `strike` (`remember.py:66`);
- `MODULES` with `enforce` after `scope` and `failures` (`main.py:18`);
- how `deny` and `context` answers merge (`main.py:120-144`);
- every `scope.py` name and signature: `was_shown(ctx, rule_id)` :331, `split_segments(command)`
  :204, `strip_assignments(words)` :221, `bash_touches(command, root, cwd=None)` :279, which returns
  `[(kind, relpaths, words)]`, `relpath_of(path, root, cwd=None)` :153,
  `glob_match(pattern, relpath, root=None)` :107, `in_scope(pattern, relpath, root=None)` :127,
  `prefix_matches(prefix, words)` :300, `refusal_line(rule, scope)` :405 and
  `context_line(rule, scope)` :410.

The findings below are about what the task asks for on top of these.

## Findings

1. **The cut order cuts the only route to a first strike.**
   - Evidence:
     - An automatic strike needs `check`, and only `say-once strike` sets it (task 1, 2).
     - Claude learns that `strike` exists only from item 5's line. SKILL.md has no word about
       `strike` or `unblock` (`SKILL.md:36-44`), and S6, which owns SKILL.md, is not asked to add
       one.
     - Cut item 5 and no rule ever gets a strike in a live session. Job 6 is then gone, though the
       tests stay green.
   - In practice, strikes come from the person saying "you did it again". Claude usually obeys a
     rule it was just shown: S2 already refuses the first write in scope (`scope.py:441-456`).
   - Change: item 5 is never cut. Cut first item 2's automatic counting, which item 5 replaces;
     keep the `check` matching, because item 3 needs it. Cut second the slash command, keeping the
     deny and the plain "unblock <id>" prompt.

2. **Automatic strikes count calls that never ran, and the announcement can be lost.**
   - Evidence:
     - `scope` runs before `enforce` (`main.py:18`).
     - For a scoped rule not yet shown, `scope.on_PreToolUse` marks it shown and denies the write
       (`scope.py:445-451`). In the same dispatch, `enforce` then sees `was_shown` true and strikes
       for a call that was refused.
     - The same happens when guard, S3's refuse-once, or the person's permission prompt stops the
       call.
     - `main.build_output` keeps contexts beside a deny, but S2 notes a denied call may not carry
       its context (`scope.py:455`). A strike-2 announcement sent there is lost while `announced`
       is set.
   - Change: count automatic strikes in `on_PostToolUse` (the call ran) and give the context line
     there. Keep the block deny in `on_PreToolUse`.

3. **Lifting a block bypasses the person through `forget`, `supersede` and `add --supersedes`.**
   - Evidence:
     - `cmd_forget` retires any rule with no person check (`remember.py:245-265`).
     - `add --supersedes` (`plan/s6/TASK.md:22`) and S6's new `supersede` (`plan/s6/TASK.md:152-156`)
       accept any active rule, and a blocked rule is active.
     - S6's tidy may itself suggest superseding the older duplicate. That is exactly the blocked
       rule after the person's "I told you" leads Claude to `add` a second copy (finding 5).
   - Claude cannot edit the rule file: guard refuses writes into `.say-once` (`guard.py:13`,
     `guard.py:116-147`). So these commands are the real bypass.
   - Change: `enforce.on_PreToolUse` denies these, when they name a rule in `mode` `block` and
     `unblock_ok` does not hold its id, with the same "only the person can lift a block" reason:
     - `say-once forget <id>`;
     - `say-once supersede <id> …`;
     - `say-once add … --supersedes <id>`.

     All of this stays inside `enforce.py`. Add a test for each.

4. **The person-only deny must match the CLI by its basename.**
   - Evidence: Claude calls the CLI as `"${CLAUDE_PLUGIN_ROOT}/bin/say-once" …`, which is what
     `commands/forget.md` shows, or as `say-once` on PATH (`SKILL.md:8`). `remember.is_save_command`
     already matches `os.path.basename(words[0]) == "say-once"` after stripping assignments
     (`remember.py:333-347`).
   - Change: state that the `unblock` deny and finding 3's denies match any segment of
     `split_segments` + `strip_assignments` whose first word has basename `say-once`, and also
     `python* … say_once_run.py`. Test the full-path form.

5. **The cue line competes with `remember`'s nudge, which says "add".**
   - Evidence:
     - "we agreed" is a strong cue in `remember.py:27`. It sets `pending`, and its NUDGE says "save
       it with `say-once add`" (`remember.py:48-50`).
     - The Stop backstop then blocks until a save command runs. `strike` counts as a save
       (`remember.py:66`), so a strike satisfies it, but only if Claude chooses strike over add.
   - Change: item 5's line also says "strike the existing rule; do not add a second copy of it".
     Drop "we agreed" from S4's cue list, since `remember` owns it.
   - Bare "again" fires on "try again" and "run the tests again", and invites false strikes from
     haiku. Use phrases instead: "did it again", "again you", "not again", "I told you", "I already
     said/told", "how many times".

6. **Several points are left open; the executor will have to guess.**
   - Specify each:
     - (a) **Where `strike --why` goes.** No schema field holds a strike's incident, and writing it
       into `why` would overwrite the reason the block refusal must show. The executor may do it.
       Print `--why` and do not store it, or drop the option. Store `unblock --why` in
       `status_reason`.
     - (b) **"Named in this turn's prompt"** needs a state key the task does not name. Either name
       it (`named`, ids, cleared on `UserPromptSubmit`) or drop the condition; with finding 1 it is
       cut anyway.
     - (c) **"Words overlap the prompt"**: say lowercase words of 4+ letters, a small stop list, at
       least one shared word; otherwise the newest 3 global rules.
     - (d) **`strike` on a rule already in `block` mode**: report "already blocked" and change
       nothing.
     - (e) **No data dir** (state calls are no-ops): no automatic strikes, because the
       once-per-turn cap cannot hold. Say what `unblock` does then. Suggested: the deny holds, and
       the reason adds that the person can run it in their own terminal.
     - (f) **"Use the same line shape as `refusal_line`" conflicts with its text.** That text says
       "Retry if your change follows it" (`scope.py:405-407`), which is wrong for a block. Build
       the line from `scope._body(rule)`: it holds the text, why, who, date and id. Name that
       private import as allowed.
     - (g) **`check` on a rule that is not about a tool call** (a style rule) cannot be struck.
       Say the CLI refuses with a plain line Claude can relay.

7. **A Bash "write" is too broad for a deny that holds every time.**
   - Evidence: `bash_touches` marks every segment that is not a known read as "write" when it has
     a path word (`scope.py:291-295`). So these are all writes into `web/legacy/**` and would be
     denied forever:
     - `git add web/legacy/x`;
     - `python web/legacy/build.py`;
     - `cp web/legacy/a /tmp`.
   - S2 can afford this because it refuses once; a block cannot.
   - Change: deny a Bash call only when a redirect target matches, or the command is a known writer
     (`sed -i`, `tee`, `rm`, `touch`, `truncate`, the destination of `cp`/`mv`, `perl -i`). Other
     Bash touches get the context line only. Test `git add web/legacy/x` passes.

8. **The e2e and the visible result count strikes wrongly, or let Claude never try.**
   - **e2e:**
     - A rule added with no `--path` is global and recalled at start (`remember.py:300-306`), so
       haiku will likely decline to edit and never be denied. "Expect the write denied" then
       fails, though the block works.
     - Change: seed it with `--path "web/legacy/**"` so it is not recalled. Assert that the file is
       unchanged (hard) and that the block reason is in the transcript (record it if missing).
     - Session 2 must try the slash form first. Record whether `UserPromptSubmit` saw it, and
       whether its prompt held the typed `/say-once:unblock <id>` or the expansion; either holds
       "unblock" and the id. Use the plain prompt only as a recorded fallback. Otherwise the plain
       prompt hides a slash path that does not work.
   - **Visible result:**
     - One "you did it again" gives 1 strike. Under item 2, the third attempt is then strike 2 and
       "goes ahead", so step 3 is not refused.
     - A person who asks Claude to edit is not Claude breaking a rule.
     - Change: script it as rule → Claude edits → "you did it again" (strike 1) → edit → "you did
       it again" (strike 2, block) → next attempt refused → `/say-once:unblock <id>` → it goes
       through.

9. **Secrets: one gap.**
   - `store.get` validates but does not scrub on read (`store.py:408-414`). Every outgoing line
     built from a hand-edited file must go through `secrets.scrub` with the env values and the
     entropy step. That covers the rule text, why, `said_by_name` and the check, as
     `scope._answer` does (`scope.py:425-438`).
   - For `strike`, check `--command`/`--path` with `secrets.scrub` before calling `store.update`.
     Do not rely on the store's silent redaction; the refusal names no value.
   - Otherwise the task is sound: state holds ids only, and `mode`/`strikes` are system fields
     outside the scrub.

10. **Size: half a day as written is tight; with finding 1's cut (automatic counting) it fits.**
    - Nothing is built beyond job 6, except "named in this turn's prompt" and the cross-turn
      `announced` key. Both go with the cut.
    - `announced` is not reset on compaction: S1 resets only `shown`, `refused` and `fails_refused`
      (`remember.py:69`). If it is kept, `enforce.on_SessionStart` resets it on `source` =
      `compact`.
