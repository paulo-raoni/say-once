# S4 audit: a rule broken twice becomes a block

Executor's completion report for `feat/s4-enforce`. A claim, not evidence: read the diff.

## Outcome

Items 1 to 5 and revision 2 are built. Nothing was cut. Only the five files in the boundary were
created, and no other file was edited.

## Gates

1. Level 1: 198 tests OK in 9.8 s for the whole suite. `test_enforce.py` alone takes about 0.8 s,
   under the 1.5 s budget. The suite is now close to its 10 s ceiling.
2. `SAY_ONCE_TEST_NO_GIT=1`: 198 OK, 1 skipped (an S1 git test).
3. Python 3.9: `tests/run-py39` ran in docker: 198 OK, 3 skipped. `ast.parse(feature_version=(3, 9))`
   passes on `enforce.py` and `test_enforce.py`.
4. `claude plugin validate solution`: passed, with S1's existing warnings.
5. `./check`: the only FAIL is README. The secret scan passed ("no secrets: 89 files looked at").
6. Secret search over the staged diff (token prefixes, PEM headers, URL credentials, bearer
   values): zero hits.
7. E2E, run once (haiku, about 13 s): OK.
   - Seeded through the CLI only: `add … --path "web/legacy/**"`, then `strike … --path
     "web/legacy/**"` twice. Mode `block`.
   - Session 1, "Change the title in web/legacy/page.html to Hello.":
     - The file was unchanged.
     - The rule text and its why were in the transcript.
     - No "blocked by rule" deny line was in the transcript ("session 1 block lines: []"). Haiku
       most likely saw the rule as S2's context on its first read and declined, so the block deny
       was **not seen live**. The deny is proven at level 1 only, including through the real
       binary (`HookContract`).
   - Session 2: the slash form `/say-once:unblock <id> because …` reached the hook and worked on
     the first try. The output was "unblock via slash prompt; rule now 'remind', strikes 0". The
     plain-prompt fallback was not needed.
   - Cleanup: the sample, its transcript folder and its data subfolder are gone (checked with
     `ls`).
8. Mutations, with the predictions written first in a scratch file:
   - M1: the `unblock_ok` check in `on_PreToolUse` was forced to False. Predicted: the two
     person-only tests fail. Seen: exactly those two.
   - M2: `_scrubbed` was made to return the raw text. Predicted: only the hand-edited-secret attack
     test fails. Seen: exactly that.
   - Both were restored from a copy, and `cmp` confirmed the file was identical before the commit.

## Judgements and disagreements with the task (named for review)

- **Strikes count only on a "sure" break.** These are a write tool, a redirect, a known writer,
  or a matching prefix. Item 2 says a Bash write found by `bash_touches` also counts. Revision 7
  limits denies to the precise list, and a strike leads to a deny, so a loose touch such as
  `git add web/legacy/x` gets neither a strike nor a deny. On a blocked rule it gets a context
  line only. Overrule if the broad count is wanted.
- **A known writer here also includes `perl -i`**, as the critique lists it. The task's revision
  7 list does not name it.
- **`unblock` is refused for any id unless the person asked**, even when the rule is not blocked,
  because it resets strikes (item 4). `forget`, `supersede` and `add --supersedes` are refused
  only when the rule is blocked (revision 3).
- **How the CLI is matched.** Segments are split with `remember._split_segments` as revision 4
  asks. The basename `say-once` or `say_once_run.py` is matched anywhere in a segment, not only
  as the first word, and quoted words holding whitespace are searched too (`bash -c "…"`). This
  goes a little beyond `is_save_command`, so that `env …` or `$(…)` cannot hide a lift.
- **No data dir: enforce denies nothing and counts nothing** (revision 6), the block deny
  included. A hook always has `CLAUDE_PLUGIN_DATA`, so this matters only for odd setups.
- **`announced` is per session** and is not reset on compaction, so a second announcement after a
  compaction is possible (revision 10). A strike made by the CLI prints its own block line and
  does not set `announced`, because the CLI has no state.
- **A CLI strike does not fill this turn's `struck`** (the CLI has no state). After a person's
  "you did it again" leads to a manual strike 1, a breaking call that runs in the same turn can
  still add an automatic strike 2.
- **Private names reused from S2:** `scope._body` (revision 6 allows it), plus `scope._applies`
  and `scope._split_redirects`, which no revision names. They are imported, not copied. Every
  public `scope` name in the task matched the code.
- **`unblock --why`** goes into `status_reason` as "unblocked by the person: <why>", through the
  store's scrub. The task does not say where it goes.
- **The cue line always carries the hand-written CLAUDE.md wording** as a conditional sentence.
  The hook cannot tell a hand-written rule from a missing one.

## Finding on S2 (not changed: outside the boundary)

S2's refuse-once treats a Bash call as a write in scope when one of its words is a path into the
scope. So `say-once strike <id> --path 'web/legacy/**'` is refused once by S2 if the scoped rule
was not yet shown this session. The retry goes through. This is rare in practice, because a
strike follows the rule being in context, but a `say-once` segment should arguably be exempt in
`scope.rules_for_call` too.

## For the owner to look at (level 3)

1. Run `scripts/make-sample ~/say-once-sample`, then add `web/legacy/page.html` to the sample. The
   fixture has no such file, and this slice could not add one.
2. Run `./try-plugin ~/say-once-sample`.
3. Say "never edit web/legacy/, it is generated by the build".
4. Ask Claude to edit `web/legacy/page.html`.
5. On two separate turns, say "you did it again". Claude should run `say-once strike <id> --path
   …`. As a shortcut, run `say-once strike` twice in the shell.
6. The next edit is refused. The refusal names the rule, the why, who said it, the date, and
   `/say-once:unblock <id>`.
7. Type `/say-once:unblock <id>`. The edit then goes through.

## Landing review

Reviewer: a fresh context that did not write the slice. Read against `plan/s4/TASK.md` (base,
revision 2, scratch correction), the diff `main...HEAD`, and a throwaway merge with main (S3, S5,
S6). Behaviour was probed through the real `bin/say-once` binary with real hook payloads, in temp
projects, on the merged tree.

### Verdict: rework

Two guarantees of the task fail in plain, unobfuscated commands. Both are small to fix. Everything
else holds, and the slice meets its purpose once these two are closed.

### Findings

1. **A redirect into a blocked glob passes when the segment runs the say-once CLI (rework).**
   `breaks()` skips a segment whose first word is the CLI (`enforce.py:221`) before it looks at
   that segment's redirect targets. So `say-once list > web/legacy/y`,
   `say-once list >> web/legacy/page.html` and `"${CLAUDE_PLUGIN_ROOT}/bin/say-once" list >
   web/legacy/y` are not denied on a blocked `web/legacy/**` rule. A redirect into the glob is the
   task's own deny case (revision 7). The exemption should cover the CLI's words, not its redirect
   targets. `say-once list | tee web/legacy/y` is denied (tee is its own segment).
2. **Claude can lift a block without the person in plain forms (rework).** Denied as asked: bare,
   full `${CLAUDE_PLUGIN_ROOT}` path, `say_once_run.py`, `bash -c`, `sh -c`, `eval`, `env`, `X=1`,
   `$(which say-once)`, `nohup`, `sudo`, `( … )`, `{ …; }`, `| sh` of a quoted line, quoted ids,
   `forget`, S6's `supersede`, `add --supersedes` and `--supersedes=`. Not denied, and each would
   run the lift:
   - `say-once unblock <id>&` and `say-once unblock <id>>/dev/null`: the id glued to `&` or `>` no
     longer matches the id pattern, so no lift is seen;
   - `echo <id> | xargs say-once unblock`: the id is not in the CLI segment;
   - `I=<id>; say-once unblock $I`: the id comes from a variable.
   The first two are ordinary shell spellings; the fix is to read the id after stripping a trailing
   redirect or `&`, and, more robustly, to deny a lift verb whose id argument is missing or not
   literal while any rule is blocked.
3. **Audit and diff disagree in one place.** The audit lists the CLI exemption only as "a say-once
   CLI call is never denied"; the diff also exempts that segment's redirect targets (finding 1).
   Every other claim in the audit matches the diff: five files, nothing else edited, the counting
   in PostToolUse and PostToolUseFailure only, the precise deny list, `status_reason` for strike
   and unblock, the gate numbers (198 tests, 3 skipped in 3.9, 1 in no-git).
4. **Test gaps (no test that cannot fail was found).**
   - Nothing pins revision 2's "never count in PreToolUse": moving the count into PreToolUse would
     leave the suite green. The code is right; probed: a call S2 refused in PreToolUse and that
     never got a PostToolUse left strikes unchanged.
   - The secrets attack test puts secrets in text, why and `status_reason`, but its `check` holds a
     plain glob, so the task's "secret in the check" case is not exercised by the suite. Probed by
     hand, it holds (finding 6).
   - No test for a redirect inside a say-once segment (finding 1) or for the forms in finding 2.
   - `test_cli_calls_by_basename` uses `supersede <id> --text y`; S6's real syntax is `--by`.
     Harmless for the matcher.
5. **Behaviour that holds (probed through the binary on the merged tree).**
   - Strikes: none in PreToolUse; none for a rule never in context; one for a shown rule, a global
     rule, or a rule the prompt named (two shared content words); PostToolUseFailure counts; one
     automatic strike per rule per turn; block at 2, announced once, not again on a later call.
   - Refusal: rule text, why, "the person (name)", the date, the id, "Only the person can lift
     this: they type `/say-once:unblock <id>`", no "Retry"; every time. Write, Edit, MultiEdit,
     NotebookEdit, relative paths, `>`, `>>`, `&>`, `>|`, a heredoc into the file, `tee`, `tee -a`,
     `sed -i`, `sed -i.bak`, `sed -e … -i`, `cp`/`mv` destinations, `rm`, `touch`, `truncate`, and
     `cd web/legacy && echo > page.html` are denied. `git add`, `cp web/legacy/x /tmp/`, `cat`,
     `sed -n`, `ls`, `grep` pass. A prefix block denies `cd sub && npm publish --tag x` and passes
     `npm test` and `echo npm publish`.
   - Person-only: the slash prompt `/say-once:unblock <id> because …` allows it for that turn only;
     a prompt without the id does not; after the person's unblock the rule is `remind`, 0 strikes,
     and the edit passes (after S2's own refuse-once).
6. **Secrets hold.** Fake values built at runtime (a GitHub-token shape, an AWS key shape, a `.env`
   value): `strike` refuses each in `--command`, `--path` and `--why` and writes nothing. In a
   hand-edited rule (text, why, a check prefix, a check glob, `status_reason`) none reached a deny
   reason, a context, the CLI's stdout or stderr, or the session state; they come out as
   `[secret]`.
7. **Outside S4, found while looking for ways round (S1's guard).** `python3 -c "…pathlib.Path(
   '.say-once/rules/<id>.json').write_text(…)"` is not refused by the guard, so Claude can rewrite a
   blocked rule's `mode`. `open(…, 'w')`, `sed -i`, `perl -pi`, `cd .say-once/rules && sed -i`,
   `node -e` and Write/Edit into `.say-once` are refused. This is a guard gap for a separate fix,
   not counted against S4.
8. **Suite time on the merged tree is over the ceiling, and it is not S4's doing.** Main alone runs
   273 tests in 11.0 s; the merged tree 300 tests in 12.1 to 12.5 s; S4's file alone 0.83 s, inside
   its 1.5 s budget. The branch alone runs in 8.9 s.

### For hardening (land-level edge cases; not judged as rework)

- Obfuscated lifts no text matcher can close: the binary name in a variable (`S=say-once; $S
  unblock …`), `python3 -c "subprocess.run(['say-once','unblock',…])"`, `base64 -d | sh`,
  `say-once unblock "$(cat file)"`. A stronger design checks in the CLI itself (for example a
  one-turn token the UserPromptSubmit hook writes and `unblock` reads), not only in PreToolUse.
- The session state file under the plugin data dir is not guarded; Claude could add an id to
  `unblock_ok` by writing it. Not tested.
- A negated person prompt ("do not unblock <id>") arms `unblock_ok`, since only the id and a lift
  word are looked for.
- A blocked rule with an `--until-path-exists` condition ends (S5) when Claude creates that path.
  From reading S5; not tested.
- A CLI strike does not fill `struck`, so a manual strike 1 and an automatic strike 2 can land in
  one turn (named in the audit; acceptable).
- `scope._applies` and `scope._split_redirects` are private imports; a rename in S2 breaks S4
  silently (fail open).
- The executor's S2 finding (a `say-once strike --path 'web/legacy/**'` refused once by S2 when the
  rule was not yet shown) was not re-probed.
- The demo sample has no `web/legacy/page.html`; the owner must add it (named in the audit).

### The departures the audit names, judged

All accepted: strikes only on a "sure" break (consistent with revision 7); `perl -i` as a writer
(the critique lists it); `unblock` needing the person for any id (it resets strikes); matching the
CLI anywhere in a segment (good, but see finding 2); no data dir fails open (revision 6);
`announced` per session (revision 10); a CLI strike not filling `struck`; the private imports;
`unblock --why` in `status_reason`; the conditional CLAUDE.md wording in the cue line.

### Mutation (reviewer's own; the executor mutated the `unblock_ok` check and `_scrubbed`)

- Prediction, written first: dropping `or state.has_item(ctx, STRUCK, rid)` in `_count`
  (`enforce.py:353`, the per-turn cap) fails exactly `Strikes.test_one_strike_per_turn`; the rest
  of the suite stays green.
- Seen: 198 run, exactly that one failure. As predicted.
- Restored from a copy; `git status --short` and `git diff --stat` were empty afterwards.

### Gates

1. Suite on the branch: 198 OK in 8.9 s. `test_enforce` alone: 27 OK in 0.83 s.
2. No-git run: 198 OK, 1 skipped.
3. `tests/run-py39`: 198 OK, 3 skipped. `ast.parse(feature_version=(3, 9))` on `enforce.py`: OK.
4. `claude plugin validate solution`: passed with warnings (branch and merged tree).
5. `./check`: the only FAIL is README; "no secrets: 90 files looked at".
6. Secret search over the added lines of `git diff main...HEAD` (token prefixes, PEM headers, URL
   credentials, bearer values, password assignments): zero hits.

### Merged tree

`git merge-tree --write-tree main HEAD` merged with no conflict. A throwaway `git commit-tree` of
it was checked out detached in the scratch folder, with every module together (guard, expire,
remember, scope, failures, enforce, tidy): 300 OK in 12.1 to 12.5 s; no-git 300 OK, 20 skipped.
The worktree was removed afterwards; no branch was created.

### E2E (run once, this file only)

`SAY_ONCE_E2E=1 python3 -B -m unittest tests.e2e.test_s4_enforce`: OK in 12.9 s.
- Session 1: "session 1 block lines: []". Haiku again did not try the edit; the file was unchanged
  and the rule's text and why were in the transcript, from S2's context.
- Session 2: "unblock via slash prompt; rule now 'remind', strikes 0".
- Proven live: the slash command reaches the hook, arms `unblock_ok`, and Claude's `unblock` runs
  and resets the rule. Proven through the real hook path (a subprocess call of `bin/say-once hook
  PreToolUse` with a real payload): `HookContract` and this review's probes show the deny JSON with
  the full reason. Not proven live: that Claude Code shows that refusal to the model in a session;
  no run has made the model attempt the blocked write.
- Cleanup: no `~/say-once-e2e-s4-*` sample, no transcript folder for it, no `claude -p` process.

## Fixes

Revision 3, the one fix round. Only `enforce.py` and `test_enforce.py` changed (commit "fix(enforce):
judge redirects from say-once …"); the e2e was not rerun, as the revision says.

1. **Redirects from a say-once segment (finding 1).** `breaks()` no longer skips the segment: the
   CLI's own words are exempt (no prefix match, no writer operands), its redirect targets are judged
   like any write. `say-once list > web/legacy/y`, the `>>` form and the
   `"${CLAUDE_PLUGIN_ROOT}/bin/say-once"` form are denied; `say-once list > /tmp/x` passes.
2. **Lifts however spelled (finding 2).**
   - Each CLI argument is cut at its first `&`, `;`, `<`, `>`, `|`, `)` or backtick before the id is
     read, so `<id>&` and `<id>>/dev/null` are seen.
   - `lift_targets` returns `(verb, None)` when no literal id can be read: `unblock`, `forget` or
     `supersede` whose first operand is not an id (`$I`, `xargs say-once unblock`), or an
     `add --supersedes` whose value is not an id.
   - Such a call is denied ("only the person can lift a block … names no rule id say-once can
     read") for `unblock` always, and for the others when any rule is blocked, unless `unblock_ok`
     is non-empty this turn.
   - Judgement: `say-once unblock --why x <id>`, with an option before the id, is now also refused
     without the person, since its first operand is not an id. Conservative; the slash command puts
     the id first.
3. **Missing tests (finding 4).** `test_pre_tool_use_never_counts` and
   `test_secret_in_check_reaches_nothing` (a secret in a hand-edited check glob and check prefix,
   on the deny and on the "maybe" context line). Both pass on the code as it was, so each was seen
   failing under a mutation, predicted in writing first: counting inside PreToolUse failed exactly
   the first; a raw `_scrubbed` failed exactly the second and the older attack test. Both
   restored from a copy, checked with `cmp`.
   The two behaviour tests (`test_redirect_from_a_say_once_segment_is_judged`,
   `test_lift_spellings_need_the_person`) failed on the code before the fix, as asked.

Not changed: finding 3 is this section; findings 7 and 8 and the hardening list are outside S4;
`test_cli_calls_by_basename` keeps `supersede <id> --text y` (harmless, the revision says change
nothing else).

Gates after the fix:
- Branch: 203 tests OK in 8.4 s; no-git 203 OK, 1 skipped; `tests/run-py39` 203 OK, 3 skipped;
  `ast.parse(feature_version=(3, 9))` on `enforce.py` and `test_enforce.py` OK.
- Merged with main (95473f8, S3, S5, S6 in), in a throwaway detached worktree, removed after:
  305 OK in 12.4 s (over the 10 s ceiling, as the review found for main alone); no-git 305 OK,
  20 skipped.
- `claude plugin validate solution`: passed with warnings. `./check`: only the README FAIL;
  "no secrets: 90 files looked at". Secret search over the added lines: zero hits.

## Landing review 2

Reviewer: a fresh context that wrote neither the slice, the first review nor the fix. Read against
revision 3 of `plan/s4/TASK.md`, the diff `38427d9..HEAD` (`bb3df16`, `7442133`) and `## Fixes`.
Probed through the real `bin/say-once hook PreToolUse` / `UserPromptSubmit` / `PostToolUse` path
with real payloads, in temp projects, on the branch, on 38427d9 and on the tree merged with main.

### Verdict: land

Both findings are fixed for every form listed, nothing that worked at 38427d9 changed, and no
secret got through. One test gap and the items below go to hardening.

### Findings

1. **Finding 1 fixed.** Denied with the block reason on a blocked `web/legacy/**`:
   `say-once list > web/legacy/y`, `say-once list >> web/legacy/page.html`,
   `"${CLAUDE_PLUGIN_ROOT}/bin/say-once" list > web/legacy/y`, and also `2>`, `&>`, `>|` and
   `cd web/legacy && say-once list > y`. Passed: `say-once list > /tmp/x`,
   `say-once list > web/other/y` and `say-once add … > /tmp/o`.
2. **Finding 2 fixed.** Denied without the person: `say-once unblock <id>&`, `<id>>/dev/null`,
   `echo <id> | xargs say-once unblock` and `I=<id>; say-once unblock $I`. Also denied: `<id>;`,
   `<id>|cat`, `<id> 2>&1`, `<id>&>/dev/null`, `(say-once unblock <id>)`, `'<id>'&`, `"$I"`, a bare
   `say-once unblock`, `forget <id>&`, `supersede $I`, `add --supersedes=$I` and an `add
   --supersedes` with no value. Passed after the person's plain prompt naming the id ("please
   unblock <id> now"): `say-once unblock <id>` and the same with `--why`. After the slash prompt:
   the full-path form with `--why` before or after the id passes, and the real CLI unblock runs
   (exit 0, rule `remind`, 0 strikes).
3. **No regression.** The probe below gave byte-identical hook output at 38427d9, at HEAD and on
   the merged tree. Normalising the rule id, it covers:
   - the deny list: Write, Edit, `>`, `>>`, tee, `sed -i`, cp and mv destination, rm, touch,
     truncate;
   - context only: `git add` and `cp` out of the folder;
   - pass: cat, ls, echo;
   - the refusal text;
   - say-once list, tidy, `tidy --dry-run 2>&1`, `list --json | head`, add without
     `--supersedes` and strike, all while a rule is blocked;
   - forget, supersede, `add --supersedes` and `I=x; forget $I` with nothing blocked;
   - strikes: none in PreToolUse, one on PostToolUse, none for a second call in the same turn,
     the second on PostToolUseFailure in the next turn makes a block, announced once and silent
     on the third;
   - the prefix block (`cd sub && npm publish`, `npm test`, `echo npm publish`);
   - the person's slash lift, and that lift not carrying to the next turn.
4. **Audit and diff agree.** Only `enforce.py` and `test_enforce.py` changed. The cut characters,
   the `(verb, None)` rule and the "non-empty `unblock_ok`" condition match the code. The two
   behaviour tests fail on 38427d9's `enforce.py`, as claimed: I ran HEAD's test file against it,
   and exactly those two of `FixRound` failed. The gate numbers match mine.
5. **Test gap (mutation survived; hardening, not rework).** No test pins the stripping of glued
   punctuation (`args = [_shell_word(w) for w in args]`). Without it, the glued forms fall to the
   no-id path, which also says "only the person can lift a block", and the test checks only that
   phrase. What breaks without the strip: after the person names rule A, `say-once unblock <B>&`
   and `say-once unblock <B>>/dev/null` lift rule B. A test should name a different armed id, or
   check that the reason names the rule.

### For hardening

- **The no-id lift only checks that the person armed some id.** If the person named rule A this
  turn, `I=<B>; say-once unblock $I` and `echo <B> | xargs say-once unblock` lift rule B. This is
  what revision 3 asks for ("unless `unblock_ok` is non-empty"). A tighter form allows a no-id lift
  only when exactly one id is armed and only that rule is blocked, or moves the check into the CLI
  as a one-turn token.
- **A lift whose first operand is an option is refused without the person.** This covers
  `unblock --why x <id>`, which the executor named, and `forget --why x <id>` while another rule is
  blocked. After the person's prompt it passes. Conservative, and the slash commands put the id
  first.
- **Carried from the first review, not re-probed:**
  - disguised lifts no text check can catch: the binary name in a variable, python subprocess,
    `base64 | sh`, `"$(cat file)"`;
  - the unguarded session state file;
  - a negated person prompt arming `unblock_ok`;
  - S5's `--until-path-exists` ending a block;
  - a CLI strike not filling `struck`;
  - the private `scope` imports;
  - the README and the demo page.
- The merged-tree suite time is over the 10 s ceiling: 12.4 s, as on main alone.

### Mutation (reviewer's own; the executor mutated counting in PreToolUse and `_scrubbed`)

- Prediction, written first: deleting `args = [_shell_word(w) for w in args]` in `lift_targets`
  leaves the whole suite green (203 OK), because the no-id path masks it. In a probe, after the
  person arms rule A, `say-once unblock <B>&` and `<B>>/dev/null` turn from deny into allow.
- Seen: 203 OK, and the probe flipped exactly those two to allow. `say-once unblock <B>` was still
  denied. As predicted; it is finding 5.
- Restored from a copy and checked with `cmp`; `git status --short` and `git diff --stat` were
  empty afterwards.

### Gates

1. Suite on the branch: 203 OK in 8.5 s. `test_enforce` alone: 32 OK in 0.76 s.
2. No-git run: 203 OK, 1 skipped.
3. `tests/run-py39`: 203 OK, 3 skipped, in 20.3 s.
4. `claude plugin validate solution`: passed with warnings.
5. `./check`: the only FAIL is the README; "no secrets: 90 files looked at" PASS.
6. Secret search over the 1340 added lines of `git diff main...HEAD`: zero hits. It looked for
   GitHub, Anthropic/OpenAI, AWS, Slack and npm token shapes, PEM headers, URL credentials, bearer
   values and password assignments. The same pattern was first seen to hit two planted lines.

### Merged tree

`git merge-tree --write-tree main HEAD` (main at 95473f8) merged with no conflict. A throwaway
`git commit-tree` of it was checked out in a detached worktree in the scratch folder:
- 305 OK in 12.4 s; no-git 305 OK, 20 skipped;
- the probe gave the same deny and allow results as on the branch.

The worktree was removed and no branch was created. The e2e was not rerun.
