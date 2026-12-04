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
