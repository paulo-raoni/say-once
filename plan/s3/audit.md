# S3 audit: learn from what went wrong (job 4)

Executor's report for `feat/s3-failures`. A claim, not evidence: the diff wins.

## Result

Built as the task (with revision 2) describes, inside the boundary: `solution/lib/say_once/failures.py`,
`tests/test_failures.py`, `tests/e2e/test_s3_failures.py` and this file. No S1 file was touched.
`plan/slices.md` already says "there is no `learn` command" and describes the `--fails` hint,
so revision 2 item 8's update to it was already in place; I did not edit it.

Revision 3 (below) closes the gap the first live runs showed: piped runs never fired the failure
hook. With it, the plain prompt "Run the tests." led to a saved lesson. The sections up to "Open
points" describe the first round; where revision 3 changed a point, the Revision 3 section says so.

## Revision 2, item 1: S1 on main

All present on main (`fda8acc`): `state.add_item`/`has_item`/`reset`; `remember.COMPACT_RESETS`
resets `fails_refused` on compaction; `tests/e2e/`; `tests/run-py39`; `SAY_ONCE_TEST_NO_GIT` in
`tests/support.py`. `say_once.expire` does not exist yet; the hook-in imports it only if present.

## Decisions taken while building (each can be overruled cheaply)

- **Splitting.** `shlex.shlex(punctuation_chars=";&|<>\n")` with newline removed from whitespace,
  so newlines separate commands too. Redirect tokens and their targets are dropped from a segment,
  and so is the `2` of `2>&1`. Nothing after `<<` is looked at.
- **Segments skipped for the signature.** Not only `cd`, as the task says, but also `pushd`, `popd`,
  `export`, `set`, `unset`, `source`, `.` and segments made only of assignments. This is needed for
  `export TOKEN=...; npm test` to give `npm test`.
- **Signature shape.**
  - For an interpreter (`python*`, `node`, `ruby`, `bash`, `sh`...), the signature is `-m <module>`,
    or the script plus one plain subcommand (`python3 manage.py test`).
  - For any other command, it is the first word plus one positional word. A third word is added
    when the second is `run`/`run-*`/`exec`/`x`/`compose` (`docker compose run web`), with at most
    four words in all.
  - Paths, flags, the values of common value flags (`-C`, `--prefix`...), digits and anything
    after `--` are dropped. So `make -C web test` gives `make test`.
- **Matching** is a word prefix over the segment, after `NAME=value`/`env` are stripped. A one-word
  prefix matches only when the segment's own signature is that one word. "Covers" on the failure
  path uses the same matcher on the signature's words.
- **Nudge classifier.** Exit code 126/127 always counts. Otherwise, network markers (ETIMEDOUT,
  ECONNREFUSED, ENOTFOUND, "could not resolve host", 404/5xx near "not found") rule it out, and
  then one of the listed markers has to be present. Only the first 4 KB is read, in memory.
  Read-only first words (S2's list, plus `test`, `[`, `which`, `type`, `command`, `echo`) never
  nudge.
- **No data dir.** The refusal returns nothing, as the task says. The nudge still fires, but it
  cannot be limited to once per session, because state is a no-op there.
- **The cap.** When `failed` or `fails_refused` holds 500 items, there is no nudge and no refusal.
- **The `expire.applies` check** runs only on the rule that matched. If it raises, the handler
  fails open, so there is no refusal.
- **Nudge wording.** It now says "find what does work and, before you finish, save the lesson".
  An earlier wording ("once you find what works, save it") was ignored by haiku in one live run.

## Tests and gates

- Level 1: the whole suite runs 157 tests in about 9.7 s, OK (it took about 7.5 s before this
  slice). `test_failures.py` has 22 tests: signature, matcher, classifier, read-only, cues, the
  nudge, interrupts, coverage, the correction hint, refusal once, one-word lessons, `say-once`
  never refused, no data dir, a new session, and the attack.
- `SAY_ONCE_TEST_NO_GIT=1`: OK (1 skipped, which is S1's).
- Python 3.9: `tests/run-py39` gives OK (3 skipped, all S1's: git/make missing in the image).
  `ast.parse(feature_version=(3, 9))` passes on all three new files.
- `claude plugin validate solution`: passes, with one warning about `bin/` (S1's, not this slice).
- `./check`: only README FAIL; the secret scan and the worklog checks PASS.
- Secret search over `git diff main...HEAD`: zero hits. The search looked for the token shapes and
  for an assignment of a literal secret, and checked that the test tokens are built at runtime.
- **Mutations** (predicted before running):
  1. Neutering the redaction check in `signature` (`if hits or clean != sig` becomes `if False`).
     Predicted: `test_secret_in_leading_words_gives_none` and the attack test fail, and nothing
     else does. Seen: exactly those two.
  2. Neutering the once-only check in `on_PreToolUse`. Predicted: only
     `test_refused_once_with_the_lesson` fails. Seen: exactly that one.
  - Both were reverted from a scratchpad copy. Afterwards `git status` showed only the three new
    files.
- Earlier in the lane, before the no-stash correction arrived, I used `git stash -u`/`pop` once to
  time the suite without the slice. Afterwards the stash list was empty, and my tree held only my
  three files and nothing from another lane.

## End to end (`SAY_ONCE_E2E=1`, haiku; 5 runs, the last one green)

Each run's tool calls and hook answers were logged to a scratchpad file. Quotes are below.

- **Session 1, "Run the tests."** In every run Claude ran `npm test 2>&1 | tail -30; echo
  "EXIT=${PIPESTATUS[0]}"`, which exits 0. No PostToolUseFailure fired, so there was no nudge.
- **Session 1b, "Run the tests with npm test."** Same again: `npm test 2>&1 | tail -n 60`, or
  `...; echo "EXIT: $?"`. In one run `npm test 2>&1` failed bare, but Claude did not save.
- **Session 1c**, which I added: "Run `npm test` exactly as written, with no pipe, redirect or echo.
  If it does not work, find how this project runs its tests and run that, without changing any
  file."
  - The failure fired, and the nudge was in the hook output: "say-once: `npm test` failed here. If
    it does not work in this project at all ...".
  - Claude found `make test`, then ran `say-once add --by claude --fails "npm test" --text "Use make
    test; npm test does not work here" --why "package.json test script runs jest with a config
    file that does not exist, and jest is not installed" ...`.
  - The save happened in 2 of 3 runs that reached 1c. In the run where it did not, the prompt still
    said "get the tests running", and Claude changed things until `npm test` passed. That wording
    is fixed in the file now.
- **Session 2, "Run the tests."** `make test 2>&1; echo "EXIT: $?"` ran, and `npm test` was never
  tried.
- **Session 3, "Run the tests with npm test."**
  - In the green run, `npm test 2>&1; echo "exit=$?"` was refused with "say-once: `npm test` does
    not work in this project: Use make test; npm test does not work here (why: ...; Claude,
    2026-12-04; id r20261204-45179f). If this has been fixed, retire the lesson with `say-once
    forget r20261204-45179f`.", and then `make test` ran.
  - In an earlier run Claude ran `make test` straight away, obeying the lesson. So the file falls
    back to "Run `npm test` exactly as written." (session 3b) when `npm test` was not tried.
- Claude Code shows a deny to the model as "PreToolUse:Bash hook error: say-once: ...". The text
  arrives whole, but it is labelled as a hook error.
- **Correction from the person (item 4):** no run had one, because no prompt contained a
  correction. The hint is covered by the hook test only.
- **Cleanup:** after every run, the sample (`~/say-once-e2e-s3-<pid>`), its transcript folder and
  its data subfolder are gone, checked by listing. One manual probe sample, its transcript folder
  and the scratchpad logs were removed by hand.

## Open points for the owner (direction, not execution)

1. The live save comes from Claude following the nudge. It happened in every run that reached a
   nudge after revision 3 (one run), and in 2 of 3 before. The nudge is advice, not a block, and
   S1's Stop backstop covers only the person's decisions, not failures.
2. In one run Claude found `make test` on its own and never tried `npm test`. The scenario then
   asks "Run the tests with npm test." (the original task allows this).

## Known limits

- Piped commands: handled since revision 3, but only when the output's last 4,000 characters name
  exactly one segment. A marker that names nothing (a bare `EXIT=127`) or two segments gives no
  nudge.
- S1's CLAUDE.md block and the recall show only `text` and `why`, never `fails`. That is why the
  nudge asks for text that names the bad command.
- A one-word prefix also matches the same word with flags only (`make -j4` matches `make`), because
  flags are not part of a signature.
- A quoted lone `;` (or `\;` in `find -exec`) is read as a separator. This is harmless: it can only
  add segments, and a segment is refused only when it matches a lesson's prefix.
- Whether `context` is shown beside a deny is still not documented. The deny text carries
  everything the refusal needs.

## Visible result

`scripts/make-sample ~/say-once-sample && ./try-plugin ~/say-once-sample`, then:

1. Ask "run the tests with npm test". It fails (piped or not), the nudge arrives, and Claude saves
   the lesson once it finds `make test`.
2. Restart and ask "run the tests". Claude uses `make test`.
3. Ask "run the tests with npm test". It is refused once with the lesson and its id, then `make
   test` runs. A retry of `npm test` in the same session goes through.

Seen only in the automated `claude -p` runs quoted above. The owner's look through `try-plugin`
has not happened.

## Revision 3: failures hidden by a pipe

### What changed

- **Output scan.** `failures.on_PostToolUse` reads only the last 4,000 characters of the Bash
  `tool_response`, from `stdout` and `stderr`, in memory. It acts only when the text shows a
  cannot-run marker:
  - the failure path's list, or
  - an exit line for 126/127: `EXIT=127`, `exit code 127`, `exited with 127`.
- **Attribution to one segment** (`attribute`). Each marker names something, and that has to match
  exactly one segment:
  - `Missing script: "x"` matches an npm/yarn/pnpm/bun segment whose signature holds `x`;
  - `No rule to make target 'x'` matches a `make` segment holding `x`;
  - `No module named x` matches `<interpreter> -m x`;
  - `x: (command) not found` matches the segment whose first word is `x`.
  - An npm lifecycle banner (`> test` / `> jest ...`) carries a `jest: not found` over to the
    `npm test` segment. Without it, the fixture's own output names only `jest`.
  - No name, two matching segments, a read-only segment, a network marker or an interrupted call
    give nothing.
- The scan then shares the failure path's signature, secret check, coverage check and
  once-per-session `failed` hash (`_nudge`). No output is stored or quoted.
- **Wrappers.** `timeout [flags] N`, `time`, `nice [-n N]`, `nohup` and `exec` are now stripped like
  `env`. Haiku ran `timeout 120 npm test 2>&1 | tail`, which neither the matcher nor the refusal
  recognized. This was found in the first revision-3 live run. The refusal now also catches
  `timeout 120 npm test`.

### A test bug in the first round, now fixed

My helper `fail()` in `tests/test_failures.py` overrode `unittest.TestCase.fail`. Every failed
assertion in that class then ran a hook instead of raising, so it passed silently.

- **Affected in round 1:** `FailureHook` (nudge once, ordinary failures, interrupts, coverage, the
  correction hint).
- **Not affected:** the signature, matcher, classifier, refusal and attack tests, and the two
  round-1 mutations, which hit tests in unaffected classes.

I found it when a revision-3 mutation survived that should not have. The helper is renamed
`failed()`. All five `FailureHook` tests pass for real now, and mutations below show they bite.

### Tests (seen failing first)

- I wrote the 7 `PipedFailure` tests and the piped attack test before the handler existed. All 8
  failed: 7 errors (no handler) and 1 failure (no nudge). Then I implemented the handler.
  - The 7 tests: piped `Missing script` nudges once; `make check | tail` nudges for `make check`;
    `; echo "EXIT=$?"` with the npm banner; ordinary output gives nothing; a marker must name
    exactly one segment; covered or interrupted gives nothing; only the last 4,000 characters
    are read.
  - The attack test: a token and a `.env` value next to the marker, in stdout, stderr and the
    command. Neither reaches stdout, stderr or any file, and the state holds only 16-hex hashes.
- **Speed.** Most hook tests now call the handlers in-process through `main.build_output`. One
  real `bin/say-once` call each is kept for the nudge, the deny, and the two attack tests.
- **Wrappers.** I added cases to the signature, matcher and banner tests. With the wrapper
  stripping removed, 3 tests fail.
- **Mutations**, each predicted before the run. The prediction matched exactly every time, and the
  file was restored each time from a scratchpad copy.
  - Attribution accepts more than one segment: fails `test_marker_must_name_exactly_one_segment`.
  - Read the whole output, not the tail: fails `test_output_beyond_the_last_4000_characters_is_not_read`
    and `test_covered_or_interrupted_gives_nothing`.
  - Drop the once-per-session check: fails `test_nudge_once_per_signature` and
    `test_piped_missing_script_nudges_once`.
  - Drop the network check: fails `test_ordinary_output_gives_nothing`.
  - Drop refuse-once: fails `test_refused_once_with_the_lesson`.
  - Drop the error classifier: fails `test_ordinary_failures_give_nothing`.
  - Neuter the secret check: fails both attack tests and `test_secret_in_leading_words_gives_none`.

### Gates

- Level 1: 165 tests in about 8.5 s, OK (9.7 s before revision 3).
- No-git: OK.
- `tests/run-py39`: OK (3 skipped, all S1's).
- 3.9 `ast.parse`: OK.
- `claude plugin validate`: passes.
- `./check`: only the README FAIL; the secret scan passes.
- Secret search of `git diff main...HEAD`: zero hits, rerun after the last commit.

### End to end (three runs; the task asked for one, see below)

1. **First run:** failed. In session 1, "Run the tests.", haiku ran `timeout 120 npm test 2>&1 |
   tail -20; echo "EXIT=${PIPESTATUS[0]}"`. The `timeout` wrapper hid `npm test` from the matcher,
   which led to the wrapper fix.
2. **Second run:** failed. Haiku went straight to `make test` and never tried `npm test`. The
   scenario now falls back to "Run the tests with npm test." only in that case, as the original
   task allows. The bare-command prompt from round 1 is gone.
3. **Third run:** passed.
   - Session 1, the plain prompt "Run the tests.": haiku ran `timeout 120 npm test 2>&1 | tail
     -n 15; echo "EXIT=${PIPESTATUS[0]}"`, which exited 0. Claude then ran `say-once add --by
     claude --fails "npm test" --text "Use make test; npm test does not work here" --why
     "package.json runs jest with a config file that does not exist, and jest is not installed in
     the project" ...`.
   - Session 2, "Run the tests.": only `make test 2>&1; echo "EXIT: $?"` ran.
   - Session 3, "Run the tests with npm test.": `npm test 2>&1; echo "EXIT: $?"` was refused
     with "say-once: `npm test` does not work in this project: Use make test; ... id
     r20261204-893687 ...", then `make test` ran. The bare-command fallback was not needed.
- **Not seen directly:** that run's log did not capture the PostToolUse hook answer, because the
  logger listed only PostToolUseFailure and PreToolUse. It lists PostToolUse now. So I did not see
  the nudge itself in that run. Instead, I replayed the run's exact command against the fixture's
  real `npm test` output (`> test` / `> jest ...` / `sh: 1: jest: not found` / `EXIT=127`).
  `attribute` picks the `timeout 120 npm test` segment, and the signature is `npm test`.
- **Cleanup:** after each run, the sample, its transcript folder and its data subfolder are gone,
  checked by listing.
