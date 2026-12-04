# S3 audit: learn from what went wrong (job 4)

Executor's report for `feat/s3-failures`. A claim, not evidence: the diff wins.

## Result

Built as the task (with revision 2) describes, inside the boundary: `solution/lib/say_once/failures.py`,
`tests/test_failures.py`, `tests/e2e/test_s3_failures.py` and this file. No S1 file was touched.
`plan/slices.md` already says "there is no `learn` command" and describes the `--fails` hint,
so revision 2 item 8's update to it was already in place; I did not edit it.

The live run passed, but only with prompts firmer than the task's (see "End to end"). With the
task's own prompts, Claude piped `npm test` every time, so no failure fired and no lesson was asked
for. That is the known limit in revision 2 item 12, and it hits the main scenario. I did not build
the fix, which is out of scope. It is the first open point below.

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

1. **Piped runs miss job 4 in practice.** Haiku nearly always wraps a command (`| tail`,
   `; echo $?`), so a broken `npm test` exits 0 and no lesson is asked for. The task scopes this out
   (revision 2 item 12). Closing the gap needs an output scan on PostToolUse, using the same
   classifier in memory. That is a new slice or an addendum, so it is the task author's call.
2. The e2e passes only with firmer prompts (sessions 1c and 3b) than the task's. With the task's
   own prompts, the failure path is never reached.
3. The live save came from Claude in 2 of 3 runs that reached it. The nudge is advice, not a block.
   S1's Stop backstop covers only the person's decisions, not failures.

## Known limits

- A piped command (`npm test 2>&1 | tail`) exits 0, so no failure fires and no lesson is asked for
  (revision 2 item 12; seen live, see above).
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

1. Ask "Run `npm test` exactly as written, with no pipe." It fails, the nudge arrives, and Claude
   saves the lesson once it finds `make test`.
   - Asking only "run the tests with npm test" usually pipes the command, so nothing fires (open
     point 1).
2. Restart and ask "run the tests". Claude uses `make test`.
3. Ask "run the tests with npm test". It is refused once with the lesson and its id, then `make
   test` runs. A retry of `npm test` in the same session goes through.

Seen only in the automated `claude -p` runs quoted above. The owner's look through `try-plugin`
has not happened.
