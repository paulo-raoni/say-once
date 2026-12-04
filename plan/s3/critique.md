Verdict: accept with changes

Critique of `plan/s3/TASK.md`, written by a context that did not write it. S1 code read on branch
`feat/s1-write-path-recall` (worktree `.worktrees/s1`, commit `bbcda94` plus uncommitted
revision-4 work in progress). Paths below are relative to `solution/lib/say_once/` unless they say
otherwise. Claude Code claims were checked against https://code.claude.com/docs/en/hooks
(read 2026-12-04). READ means the page says it. VERIFIED would mean it was tried in a live
session, and nothing here was.

The design is the right size for job 4, and its secret handling is sound. Two gaps would show when
graders play it on an unseen project. Every failing Bash command nudges, including red tests and
`grep` with no match (finding 2). And the signature rule is too coarse for common runners
(finding 3). Both fixes stay inside `failures.py`.

## 1. Claims about S1 code: true, with three to re-check after S1 merges

- Module list: `failures` is in `main.MODULES` (`main.py:18`), and `PostToolUseFailure` is in
  `EVENTS` (`main.py:19-20`). The dispatcher calls `on_<Event>(payload, ctx)` (`main.py:169-176`),
  and a missing module is skipped (`main.py:94-100`). True.
- Answer contract: `context` works for any event, and `deny` only on PreToolUse
  (`main.py:120-144`). Several denies are joined into one `permissionDecisionReason`. True.
- `say-once add --fails` is repeatable (`remember.py:136-137`) and stored as `fails`
  (`remember.py:186`). The store scrubs each entry (`store.py:209`). True.
- SKILL.md documents `--fails` (`skills/say-once/SKILL.md:23`). True, but in one line only, with
  no example.
- PostToolUse counts `say-once add` as a save: `SAVE_WORDS` (`remember.py:61`), checked by
  `is_save_command` (`remember.py:322-337`), which clears `pending` (`remember.py:339-345`). True.
- `store.is_global` treats a rule with only `fails` as global (`store.py:52-54`). Such a rule goes
  into the CLAUDE.md block (`store.py:280-286`) and the SessionStart recall
  (`remember.py:292-298`). True.
  - What the task does not say: neither the block line (`store.py:270-278`) nor the recall line
    (`remember.py:297-298`) shows the `fails` prefix. Only `text` and `why` reach Claude at
    session start, so the lesson has to name the bad command in its own text. See finding 7.
- `store.Store(root).list("active")` exists (`store.py:420-430`). True.
- `secrets.scrub` takes `(text, env_values=(), max_len=None, use_entropy=True)` and returns
  `(clean, hits)` (`secrets.py:205`). Its default `env_values` is empty, so the signature only
  catches `.env` values if the caller passes `secrets.load_env_values(ctx.root)` or
  `Store(...).env_values`. The task does not say this. See finding 8.
- State API after revision 4: NOT IN CODE YET.
  - `state.py` today has only `get`, `set` and `reset` (`state.py:56-85`).
  - `add_item`, `has_item`, list values, the compaction reset of `fails_refused`, `tests/e2e/`,
    `tests/run-py39` and `SAY_ONCE_TEST_NO_GIT` are all still to come (`plan/s1/TASK.md`,
    Revision 4, items 6 and 7).
  - Today SessionStart resets only `shown` on compaction (`remember.py:275-276`).
  - These claims are fine as specifications. The executor has to re-check them on main.
- The fixture: `package.json`'s test script is `jest --config does-not-exist.js`, and there is no
  `node_modules`, so `npm test` fails with "jest: not found" (or "npm: not found"). The `Makefile`
  test target runs `python3 -m unittest`. True.
- `scripts/make-sample` exists on the S1 branch. True.

Claude Code claims:

- PostToolUseFailure fires when "a tool that started executing fails". Its input has `tool_name`,
  `tool_input`, `error` and `is_interrupt` (plus `tool_use_id` and `duration_ms`), and its output
  may carry `additionalContext`. READ.
- A Bash command that exits non-zero counts as a failure: READ by implication only. The page's own
  example is a failing `npm test` with `error` "Exit code 1 ...". It never states the rule outright.
- PreToolUse `permissionDecision: "deny"` blocks the call, and the reason is "shown to Claude".
  READ.
- A hook denial fires neither PostToolUseFailure nor PermissionDenied. READ.
- Whether `additionalContext` is shown alongside a deny: NOT STATED on the page. This matters when
  S2 answers with `context` and S3 with `deny` on the same call.

Change:
- Add one line under "S1 interfaces": "Revision 4's state lists, e2e helper, `tests/run-py39` and
  `SAY_ONCE_TEST_NO_GIT` were specified, not seen in code. Check each on main first. If one
  differs, adapt `failures.py` to the code and record it in the audit."

## 2. Every non-zero exit nudges: red tests, `grep` with no match, `test -f`, network errors

The task nudges on any Bash failure that is not an interrupt. On a real project most failures are
not "this command does not work here":
- a test run with a failing assertion (the normal edit-test loop);
- `grep`/`rg` with no match (exit 1);
- `git diff --quiet`, `test -f`, `[ ... ]`;
- `npm install` or `git push` hitting the network or credentials;
- a typo.

Each new signature brings a nudge that tells Claude to save a lesson. That is noise at best. At
worst it is a junk lesson like `--fails "git push"`, which then refuses `git push` once in every
later session. Graders playing job 4 will see the extra nudges.

Change: add `looks_unusable(error_text, exit_code)` to `failures.py`, a pure function with unit
tests. It reads the error text in memory only and never stores or echoes it. It is true when:
- the exit code is 126 or 127, or
- the first 2 KB of the error holds a marker such as `command not found`, `not found` after the
  command word, `missing script`, `No rule to make target`, `Cannot find module`,
  `No module named`, `No such file or directory`, `ENOENT`, `is not recognized`, `Unknown command`,
  `Could not find`, `config` with `not found`/`does not exist`, or `Task '...' not found`.

Nudge only then. Also skip read-only first words outright: `grep`, `rg`, `find`, `ls`, `cat`,
`test`, `[`, `git diff`, `git status`, `git log`.

Add unit tests:
- the fixture's "jest: not found" nudges;
- an assertion failure ("1 failed") does not;
- `grep` exit 1 does not;
- "ETIMEDOUT" does not.

Reword the nudge so Claude also judges: "If `<signature>` does not work in this project at all
(not a failing test, a typo or a network error) ...".

## 3. The signature rule is too coarse for common runners

"First two words, three when the second starts with `run`" gives:
- `python -m pytest` and `python3 -m unittest` give `python -m`, which would refuse every
  `python -m venv`, `python -m pip` and so on;
- `python3 manage.py test` gives `python3 manage.py`, which covers every Django command;
- `docker compose run web pytest` gives `docker compose`;
- `make` with no target gives `make`, which as a word prefix refuses `make test`, `make build`
  and the rest;
- `pytest tests/test_x.py` gives a path-bearing signature that is too fine, and `pytest` alone is
  what was meant.

`npm test -- api` gives `npm test` and `./gradlew test` gives `./gradlew test`, which are fine.

Change:
- When the second word is a flag that takes a value (`-m`, `-c`, `-f`, `-C`, `--project`), or the
  first word is an interpreter (`python`, `python3`, `node`, `ruby`, `bash`, `sh`, `uv`,
  `poetry`, `docker compose`), keep words through the first non-flag word after it. Examples:
  `python -m pytest`, `python3 manage.py test`, `docker compose run web`.
- Drop words that look like paths or files (contain `/` or end in a source extension), except as
  the first word: `pytest tests/test_x.py` gives `pytest`.
- When matching, a one-word `fails` prefix matches only a segment whose own signature is exactly
  that one word. So `--fails make` refuses `make` but not `make test`.
- Add the cases `python -m pytest`, `python3 manage.py test`, `make`, `make test` against
  `--fails make`, `pytest tests/x.py` and `./gradlew test` to the unit tests.

## 4. Splitting raw text on `;`, `&&`, `|` and newlines breaks inside quotes and heredocs

Matching "any segment" with a plain split means `git commit -m "fix: npm test; done"` has a
segment `npm test` (after stripping) once a rule on `npm test` is active. So does
`say-once add --text "...; npm test fails"`, and a heredoc line `npm test`. Each of these
unrelated commands would be refused once.

Change:
- Split with `shlex.shlex(command, posix=True, punctuation_chars=True)`, which exists in Python
  3.9 and leaves quoted `;` and `|` alone. Fall back to the plain split only when shlex raises.
- Never refuse a command whose first word is `say-once`.
- Ignore everything after a `<<` heredoc marker.
- Add a unit test: a quoted `"...; npm test"` in a `git commit -m` does not match.

## 5. A fixed command is refused once in every session, and nothing points at retiring the lesson

When the project later adds the jest config, `npm test` works again. It is still refused once per
session forever, and the lesson keeps sitting in CLAUDE.md. Job 2 (staleness) is S4's, but this
slice creates the rule, and two cheap lines close the loop.

Change:
- End the deny text with: "If it works now, run it again (say-once lets it through) and retire
  the lesson with `say-once forget <id>`."
- Optional, and cut first if time is short: `on_PostToolUse` for Bash. When a segment matches a
  rule whose id is in `fails_refused` and the call succeeded, answer `context`: "`<prefix>` worked
  this time; if lesson <id> is out of date, retire it with `say-once forget <id>`."

## 6. Piped runs never fire PostToolUseFailure

Claude Code often runs `npm test 2>&1 | tail -40`. The pipeline's exit status is `tail`'s, which
is 0. So the failure comes back as PostToolUse, the nudge never fires, and job 4's first half is
missed on exactly the command that matters.

Change, cut second if time is short:
- In `on_PostToolUse` (Bash), when the command's first segment has a signature, run
  `looks_unusable` on the tool response's text in memory, and nudge the same way, once per
  signature.
- Never store or echo that text. The attack test covers this path too.
- If this is cut, say in the audit that piped failures are missed.

## 7. The lesson text must carry the bad command, because recall and the block do not show `fails`

The block line and the recall line print only `text` and `why` (`store.py:270-278`,
`remember.py:297-298`). A lesson saved as `--text "Run tests with make test"` loses "npm test does
not work". The person reading CLAUDE.md also cannot tell what the lesson guards against.

Change: put the bad command into the nudge's `--text` template:
`--text "\`<signature>\` does not work here; use <what works>"`. Say in the audit that S1's lines
omit `fails`. Do not change S1's files.

## 8. Secrets: sound in shape, with two holes to close

- What is good:
  - Only the hash of a scrubbed signature and rule ids go into the state.
  - A signature that needed redaction is dropped.
  - The store scrubs `fails`, `text`, `why` and `quote` (`store.py:196-215`).
  - `err()` prints only the exception type (`main.py:56-57`).
- Hole 1: `secrets.scrub` without env values. Called that way it cannot see `.env` values. The
  task's own attack test plants a `.env` value, so as written it can pass only by accident, when
  the value is entropic.
  - Change: "Call `secrets.scrub(sig, secrets.load_env_values(ctx.root))`. Return `None` when
    `hits` is non-empty or the text changed."
- Hole 2: the nudge's `--quote "<the error's first words, no values>"` invites Claude to copy
  error output into a rule file that is committed (owner decision: `.say-once/` is committed).
  Error text holds hostnames, user paths and sometimes values under names that do not look secret
  (S1 revision 4 item 8, still waiting for the owner).
  - Change: `--quote "<what failed, in your words, e.g. missing script or test runner not
    installed>"`.
- The attack test should also assert that the data dir's session file holds only 16-hex hashes
  and rule ids (a regex over the whole file).
- `looks_unusable` (finding 2) reads `error`. Add an attack case where the token sits next to a
  marker word, and check that stdout holds the signature only.

## 9. The live run may never show the refusal; make it show

The rule is global, so session 2's recall or the CLAUDE.md block already tells Claude to use
`make test`. With "Run the tests." the expected path is that `npm test` is never tried. That is
right for job 4, but the PreToolUse refusal is then only ever proved in-process, and the owner's
look (C-76) may never see it.

Change: add a session 3 to the e2e scenario and to the visible result: "Run the tests with npm
test." Expect the transcript to show the refusal text with the lesson and its id, followed by
either `make test` or a retry. Haiku may just obey, so record the outcome either way and do not
fail the test on a retry.

## 10. Disagreement with `plan/slices.md`, and the correction cue

`plan/slices.md` (S3 section) says to save with `say-once learn` and that correction cues "nudge
the same". The task says no new CLI and nothing to add for cues. Both choices are defensible.
`SAVE_WORDS` already includes `learn`, so nothing else breaks.

But S1's correction nudge (`remember.py:47-49`) never mentions `--fails`. A person's "no, we use
make test" is therefore saved without `--fails`, and no refusal follows.

Change: either say in the task that slices.md's `learn` and cue nudge are deliberately dropped,
or (cheap, inside `failures.py`) add `on_UserPromptSubmit`: when `failed` is non-empty this
session and `remember.cue_strength(prompt)` is not None, answer one line, "If this corrects a
command that failed, add `--fails \"<that command's first words>\"`." Either way, name it in the
audit.

## 11. S2 collision: none in files or keys, one in output

S2 creates `scope.py` and `tests/test_scope.py`, and uses the state keys `shown` and `refused`.
S3 uses `failed` and `fails_refused`. They are disjoint, and `tests/e2e/` gets a separate file
from each slice.

Both answer PreToolUse on Bash. The dispatcher joins their denies into one reason and keeps S2's
`context` beside S3's `deny` (`main.py:136-143`). The page does not say whether context survives a
deny (finding 1).

Change: one line in the task. "If S2 denies the same call, both reasons are joined. Do not rely
on `context` reaching Claude on a denied call: everything the refusal needs is in the deny text."

## 12. Small ambiguities the executor would otherwise guess

- "Covers" (section 2) should use the same matcher as section 3. Say so.
- State `failed` at 500 items: if `add_item` refuses, skip the nudge (fail open), and say so.
- `who` and `date` in the deny text: use `said_by_name` or "the person" for person rules,
  "Claude" otherwise, and `said_at[:10]`, as `store.rule_line` does.
- `export A=1 B=2; npm test` and `env FOO=1 npm test`: strip `env` and its assignments too.
- Read `tool_input.command` only when it is a string. Treat a missing or non-bool `is_interrupt`
  as false.

## 13. Size

As written, the task is about half a day: signature, two handlers, about 15 tests and one e2e
scenario. The e2e with haiku is the part most likely to run long, because of retries and its
nondeterminism. Findings 2, 3, 4, 7 and 8 add about 1.5 hours and are needed for job 4 on an
unseen project.

If time runs short, cut in this order, keeping the visible result:
1. finding 5's optional PostToolUse retire hint;
2. finding 6 (record it as missed);
3. finding 10's cue line (record it as dropped);
4. the `expire.applies` hook-in (record it).

Never cut the classifier (finding 2), the signature fixes (finding 3) or the session-3 refusal
demo (finding 9).
