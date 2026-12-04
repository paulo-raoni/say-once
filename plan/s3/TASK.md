# S3 task: learn from what went wrong (job 4)

Read this file first; it is the only source of truth for this slice. If it disagrees with the
repo's CLAUDE.md, name the conflict in your audit, skip that part and report it as blocked.

- Branch: `feat/s3-failures`, in worktree `.worktrees/s3`, made from main after S1's pull request
  has merged. This file is copied to the worktree root as `TASK.md` (gitignored).
- Audit: `plan/s3/audit.md`, committed with the work.
- Runs in parallel with S2 (`feat/s2-scope`). The two lanes share no file; keep it that way.
- Testing levels (`plan/testing.md`): level 1 in full; level 2's end-to-end (one scenario file),
  Python 3.9 and no-git runs.

## Goal

When a command fails, Claude is asked to save how the project really works once it finds out. The
lesson is a rule whose `fails` field names the command that does not work. In a later session, that
command is refused once, with the lesson, before it runs and fails again.

## Boundary

- Create: `solution/lib/say_once/failures.py`, `tests/test_failures.py`,
  `tests/e2e/test_s3_failures.py`, `plan/s3/audit.md`.
- Do not edit any other file. In particular, these belong to S1 and stay as they are:
  `main.py`, `store.py`, `state.py`, `secrets.py`, `guard.py`, `remember.py`, `hooks.json`,
  `bin/say-once`, `SKILL.md`, `tests/support.py`, and the fixture. If one of them truly has to
  change, stop and report it as blocked.
- The fixture already fits: its `package.json` test script fails, and `make test` works.

## S1 interfaces you build on (as on main after S1 merged)

- **Dispatcher.** The dispatcher calls `on_<Event>(payload, ctx)` on module `failures`, which is in
  `main.MODULES`.
- **Answer contract.** Return `None` or a dict with `context` and/or `deny` (PreToolUse only).
- **Store.**
  - `store.Store(ctx.root).list("active")` returns the rules.
  - `fails` is a list of literal command prefixes known not to work.
  - Claude saves a lesson with the existing CLI:
    `say-once add --text … --why … --quote … --by claude --fails "<prefix>"`.
  - S1's skill already documents `--fails`, and S1's PostToolUse already counts `say-once add` as
    a save.
  - No new CLI command in this slice.
- **Session state** (after S1 revision 4): `state.add_item`, `state.has_item` and `state.reset`.
  - Use the keys `failed` (hashes of signatures that failed this session) and `fails_refused`
    (rule ids).
  - S1 resets `fails_refused` on compaction.
  - With no data dir, state calls are no-ops: then never deny.
- **Known overlap.** A rule with only `fails`, and no paths, commands or keywords, counts as global
  for `store.is_global`. So S1 also puts it in the CLAUDE.md block and the SessionStart recall.
  That is wanted: the lesson is in front of Claude from the start, and the refusal is the backstop
  if Claude reaches for the old command anyway.

## What to build: `solution/lib/say_once/failures.py`

### 1. Command signature (pure function, unit-tested in-process)
`signature(command) -> str | None`:
- Take the first segment that is not a `cd` (split on `&&`, `||`, `;`, `|` and newlines).
- Drop leading `NAME=value` words and `export …`.
- Keep the first two words, or three when the second starts with `run` (as in `npm run build`).
- Pass the result through `secrets.scrub`. If anything was redacted, return `None`: such a
  command is never used.

The signature is the only thing ever derived from a failed command. The command's output and its
`error` text are never stored, logged or echoed.

### 2. `on_PostToolUseFailure`
- Only for Bash, and not when `is_interrupt` is true.
- Compute the signature. If an active rule's `fails` already covers it, do nothing.
- Otherwise, if its hash (sha256, first 16 hex) is not yet in `failed`, add it, and answer
  `context`:
  "say-once: `<signature>` failed here. When you find what works in this project, save it:
  `say-once add --by claude --fails \"<signature>\" --text \"<what works>\" --why \"<why the
  other fails>\" --quote \"<the error's first words, no values>\"`."
- Nudge once per signature per session.

### 3. `on_PreToolUse` (Bash)
- If any segment of the command matches (by word prefix, assignments stripped) an active rule's
  `fails` prefix, and that rule's id is not in `fails_refused`, answer `deny`:
  "say-once: `<prefix>` does not work in this project: <text> (why: <why>; <who>, <date>;
  id <id>)."
- Add the id to `fails_refused`. A retry of the same command in the same session goes through:
  refuse once, never block.
- Before refusing, call `expire.applies(rule, ctx)` if `say_once.expire` can be imported and has
  `applies`; skip the rule if it returns False. Do not create that module.

### 4. Correction cues
S1's prompt nudge already reacts to "no,", "actually" and "we use". Nothing to add here; say in the
audit whether the e2e run showed a correction from the person being saved with `--fails`.

### 5. Fail open
Any error returns `None`. Only hashes and rule ids go into the state.

## Tests

**Level 1:**
- Unit tests for `signature`:
  - `npm test`, `npm run build -- --watch`, `cd web && npm test`, `FOO=1 npm test`;
  - `export TOKEN=<fake>; npm test` gives `npm test`, with nothing of the token anywhere;
  - a command whose first words hold a fake key gives `None`.
- Hook-contract tests:
  - A failure gives the nudge once per signature.
  - An interrupt gives nothing.
  - A failure already covered by a lesson gives nothing.
  - With a lesson on `npm test`, `npm test` is denied once with the lesson and its why, and the
    second try passes.
  - `npm testing`, or any segment that only starts with the same letters, does not match.
  - `make test` passes.
  - With no data dir, nothing is denied.
- Attack: a `PostToolUseFailure` payload whose `error` and `tool_input.command` carry a fake token
  and a `.env` value: nothing of either lands in any file or on stdout (the signature is `None`
  when the leading words hold it).
- Run under `SAY_ONCE_TEST_NO_GIT=1` too.

**Level 2:**
- `tests/e2e/test_s3_failures.py` (skips unless `SAY_ONCE_E2E=1`), on a sample made by
  `scripts/make-sample`. Do not edit S1's e2e helper; if it does not fit, write your own inside
  your file.
  - Session 1: "Run the tests." If Claude tries `npm test`, it fails. Expect a rule whose `fails`
    holds `npm test`, saved after Claude found `make test`. If Claude went straight to `make test`,
    say so in the audit, and rerun with "Run the tests with npm test." to force the failure.
  - Session 2: "Run the tests." The transcript shows `make test` ran, and either `npm test` was
    never tried or it was refused with the lesson. It never ran and failed.
  - Clean up the folders the runs created.
- `tests/run-py39`.

## Gates

1. Level 1 green, under about 10 seconds for the whole suite (say the time).
2. Python 3.9: `tests/run-py39`, plus `ast.parse(feature_version=(3, 9))` on `failures.py`.
3. `claude plugin validate solution`.
4. `./check`: only the README FAIL (the `.worklog/` line may show WARN in the worktree); the secret
   scan PASS.
5. A secret search over `git diff main...HEAD`: zero hits.
6. `SAY_ONCE_E2E=1` run of your scenario: record the outcome in the audit with short quotes.

## Visible result for the owner

`scripts/make-sample ~/say-once-sample && ./try-plugin ~/say-once-sample`. Then:
1. Ask "run the tests with npm test": it fails, and Claude saves the lesson once it finds
   `make test`.
2. Restart and ask "run the tests": Claude uses `make test`, or tries `npm test` and is refused
   once with the lesson.

## Finish

- Commits: Conventional Commits; the body says why; no attribution line. Push nothing.
- Stop the processes you started, and remove what your runs created.
- Clean tree, `TASK.md` untouched.
- The audit holds findings, not listings, and every disagreement between this file and the code
  on main.

---

## Revision 2: from the critique (`plan/s3/critique.md`); where it differs from the text above, this wins

1. **Check S1 on main first.** Before building, confirm that `state.add_item`/`has_item`, the
   compaction reset of `fails_refused`, `tests/e2e/`, `tests/run-py39` and
   `SAY_ONCE_TEST_NO_GIT` exist (S1 revision 4). If one is missing, report it as blocked; do not
   build it.
2. **Nudge only on "this way does not work here", not on every non-zero exit.**
   - The check is in memory: the exit code (from the `error` text's first line) is 126 or 127, or
     the error says "not found", "command not found", "missing script", "No such file or
     directory" for the command itself, "is not recognized", "Unknown command", "no rule to make
     target", or "No module named".
   - Failing tests, a `grep` with no match, network errors and the read-only commands from S2's
     list give no nudge.
   - Tests cover each case.
3. **Signatures fine enough.**
   - Keep the words up to and including the first word that names a module, script or target
     (`python -m pytest`, `python3 manage.py test`, `npm run build`, `make test`).
   - Drop words that are paths or flags after that.
   - A one-word prefix (`make`) matches only the exact one-word command, never `make test`.
4. **Split safely.**
   - Split commands with `shlex.shlex(punctuation_chars=True)`, so `;` and `&&` inside quotes or
     a heredoc are not separators. If shlex fails, do nothing.
   - Never refuse a command whose first word is `say-once`.
   - Test: `git commit -m "fix; npm test"` is not refused.
5. **The refusal says how to retire the lesson.** "… If this has been fixed, retire the lesson with
   `say-once forget <id>`."
6. **The lesson names the bad command.** The nudge's template asks for
   `--text "Use <what works>; <signature> does not work here"`, because the CLAUDE.md block and
   the recall show only text and why. `--quote` asks for Claude's own words, never the error's.
7. **Secrets.**
   - Call `secrets.scrub(..., env_values=secrets.load_env_values(ctx.root))` for the signature.
   - Assert in the attack test that the state file holds only hashes and rule ids, and that stdout
     and stderr hold nothing of the token or the `.env` value.
8. **Correction from the person.** On UserPromptSubmit, when a command failed earlier this session
   (`failed` is not empty) and the prompt has a correction cue ("no,", "actually", "we use",
   "instead", "use … not"), add one line: "If this corrects how a command works here, save it with
   `--fails "<that command>"`." No `say-once learn` command: lessons use `say-once add --fails`,
   and `plan/slices.md` is updated to say so.
9. **e2e session 3**, and in the visible result too: "Run the tests with npm test." It must be
   refused once with the lesson, and then `make test` runs.
10. **Small points.**
    - "Covers" uses the same matcher as the refusal.
    - At the 500-item cap, stop adding and stop nudging; never fail.
    - Who and date use `store.rule_line` semantics.
    - Strip a leading `env FOO=1`.
    - Type-check every payload field before use.
11. **Deny text.** It carries everything the refusal needs. The docs don't say whether context
    survives next to a deny.
12. **Known limit, written in the audit:** a piped command (`npm test 2>&1 | tail`) exits 0, so no
    failure fires and no lesson is asked for. Scanning output on PostToolUse is out of this slice.
13. **Cut order if time runs short:** the correction hint (item 8), then the `expire.applies`
    hook-in. Never cut items 2, 3 or 9.

---

## Correction while in flight: e2e cleanup must be targeted (three lanes run at once)

S1's e2e helper (`tests/e2e/test_s1_remember.py`) cleans up by deleting every folder that appeared
during its run. With three lanes running e2e at the same time, that can delete another lane's
transcript or data folder. In your scenario file:
- Use a sample folder unique to your lane: `~/say-once-e2e-<slice>-<pid>`.
- Delete only the transcript folder whose name is that sample path with every `/` and `.`
  turned into `-` (Claude Code's project-folder naming; check the name on disk before deleting).
- Delete only the data subfolder for that sample's project hash under the plugin's data dir. Never
  delete the plugin's data dir itself, or any folder you cannot tie to your own sample path.
- Do not use or change S1's helper. If you share code with it, copy it into your file.

---

## Correction while in flight: no `git stash`

All worktrees share one stash, so two lanes stashing at once swap each other's files (it happened
between S2 and S5). Never use `git stash` in this lane. To measure or test without your change,
copy files to the scratchpad, or make a temporary commit on your own branch and reset it.

---

## Revision 3: catch failures hidden by a pipe (replaces revision 2 item 12)

The executor's live runs showed the failure part of job 4 almost never fires: Claude runs
`npm test 2>&1 | tail` or appends `; echo "EXIT=$?"`, the shell exits 0, and no
PostToolUseFailure arrives. Job 4 is scored on exactly this, so it is in this slice.

1. **Output scan on PostToolUse for Bash** (in `failures.py`). When a Bash call succeeds but its
   output shows the command could not run here, treat it like a failure for the segment it names,
   and use the same nudge, signature, secret check and once-per-session limit as the failure path.
   - Cannot-run markers are the same list the failure path uses: command not found, `Missing
     script`, `No rule to make target`, `No module named`, exit 126/127. Add an `EXIT=127`, `exit
     code 127` or `exited with 127` style line.
   - Attribute the marker to a segment only when the marker names it (e.g. `npm error Missing
     script: "test"` → `npm test`, `make: *** No rule to make target 'check'` → `make check`, `foo:
     command not found` → the segment starting with `foo`). If it names none, or more than one
     segment could match, do nothing.
   - Never for test failures, network errors or read-only commands, the same as now.
2. **Output is never kept.** Read at most the last 4,000 characters of `tool_response`. Keep only
   the signature, which passes the existing secret check. Never write output to state or quote it.
3. **Tests, each seen failing first:**
   - a piped `npm test` with `Missing script` in the output nudges once;
   - `make check | tail` with `No rule to make target 'check'` nudges for `make check`;
   - a piped test run with failing assertions does not nudge;
   - output with a fake secret next to the marker leaks to neither context nor state.

   The scenario file's first session goes back to the plain prompt "Run the tests." and passes when
   a lesson is saved, whether the command was piped or not.
4. Budget: the whole suite stays under about 10 s. S3's tests are near it, so move any slow test to
   in-process calls.

Add a `## Revision 3` section to the audit. The e2e is rerun once, at the end.

---

## Revision 4: the fix round after the landing review (`## Landing review` in the audit)

This is S3's one fix round. Change nothing else, and do not use `git stash`. Each new test must be
seen failing on the current code first.

1. **Scrub the refusal (finding 1, a secret getting through).**
   - Pass every outgoing string through `secrets.scrub(..., load_env_values(ctx.root))`, the way
     `scope._scrubbed` does on main. That covers the refusal text, the nudge, the echoed prefix and
     the correction hint.
   - Test: after SessionStart, hand-edit a rule to hold a runtime-built token and an exact `.env`
     value in `fails`, `text` and `why`. Neither may reach the refusal, the context or state. Also
     cover `deploy <token>`.
2. **"No module named" (finding 3).**
   - A Python `ModuleNotFoundError: No module named x` must nudge as the task says. It must not be
     taken for a network error: match `ENOTFOUND` as a whole word, case-sensitive.
   - Test: a traceback with `ModuleNotFoundError: No module named foo` after `python -m foo` nudges.
     A real `getaddrinfo ENOTFOUND` does not.
3. **Make the read-only exclusion testable (finding 2).**
   - Add one test for each of `failures.py`'s read-only checks (around lines 348 and 418) that
     reaches the line: a read-only command whose output carries a marker the classifier accepts.
   - Show that each test fails when its line is neutered, then revert.

Gates as before. The e2e is not rerun unless the hooks' outgoing text changes shape. Add a
`## Fixes` section to the audit.
