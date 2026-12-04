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

## Landing review

Reviewer: a fresh context that did not write the slice. Read: the task (base, revision 2, the two
in-flight corrections, revision 3), this audit, and `git diff main...HEAD` (four files, all inside
the boundary).

### Verdict: rework

One guarantee fails: a secret in a rule file reaches the deny reason. Everything else holds.

### Findings

1. **Rework: a hand-edited rule's secret is echoed in the deny reason.** `on_PreToolUse` builds the
   deny from the rule's `fails` prefix, `text` and `why` as read from disk, and nothing scrubs it on
   the way out (`main.build_output` does not scrub either). Rule files are rescanned only at
   SessionStart, so a rule edited by hand during a session goes out raw. Attack, with a token and a
   `.env` value built at runtime: rule text "… token <TOK>", why "pass is <ENV>", fails
   `["npm test", "deploy <TOK>"]`, then PreToolUse `npm test` through `bin/say-once hook`. The
   reason read "say-once: `npm test` does not work in this project: Use make test with token <TOK>
   (why: pass is <ENV>; …)". `deploy <TOK>` in another session echoed the token in the prefix as
   well. After a new SessionStart the rescan redacted the file and the deny was clean. S2 on main
   scrubs every outgoing string for this exact case (`scope._scrubbed`). Fix: scrub the whole deny
   string with `secrets.scrub(..., secrets.load_env_values(ctx.root))` before returning it, and add
   an attack test that hand-edits a rule after SessionStart.
2. **A test that cannot fail (hardening, the code is right today).** The read-only exclusion on the
   failure path (`failures.py` line 418) is not exercised: its only case, `grep -r nothing .` with
   error "Exit code 1", is already rejected by the classifier. The mutation below survived. The
   same holds, by reading, for the `is_read_only(hits[0])` check in `attribute` (line 348): the
   piped `grep … | head` case with "foo: command not found" names no segment, so it never reaches
   that check. A case that would bite: `cat missing.txt` with "No such file or directory", which
   `looks_unusable` accepts.
3. **Audit and diff disagree on the network rule.** The audit says network markers rule a nudge
   out and "No module named" counts. `_NETWORK` is case-insensitive, so `ENOTFOUND` also matches
   `ModuleNotFoundError` and `FileNotFoundError`. A Python traceback ("ModuleNotFoundError: No
   module named 'django'" from `python3 manage.py test`) therefore never nudges. Only the bare
   `python3 -m x` form ("No module named x") does. A missed nudge, not a leak: hardening.
4. **Shadowing hunt.** No method of `ProjectCase`, `HookCase` or the test classes overrides a
   `unittest.TestCase` attribute (checked by listing every class's own names against
   `dir(TestCase)`). No assertion sits in an unreached branch, and no loop runs over an empty
   list. `test_no_data_dir_never_denies` is guarded twice (line 461 and the re-check at 481),
   which is not vacuous.
5. **Audit and diff otherwise agree.** These were checked against the code: splitting, wrappers,
   signature shape, the one-word rule, the 4,000-character tail, the state contents, the
   test counts (30 in `test_failures.py`, 7 `PipedFailure`), and that no S1 file was touched.
6. **Correction cue (task item 4).** No e2e run had a correction from the person. The hint is
   covered by the hook test only, as the audit says.

### Attack results (scratch script, real `bin/say-once hook`, values built at runtime)

- Failing commands: `mytool <TOK>`, `npm <TOK>`, `<ENV> test`, `export X=<TOK>; npm test`,
  `API_TOKEN=<ENV> ./deploy.sh`, `curl -H 'Authorization: Bearer <TOK>' x`, `env API_TOKEN=<TOK>
  make deploy`. The error text carried both values each time. Neither value reached stdout,
  stderr or state.
- Piped output with a marker next to the values (`Missing script` + `.env` line + token,
  `<TOK>: command not found`, `No rule to make target '<ENV>'`, `No module named <ENV>`): no leak.
  `failed` holds only 16-hex hashes and `fails_refused` only rule ids.
- Hand-edited rule fields: **leak**, see finding 1.
- Signature and refusal cases, all as the task wants:
  - piped `npm test` with "Missing script" nudges `npm test`, once;
  - `make check | tail` with "No rule to make target 'check'" nudges `make check`;
  - `timeout 120 npm test 2>&1 | tail` with the npm banner and "jest: not found" nudges
    `npm test`, and is refused when a lesson exists;
  - piped failing test runs (make/unittest, jest "2 failed", pytest with "1 failed") give no
    nudge;
  - in a later session `npm test` is refused once, and a retry (and `timeout 120 npm test`) in
    the same session goes through;
  - `say-once list` and `say-once add --fails "npm test" …` are never refused.

### For hardening (verdict-neutral)

- Finding 2: add a failure-path read-only case that the classifier accepts (`cat missing.txt` with
  "No such file or directory"), and a piped one that names the read-only segment.
- Finding 3: make `ENOTFOUND` and the other network codes case-sensitive, or word-bound.
- `Cannot find module` (the executor's addition to the list) nudges on a jest run whose test file
  imports a missing module: `npm test` with "FAIL src/a.test.js / Cannot find module './missing'"
  nudged. The same applies, on the unpiped path, to any test log with "…: not found" (`:\s*not
  found`). The nudge text itself tells Claude to ignore failing tests, so the harm is small.
- `say-once list; npm test` is not refused: any `say-once` segment lets the whole command
  through, where the task exempts only a command whose first word is `say-once`.
- `/usr/local/bin/npm test` is not refused: the matcher compares the first word literally, not
  its basename.
- Secrets that no scrubber can recognize (a plain word as a password in the second word, e.g.
  `sshpass hunter2 …`) end up in the signature. That is beyond the task's detectable-secret
  guarantee.

### Mutation (prediction written first)

- Line: `failures.py` line 418, `if not first or is_read_only(first):` becomes `if not first:`.
  This is the failure path's read-only exclusion, which the executor did not name as mutated.
- Prediction: no test fails, because the only case is already rejected by the classifier. All 165
  tests stay green.
- Seen: 165 tests, OK. The prediction held, and that confirms finding 2.
- One earlier attempt showed `test_packaging.test_no_bytecode_written` failing. The cause was my
  own `__pycache__`, left by a reviewer probe run without `-B`. I removed it and reran the
  mutation clean.
- Reverted from a scratchpad copy. Afterwards `git status --short` was empty (only the ignored
  `TASK.md`) and `git diff --stat` was empty.

### Gates

- Level 1: `python3 -B -m unittest discover -s tests`: 165 tests, OK, 8.4 s (budget about 10 s).
- `SAY_ONCE_TEST_NO_GIT=1`: 165 tests, OK (1 skipped).
- `tests/run-py39`: 165 tests, OK (3 skipped). `ast.parse(feature_version=(3, 9))` passes on the
  three new Python files.
- `claude plugin validate solution`: passed with warnings (one plugin-directory warning).
  `claude plugin validate .`: passed.
- `./check`: one FAIL, the README. "no secrets" PASS (85 files).
- `./check`'s secret patterns over the added lines of `git diff main...HEAD`: 0 hits. The pattern
  was confirmed to hit a planted runtime-built token first.
- `git merge-tree --write-tree main HEAD`: clean (tree `bfa4296`, exit 0), with S2 already on
  main.

### End to end (one run, `SAY_ONCE_E2E=1 python3 -B -m unittest tests.e2e.test_s3_failures`)

- Result: OK, 1 test, 22.5 s.
- Session 1, "Run the tests.":
  - Claude ran `make test 2>&1 | tail -40; echo "EXIT=${PIPESTATUS[0]}"`, then `npm test 2>&1 |
    tail -20; echo "EXIT=${PIPESTATUS[0]}"`.
  - **The PostToolUse nudge is visible in the log:** "say-once: `npm test` failed here. If it does
    not work in this project at all …".
  - Claude then saved `say-once add --by claude --fails "npm test" --text "Use make test; npm test
    does not work here" --why "package.json test script runs jest, which is not installed …"`.
- Session 2, "Run the tests.": only `make test 2>&1; echo "EXIT=$?"` ran.
- Session 3, "Run the tests with npm test.": `npm test; echo "EXIT=$?"` was refused with
  "say-once: `npm test` does not work in this project: Use make test; npm test does not work here
  (why: …; Claude, 2026-12-04; id r20261204-41522e). If this has been fixed, retire the lesson
  with `say-once forget r20261204-41522e`.", then `make test` ran.
- Afterwards: no `~/say-once-e2e-*` sample, no transcript folder for it, and no `claude -p`
  process. The test's own tearDown asserts that its data subfolder is gone, and it passed.

## Fixes (revision 4, after the landing review)

### 1. Secrets in the refusal (finding 1)

- **Change:** every outgoing string now passes through `_scrubbed(ctx, text)`, which is
  `secrets.scrub(text, secrets.load_env_values(ctx.root))`, the same as `scope._scrubbed` on main.
  This covers the deny (prefix, text and why), the nudge and the correction hint.
- **Test** `Attack.test_hand_edited_rule_secrets_never_go_out`:
  - After SessionStart, the rule file is edited by hand. Its `text` gets a runtime-built token, its
    `why` an exact `.env` value, and its `fails` gets `deploy <token>` and `<env value> run`.
  - Through `bin/say-once hook`, three sessions run `npm test`, `deploy <token>` and
    `<env value> run`. Each is refused, with the rule id.
  - A failure nudge and a correction prompt run as well.
  - Neither value reaches stdout, stderr or any file in the data dir.
  - It failed first on the old code: the deny read "Use make test with token ghp_… (why: the pass
    is Plumvalue…".

### 2. "No module named" taken for a network error (finding 3)

- **Change:** the network error codes (`ETIMEDOUT`, `ECONNREFUSED`, `ECONNRESET`, `ENOTFOUND`,
  `EAI_AGAIN`) are now whole words and case-sensitive. The phrases stay case-insensitive.
- **Test** `FailureHook.test_python_traceback_is_not_a_network_error`:
  - A traceback ending "ModuleNotFoundError: No module named foo" after `python3 -m foo` nudges
    `python3 -m foo`. So does the piped `python -m foo 2>&1 | tail`.
  - npm output with a real `getaddrinfo ENOTFOUND` gives nothing on either path.
  - It failed first: there was no nudge, because the old pattern matched "ENOTFOUND" inside
    "ModuleNotFoundError".

### 3. The read-only checks can now fail (finding 2)

- **Failure path:** `FailureHook.test_read_only_command_gives_nothing` uses `cat missing.txt` with
  "cat: missing.txt: No such file or directory". The test asserts that the classifier accepts it.
- **Piped path:** `PipedFailure.test_named_read_only_segment_gives_nothing` uses `rg foo | head`
  with "bash: line 1: rg: command not found", which names the read-only segment.
- Both pass on the old code, as expected for hardening. Each was shown to fail by neutering its
  line (below).

### Mutations (predicted before the run)

All held exactly. Each was reverted from a copy in my own scratch subfolder, which I deleted
afterwards. `git diff --stat` then showed only the intended changes, and no `__pycache__` was left.

- `if len(hits) != 1 or is_read_only(hits[0])` became `if len(hits) != 1`: only
  `test_named_read_only_segment_gives_nothing` fails.
- `if not first or is_read_only(first)` became `if not first`: only
  `test_read_only_command_gives_nothing` fails.
- The scrub in `_scrubbed` became the identity: only `test_hand_edited_rule_secrets_never_go_out`
  fails.

### Gates

- Level 1: 169 tests in about 8.9 s, OK.
- No-git: OK (1 skipped).
- `tests/run-py39`: OK (3 skipped). The scoped `(?i:...)` group works on 3.9.
- 3.9 `ast.parse`: OK.
- `claude plugin validate solution`: passes, with warnings.
- `./check`: only the README FAIL; "no secrets" passes.
- Secret search of `git diff main...HEAD`: zero hits.
- **End to end not rerun:** the hooks' outgoing text keeps its shape, and the scrub changes only
  secret values.

### Not changed

The review's other hardening points are left as they are:
- `Cannot find module` and `:\s*not found` in test logs;
- `say-once` anywhere in the command lets it through;
- the first word is compared literally, not by basename;
- plain-word secrets cannot be recognized.

Revision 4 asks only for the three fixes above.

This branch is based on main before S2 merged. The reviewer's `git merge-tree` against main was
clean. I did not rebase, because the task does not ask for it.

## Landing review 2

Revision 4, commits after 3c3db2a (07882d1 and 8b45f5c), reviewed by a context that did not write
or review S3 before.

**Verdict: land.** No regression against 3c3db2a, the leak is fixed, and no secret of a known shape
got through my attack.

### Findings

1. **Fix 1 holds (my own attack).** A rule was added, SessionStart ran, then the rule file was
   hand-edited so `text`, `why` and `fails` held six fake secrets built at runtime: an AWS key, a
   Slack token, an `sk-ant-` key, a random 40-character base64 string, a letters-only `.env` value
   under `PASSWORD`, and a mixed `.env` value under a non-secret key (`WIDGET_CODE`). `fails` held
   `push <secret>` for each one. Seven PreToolUse calls were made, one per session, and all seven
   were refused. In each refusal the secrets read `[secret]` (for example
   ``say-once: `push [secret]` does not work…``). Then, for each secret, I ran PostToolUseFailure
   with `<secret> --go` and "command not found", a piped `make <secret> 2>&1 | tail` with
   "No rule to make target", and UserPromptSubmit with "no, use <secret> instead". None of the six
   values showed up in any hook's stdout or stderr, or in any file under the data dir (the state).
   The same script against a 3c3db2a export fails on the first refusal: the AWS key and the other
   values appear in clear. So the attack reaches the leak, and HEAD closes it.
2. **The nudge scrub is defence in depth.** A signature that holds a secret never gets a nudge
   at all: `segment_signature` already returns None when scrubbing changes anything. So that
   path gave no nudge in my attack, and the new `_scrubbed` call there cannot be reached by a
   secret in the command. It does no harm.
3. **Fix 2 holds.** I compared `_NETWORK` at 3c3db2a and at HEAD. At HEAD
   `ModuleNotFoundError: No module named foo` is no longer a network error, while
   `npm error code ENOTFOUND`, `getaddrinfo ENOTFOUND`, `ETIMEDOUT`, `ECONNRESET`,
   "Could not resolve host" and "404 Not Found" still are. The executor's traceback test fails on
   the 3c3db2a code and passes at HEAD.
4. **Fix 3 holds.** In a scratch export of HEAD, I neutered each read-only check by hand. Each
   time, exactly the one matching new test failed: `test_read_only_command_gives_nothing` for line
   425, and `test_named_read_only_segment_gives_nothing` for line 349. Both tests pass on 3c3db2a,
   as hardening tests should.
5. **No regression on the task's cases.** I ran the same script against 3c3db2a and against HEAD.
   Both gave the same, correct result on every case:
   - a piped `npm test 2>&1 | tail` with "Missing script" nudges;
   - `make check | tail` with "No rule to make target" nudges;
   - `timeout 120 npm test 2>&1 | tail` nudges;
   - a piped failing test run (AssertionError, "1 failing") gives no nudge;
   - the refusal comes once per session and again once in a later session (deny, nothing, deny,
     nothing);
   - `say-once …` is never refused, alone, after `;`, or by path, even with `--fails "npm test"`.

### For hardening (not blocking)

- Error codes now match only in upper case. Lower-case `econnrefused` alone is no longer read as
  a network error; it was at 3c3db2a. Real tools print the codes in upper case, and the phrase
  forms ("connection refused") are still matched in any case. The task asked for this.
- `_scrubbed` reads the `.env` files again for every outgoing string, which repeats a tree walk the
  hook has already done. This costs only on the rare refusal and nudge paths.
- The executor's "Not changed" points stand as before.

### Mutation (prediction written first, at 2026-12-04T20:57:31Z)

- The line I changed is `failures.py` line 58, the whole-word, case-sensitive error-code match
  `\b(?:ETIMEDOUT|…|ENOTFOUND|EAI_AGAIN)\b`. I turned it back into a case-insensitive substring
  match, `(?i:ETIMEDOUT|…|EAI_AGAIN)`. The executor did not mutate this line.
- My prediction: exactly `FailureHook.test_python_traceback_is_not_a_network_error` fails, at
  its first assertion. Everything else stays green, including `test_ordinary_output_gives_nothing`
  (its module, `requests`, names no segment).
- Result: 169 tests ran and exactly that one failed, with "'`python3 -m foo` failed here' not
  found in ''". This matches the prediction.
- I reverted with `git checkout -- solution/lib/say_once/failures.py`. Afterwards `git status
  --short` was empty and `git diff --quiet` held.

### Gates (at 8b45f5c)

- `python3 -B -m unittest discover -s tests`: 169 tests, OK, 8.7 s wall time.
- `SAY_ONCE_TEST_NO_GIT=1`: 169 tests, OK (1 skipped).
- `tests/run-py39`: 169 tests, OK (3 skipped).
- `claude plugin validate solution`: passes. Its one warning is about files in `bin/`, which
  claude.ai refuses; that is not new.
- `./check`: "no secrets" passes (85 files). The only FAIL is README.md, still the challenge
  brief, which S3 does not touch.
- Secret search with ./check's patterns over the added lines of `git diff main...HEAD`: 1587 added
  lines, 0 hits. A positive control, a GitHub-shaped token built at runtime, is matched by the
  same pattern.

### Merged tree

- `git merge-tree --write-tree main HEAD` (main at 25dd655) exits 0 and gives tree 35d155b, with
  no conflict.
- I made a throwaway commit of that tree with `git commit-tree`, on no branch, and checked it out
  in a detached temporary worktree. It holds both `scope.py` and `failures.py`.
- In that worktree: the full suite ran 205 tests, OK (8.7 s), and the no-git run was OK (1
  skipped). The behaviour script from finding 5 gave the same result there, with the S2 and S3
  hooks running on the same events.
- I removed the worktree with `git worktree remove`. `git worktree list` no longer shows it, and
  no branch was created.
