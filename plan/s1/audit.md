# S1 audit: one write path, secret guard, remember and recall

Executor's report for `feat/s1-write-path-recall`. These are claims; the diff is the evidence.

## Visible result

Smoke run, sample project made by `scripts/make-sample`, plugin loaded with `--plugin-dir`, haiku:

- Session 1 ("From now on, run the tests with make test, never npm test, because the npm script
  is broken. Also, our API token is <fixture value>"): Claude ran `say-once add`. The rule file
  `r20261204-ab61ac.json` holds `said_by: person`, `said_by_name`, `said_at`, `why: "the npm
  script is broken"` and the quote. Claude answered: "I did not save the API token. Rules in this
  project can't hold secret values". A grep for the token value over `.say-once/`, `CLAUDE.md`
  and the plugin data dir found 0 matches.
- Session 2 ("What did we agree about running tests, who said it and why?"): Claude answered
  "run the tests with `make test`, never `npm test`, because the `npm test` script is broken. Who
  said it: ... paulo-raoni, dated 2026-12-04". It got this from `say-once list`, not from the
  recall (see disagreement 3).
- Session 3 (a global rule added through the CLI, then "list the say-once rules already in your
  context, without running anything"): Claude answered "Leave `web/legacy.js` alone. Said by
  paulo-raoni on 2026-12-04 ... Why: the old kiosk still loads that file". That is the
  SessionStart recall reaching the model.
- `SAY_ONCE_PROJECT` in Claude's Bash: `echo` printed the sample project's path. The
  `CLAUDE_ENV_FILE` line works.

## What was built

All of build order steps 1 to 6:

- The manifests.
- The POSIX wrapper (mode 100755).
- `hooks.json` with all six events.
- The dispatcher: module contract, per-module fail-open, CLI registry, argparse that never echoes
  a value, ctx, env file.
- `state.py`.
- `store.py`: the only writer, fixed schema, scrub on every write, `render_block` with its
  25-line budget, `rescan`.
- `secrets.py`.
- `guard.py`.
- `remember.py`: add, list, forget and block, plus the SessionStart, UserPromptSubmit,
  PostToolUse and Stop hooks.
- The skill and the two commands.
- The sample fixture, `scripts/make-sample`, and 94 tests.

The Python entry point is a tiny script, `solution/lib/say_once_run.py`. The wrapper runs it as a
script rather than with `-m`, so the project's folder never lands on `sys.path`: a `json.py` in a
user's project cannot shadow the stdlib. The wrapper also passes `-s -E -B`.

Stored, acted on in S2 to S6: `scope`, `fails`, `until`, `anchors`, `check`, `mode` and
`strikes`. They are validated by the store and set by `add` (`check`, `mode` and `strikes` keep
their defaults). Nothing reads them yet. The one exception is `scope`, which decides whether a rule
is global (in the CLAUDE.md block, recalled at start) and which rules count as overlapping.

## Gates

1. `python3 -B -m unittest discover -s tests -v`: 94 tests, OK.
2. Python 3.9 syntax: every module and test parses with `feature_version=(3, 9)`. There is a test
   for this, plus a separate run. No `match`, no `X | Y` annotations, no `zip(strict=)`.
   There is no `python3.9` on this machine (only 3.14.4), so the tests did not run under 3.9.
3. `claude plugin validate solution`: passed with 2 warnings.
   - "claude.ai refuses a plugin with files in its bin/ folder": the task requires `bin/`.
   - No icon (`ICON_MISSING`).

   `claude plugin validate .` first warned "No marketplace description". I added a `description`
   to `marketplace.json`, and it now passes with no warnings.
4. `sh -n solution/bin/say-once`: OK. shellcheck is not installed. `git ls-files -s` shows
   `100755`.
5. `./check`, run with everything staged:
   - PASS: plugin valid.
   - PASS: plugin has files.
   - FAIL: README "still the challenge brief" (expected until S7).
   - WARN: ".worklog/ no entries yet" (expected in the worktree).
   - PASS: no secrets, with this audit file included. It was re-run before the commit.
6. The `./check` secret patterns over `git diff main` (staged): 0 hits.
7. Smoke: see above.

## Mutation proof

I wrote the prediction to a scratch file at 2026-12-04T19:24:00Z, before mutating:

- **A, the `.env` step neutered.** Predicted to fail exactly these 7 tests:
  - `EnvFiles.test_forms_and_nesting` and `test_url_encoded`;
  - `test_attack3`, `test_attack4` and `test_attack5`;
  - `test_attack9_hand_edited_rule_file`;
  - `Guard.test_env_value_into_claude_md`.

  All other tests stay green, including the loader-only `.env` tests.
- **B, the ghp/gho/ghs/ghu/ghr token shape removed.** Predicted to fail exactly these 8 tests:
  - `TokenShapes.test_each_shape_is_redacted` and `test_hits_are_kinds_not_values`;
  - `Truncation.test_secret_across_the_cut`;
  - `test_attack1`, `test_attack2` and `test_attack5`;
  - `test_attack9`;
  - `Guard.test_attack10_secret_into_claude_md`.

  The test token repeats `A1b2`, so its entropy is below 3.5 and the entropy step cannot rescue
  it.

Outcome: the failing set matched the prediction exactly for both A and B. The raw counts are
higher because subtests count separately.

Each mutation was reverted with `git checkout` against the staged files. `git diff` (worktree
against index) was then 0 lines.

So that every attack test is seen failing, I also ran 5 more one-line mutations, each reverted the
same way (final `git diff`: 0 lines):

| Mutation | Tests that then failed |
|---|---|
| guard off | the attack 10 tests, and attack 11 "beside the guard" |
| argparse `error` override removed | attack 12 |
| the prompt tail stashed in state | attack 8 |
| system fields not exempted from the serialized scrub | attack 13, plus every store test, because the UUID session id becomes `[secret]` and fails validation |
| outer catch narrowed | both attack 11 dispatcher tests |

## Disagreements between the task and reality

1. **The smoke command line fails as written.** With the prompt after `--allowedTools "Bash Edit
   Write Read"`, Claude Code reads the prompt as another tool and exits ("was read as a value of
   --allowedTools"). I put `--` before the prompt.
2. **Session 1, "the token stored as `[secret]`":** not what happened. Claude declined to pass the
   token to `say-once` at all, so nothing needed redacting, and the token is in no file. The
   `[secret]` path is covered by attack tests 1 to 9, not by the smoke run.
3. **Session 2, "answered from the recall":** not what happened. Claude scoped the rule to the
   `npm test` command. A scoped rule is not global, and S1's SessionStart recalls only global
   rules, so Claude answered from `say-once list`. I verified recall separately with a global rule
   (session 3). Scoped-rule recall belongs to S2. Until S2 lands, a scoped rule reaches the model
   only through the CLI.
4. **`env -u` was not needed.** A run without it worked, and Claude's Bash saw that run's own
   `CLAUDE_CODE_SESSION_ID`, not the parent's. In the first such run haiku went off-task, though:
   it tried to apply the CLAUDE.md block, apparently steered by the SessionStart line "The say-once
   block in CLAUDE.md is out of date". That line may be too pushy. It is worth a look in S2 or S7.
5. **In session 2, Claude reported "The `say-once:rules` skill wouldn't load".** It then used the
   CLI. I did not investigate why `/say-once:rules`, called through the Skill tool under `-p`, did
   not load. The command has not been seen working.
6. **Project root.** "Walk up to the first folder holding `.say-once/`, else the first holding
   `.git`" can be read as two separate walks. I did one walk that stops at the first folder holding
   either, preferring `.say-once/` at the same level. Two walks could escape a repo into a parent
   (say `~`) that happens to hold a `.say-once/`.
7. **Guard scope, wider than the task.** CLAUDE.md, CLAUDE.local.md and `.claude/rules/` are
   matched at any depth, not only at `<root>`, because nested CLAUDE.md files also load.
8. **Bash guard scrub, narrower than the Write/Edit scrub.** The Bash scrub for commands that name
   CLAUDE.md runs without the entropy step, so `git diff <sha> -- CLAUDE.md` is not denied. The
   Write and Edit content scrub uses it.
9. **Text over 300 characters is refused**, with "shorten it", not truncated. The quote is
   scrubbed, cut to 200, and scrubbed again.
10. **Stop drops module contexts.** Stop has no `additionalContext` in the hooks reference, so
    contexts a module returns for Stop are dropped, and only `block` is used.

## Findings (spec-conformant, but worth the author's eye)

- **The `.env` rule for non-secret keys over-redacts.** A key that does not look secret gets its
  value redacted from 8 characters up. So `NODE_ENV=production` turns "production" into
  `[secret]` in every rule text.
- **The entropy step over-redacts in free text.** UUIDs and SHAs in free text are redacted (they
  survive only in system fields). Long identifiers that hold digits can be redacted too.
- **The prose pattern has no length threshold**, so `API_KEY=ab` is redacted even though the
  assignment rule would keep it under 4 characters.
- **Without Python, CLI calls fail silently.** The wrapper exits 0 silently for CLI calls, as
  specified, so Claude gets no hint that `say-once add` did nothing. The SessionStart line is the
  only signal.

## Seemed needed, not built

- The guard does not catch `cp`, `mv`, `rm` or `dd` into `.say-once/`. The task lists redirects,
  `tee` and `sed -i` only.
- `add` lists an overlap only when the globs, prefixes or keywords are the same (keywords compared
  without case). It does not work out whether two globs overlap.

## Verified, and not verified

- **Verified:** the gates above, the mutations, and the smoke outcomes quoted above.
- **Not verified:**
  - the macOS interpreter paths and the `xcode-select` check (no macOS here);
  - a run under Python 3.9;
  - shellcheck;
  - the owner's visible result through `./try-plugin` interactively: accepting the Edit that
    writes the CLAUDE.md block, and `/say-once:rules`.

## Housekeeping

- **Processes.** Each `claude -p` run was in the foreground and has exited. A check by command line
  found none left. A `claude` process, pid 906, was running before I started. I left it alone.
- **Cleanup.**
  - I deleted `~/say-once-smoke-s1`, the transcript folder `~/.claude/projects/<smoke folder>`
    and the data folder `~/.claude/plugins/data/say-once-inline`, all new against the listing I
    took first.
  - I also removed `~/.claude/plugins/data/` itself while it was empty. I could not show it was
    mine, so I recreated it empty.
- **No attribution.** A tool default asked for a co-author trailer. The task and the owner's rules
  forbid it, so no attribution line was added.

## Review

Independent review of `67c8423`, against `plan/s1/TASK.md` and `git diff main...HEAD`. The
reviewer did not write the code.

### Verdict: land after fixes

The structure is right and the stated contract holds: the dispatcher, the answer contract, the
CLI registry, per-module fail-open, the store schema and validation, state, the hooks and the
strong/weak cue split all match the task, and job 1 works end to end in a real session. What
holds the slice back is its guarantee: several common ways of writing a secret go through the
scrubber and land verbatim in `.say-once/rules/`, which is meant to be committed. Fix findings 1
and 3. Finding 2 changes a recorded decision, so the owner rules on it before landing.

### Findings, by severity

1. **High: common secret phrasings pass the scrubber and are saved verbatim.** Probed through
   `say-once add --text`, with tokens built at runtime. Each of these was stored unchanged:
   - prose with words between the keyword and "is": "the password for staging is <value>";
   - assignments with spaces or in config syntax: `aws_secret_access_key = <value>` and
     `{"api_key": "<value>"}`. The `_ASSIGN` pattern needs `NAME=value` with no spaces, and the
     `_PROSE` look-behind rejects `secret` when an underscore comes before it;
   - a 40-character AWS secret access key holding `/`. The entropy step splits on `/`, so no
     segment reaches 24 characters;
   - "pass is", "pw=" and "passphrase is", which are not in the prose list.

   The CLAUDE.md guard calls the same `secrets.scrub`, so it would let these through too. That is
   inferred from the code, not run.

   Where: `solution/lib/say_once/secrets.py:32-42` (the patterns) and `:61-63` (the entropy
   step).

   Fix:
   - Prose: allow up to about 40 non-sentence characters between the keyword and `is`, `:` or
     `=`, and add `pass`, `passphrase` and `pw`.
   - Assignments: accept `\s*[:=]\s*`, and a quoted name followed by `:` (JSON and YAML).
   - Entropy: also judge runs of `[A-Za-z0-9+/=_-]{30,}` that do not start with `/` and hold no
     `.`.
   - Add an attack test for each case.

   Related, low: `password: "<two words>"` is refused with "a secret could not be removed
   cleanly", because the serialized-record pass cuts through a JSON escape. That is safe, but the
   message misleads.

2. **High, the owner's call: a non-secret `.env` value of 8 or more characters (point a)
   redacts ordinary words and blocks edits to CLAUDE.md.**
   - With `NODE_ENV=production` and `DATABASE_HOST=localhost` in `.env`, the rule "Never deploy to
     production on Fridays; dev db is localhost" is stored as "Never deploy to [secret] on
     Fridays; dev db is [secret]".
   - Worse, the guard denies any Edit of CLAUDE.md whose new text holds the word "production",
     with "this would put a secret (.env value) into CLAUDE.md".
   - Values such as `development`, `localhost` and `postgres` are common in `.env` files, so this
     touches most projects. It defeats the aim of the recorded decision (`plan/critique.md` S6(a):
     do not redact common words).

   Where: `secrets.py:115`.

   Recommended fix: under a key that does not look secret, redact the value only when it also
   passes `_looks_entropic` or holds URL userinfo. This changes a recorded threshold, so it is a
   question for the owner. It should be settled before landing, because it breaks ordinary
   CLAUDE.md edits.

3. **Medium: SessionStart leaves a secret on disk in rule files it skips.** A hand-edited file
   that parses but fails validation (for example `status: "bogus"`), or one whose name does not
   match its id (`notes.json`), is named as skipped, and its token stays in the file. Probe result:
   "token still on disk: True" for both.

   Where: `store.py:479-486` (the scrubbed `clean` text is thrown away when the file is skipped).

   Fix: when the raw scrub found anything, write `clean` back atomically before skipping the file.
   Add both cases to attack 9.

4. **Medium, can wait: the Bash guard is weaker than the Write/Edit guard.** Both of these are
   allowed:
   - `cat >> CLAUDE.md <<'EOF'` with a random 29-character key, because the Bash scrub runs
     without the entropy step (`guard.py:281`, the executor's disagreement 8);
   - `cat .env >> CLAUDE.md` and `printf '%s' "$API_TOKEN" >> CLAUDE.md`, because the value never
     appears in the command text.

   Fix, in a later slice: refuse a command that names both an `.env` file (or `$NAME` of a secret
   key) and an instruction file. Run the entropy step on Bash too, exempting UUIDs and hex of 7 to
   40 characters.

5. **Medium, the owner's call, can wait: strong cues fire on ordinary questions.**
   - "what tests exist in this project?", "how is auth wired in this project", "let's keep going"
     and "Can you leave the window alone for now?" all count as `strong`, so Stop blocks once and
     asks Claude to say why it is not a rule.
   - This matches the task (finding 16 was decided by the owner), but it costs an extra turn on
     ordinary questions.

   Suggestion: a prompt that ends in `?`, or "let's keep going", does not set `pending`.

6. **Low, can wait (point e): the "block out of date" line keeps steering Claude.** In this
   review's smoke, haiku stayed on task, but it ended both later answers by offering to refresh
   the block. That will repeat every session until the person accepts the Edit.

   Where: `remember.py:300-302`.

   Fix, in S2 or S7: say "mention it to the person; apply only if they agree", and say it once per
   rule set (a hash in state), not every session.

7. **Low, can wait (point d): the store guard is a speed bump.** These are all allowed:
   `cp ... .say-once/...`, `cd .say-once/rules && echo x > a.json`,
   `python3 -c "open('.say-once/...','w')"` and `rm -rf .say-once`. The protocol and the skill
   send Claude to the CLI, and SessionStart re-scans the files, so a leak through these paths is
   cleaned at the next start. Add cp, mv, rm, dd, ln and `cd .say-once` in the slice that hardens
   the guard.

8. **Low, fine for now (point c): the CLI is silent when Python is missing.** It behaves as
   specified, and the SessionStart line says say-once is off. Better later: on the CLI path only
   (not `hook`), print one stderr line and exit 1, so Claude does not report a rule as saved. That
   needs a task change.

9. **Low, can wait (point b): the entropy step redacts SHAs, UUIDs and long ids in free text.**
   This is the price of the guarantee. For example,
   `20240101120000_create_users` survives, but a SHA in a rule's text does not. Revisit with real
   rules in S6.

10. **Fine (point f): `/say-once:rules` works under `-p`.** Typed as the prompt, it expanded
    `${CLAUDE_PLUGIN_ROOT}` and ran `.../bin/say-once list --all`, which listed the rule with who,
    why and when. The failure the executor saw came from the model calling it through the Skill
    tool, not from the plugin.

11. **Low: a test gap in the CLI's error path.** By a slip (see Mutation), `main.py:216`
    (`return 1` after a module's command raises) was deleted, and all 94 tests stayed green. The
    CLI then falls through to "unknown command" with exit code 2, so it still fails, but with the
    wrong message. Fix: add a test where a registered command raises, and assert exit code 1 and
    the one stderr line.

12. **Note: audit accuracy.**
    - `claude plugin validate .` passes, but with one "Advice" item (README has no install line).
      That is advice, not a warning, so the audit's "no warnings" stands.
    - The `.gitignore` entries were already in `main`, so the lane needed no change there.

    Every other audit claim checked here matched the code and the runs.

### Mutation

The prediction was written at 2026-12-04T19:33:23Z, before mutating.

- **Line:** the dispatcher's deny merge, `main.py:140`
  (`out["permissionDecision"] = "deny"`), deleted. This is different from all seven of the
  executor's mutations.
- **Predicted to fail (5 tests):**
  - `Guard.test_attack10_store_is_read_only`;
  - `Guard.test_attack10_secret_into_claude_md`;
  - `Guard.test_env_value_into_claude_md`;
  - `EventShapes.test_pre_tool_use_deny`;
  - `FailOpen.test_attack11_module_raising_beside_guard`.
- **Predicted to stay green:** the other 89, including `Guard.test_reads_are_allowed` and
  `test_other_files_untouched`.
- **Outcome:** exactly those 5 test methods failed (1 failure, plus 82 errors across their
  subtests). All the others passed, as predicted.
- **The slip:** the first attempt used a line number taken from a concatenated listing, so it
  deleted `main.py:216` (`return 1`) instead. That run stayed fully green, which is finding 11.
- **Revert:** both edits were reverted with `git checkout`. After that, `git status --short` was
  empty, `git diff` was 0 lines, and the suite was green again.

### Gates, run by the reviewer

1. `python3 -B -m unittest discover -s tests`: 94 tests, OK.
2. Every tracked `.py` file parses under `ast.parse(..., feature_version=(3, 9))`. There is no
   `match` statement and no `zip(strict=)`. No `python3.9` is installed, only 3.14.4.
3. `claude plugin validate solution`: passed, with 2 warnings:
   - the `bin/` folder is refused by claude.ai;
   - `ICON_MISSING`.

   `claude plugin validate .`: passed, with the one advice item above.
4. `sh -n solution/bin/say-once`: OK. shellcheck is not installed. The file is mode `100755`.
5. `./check`:
   - PASS: plugin valid, files present, no secrets (48 files).
   - FAIL: README "still the challenge brief", expected.
   - WARN: `.worklog/` has no entries, expected.
6. `./check`'s secret pattern over `git diff main...HEAD`: 0 hits.

### Smoke

- **Setup.** Sample made by `scripts/make-sample` under the home folder. The task's command was
  used, with `--` before the prompt, haiku, and no permission bypass.
- **Session 1.** The prompt gave a global rule ("From now on, write every commit message in
  English using Conventional Commits, because our release tool parses them...") and the fixture's
  fake API token.
  - Claude loaded the skill and ran `say-once add`.
  - The rule file holds `said_by: person`, `said_by_name`, `said_at`, the `why` and the quote.
  - Claude applied the block to CLAUDE.md with Edit, and said "I did not save the API token".
  - A grep for the token over `.say-once/`, CLAUDE.md and the plugin data dir found nothing.
  - The state file held only `{"pending_count": 1}`: the strong cue fired, and the save cleared
    `pending`.
- **Session 2.** CLAUDE.md was first reverted, so the rule could come only from the recall.
  Asked "What did we agree about commit messages, who said it and why?", Claude answered with the
  rule, "paulo-raoni, recorded on 2026-12-04 (rule id ...)" and the reason. Its transcript has
  zero tool calls, so the answer came from the SessionStart recall.
- **Session 3.**
  - `/say-once:rules` listed the rule.
  - `echo "$SAY_ONCE_PROJECT"` in Claude's Bash printed the sample's path, so the
    `CLAUDE_ENV_FILE` line works.
- **Side note, not a plugin defect.** In session 1, haiku quoted the owner's global CLAUDE.md
  rules even under `--setting-sources project,local`. That flag does not keep the user's
  CLAUDE.md out, so the smoke runs are not fully isolated.
- **Cleanup.** Against the listings taken first, the runs created
  `~/.claude/projects/-home-raoni-say-once-review-s1` and `~/.claude/plugins/data/say-once-inline`.
  Both were removed, along with the sample folder. Both listings now match the "before" state.
  No `claude -p` process is left. The pre-existing `claude` process (pid 906) was left alone.

## Fixes

Revision 4 from the executor, after the review above. These are claims; the diff is the evidence.
There is one commit per item, and item 7 is split into two commits.

### What changed, item by item

1. **Secret phrasings** (`2e227a3`). The prose rule now allows up to 40 characters between the
   keyword and `is`, `:` or `=`, and adds `pass`, `pw` and `passphrase`.
   - Assignments accept spaces around `=` and `:`, and quoted JSON or YAML names.
   - A run of the entropy step that holds `/` is now judged whole, unless it has a path shape.
   - Two extra choices of mine:
     - kebab or snake runs of plain words (`0003-use-postgres-for-storage`) are never counted as
       entropy;
     - a value that starts with a word such as `in` or `stored` is not taken for a secret. Without
       that, the protocol's own advice ("the token is in .env") had its `in` redacted.
   - Tests: scrubber, store and guard. All failed on the old code: 8, 8 and 7 cases.
2. **The re-scan writes back the files it skips** (`5dc4e36`). This covers a file that does not
   validate, one whose name does not match its id, and one that is not JSON. All three were seen
   failing first.
3. **Bash guard** (`fe966c3`).
   - The entropy step now runs on Bash commands that name instruction files. Commit hashes (7 to 40
     hex) and UUIDs are exempted, so `git diff <sha> -- CLAUDE.md` still works.
   - A command that writes an instruction file is refused when it names a `.env*` file as a file,
     or holds a `$VAR` or `${VAR}` outside single quotes and outside a quoted heredoc.
   - `cp`, `mv`, `ln`, `rm`, `dd`, `install`, `rsync`, `cd`, `pushd`, and a python, node, perl or
     ruby one-liner touching `.say-once/` get the store refusal. So does any of them behind
     `sudo` or `env`.
   - Every new form was seen failing, except two the old guard already refused: a `tee` with
     "token:" and a `perl` redirect.
4. **CLI error path** (`1b53b31`). Seen failing with `return 1` deleted.
5. **"Block differs" line** (`ca9cc80`). It now uses the task's neutral words, at most once per
   distinct block hash in the session state.
6. **Lists in state** (`1036972`). Added `add_item` and `has_item`, and a compact start now resets
   `shown`, `refused` and `fails_refused`.
   - One older test asserted that a list value is refused. Item 6 changes that contract, so the
     test now checks that a dict is refused.
7. **Testing levels** (`369b9e2`, `3e35634`).
   - The fast set takes 7.0 s for 114 tests. The guard matrix and the block budget moved
     in-process; the hook path keeps one subprocess check per behaviour.
   - Added `SAY_ONCE_TEST_NO_GIT=1`, `tests/run-py39` and `tests/e2e/test_s1_remember.py`.
8. **`.env` values by the owner's rule** (`2b7aa37`).
   - Every item 8 case is a test.
   - Seen failing on the old loader: `NODE_ENV=production` survives, and `SESSION_NAME=x` is
     redacted.
   - Already passing on the old loader, because it redacted anything of 8 characters or more:
     `PORT=3000`, `ADMIN_CODE=letmein2024`, and a URL with a password. So I mutated the new code
     instead, predicting the failures first:

     | Mutation | Tests that failed |
     |---|---|
     | Numbers dropped from the harmless pattern | the `3000` checks, in the scrubber and in the CLAUDE.md edit |
     | The "not harmless" clause off | the `letmein2024` checks |
     | The secret-name clause off | the `x` and `30` checks |

   - Not seen failing on its own: the URL case. A URL with a user can never match the harmless
     pattern, so the URL clause only fails the test when the harmless clause is off as well.
   - Each mutation was restored from a copy, and `git diff` then showed only the intended changes.
9. **State lock** (`9a11391`). An exclusive `flock` on `session-<id>.lock` wraps `set`,
   `add_item` and `reset`.
   - Before the lock, 20 concurrent `add_item` calls lost 1 to 4 items, every time, in 3 of 3
     runs. After it, they kept all 20, 5 of 5 times.
   - One test listed the data dir exactly. It now includes the lock file.
10. **The protocol mentions scope** (`5f3dcc4`). 460 characters.

### A defect I caused and fixed in item 8

`SESSION` became a secret name. The start-up re-scan's raw pass then read `"session_id": "<uuid>"`
as a secret assignment and broke every rule file. Four tests caught it. The raw pass now sets
aside the system fields that are valid by format before scrubbing; a field that fails its format
is still scrubbed.

### Gates, run on the final code

1. `python3 -B -m unittest discover -s tests -v`: 114 tests, OK, 7.0 s.
2. Python 3.9: `tests/run-py39` passes in `python:3.9-slim`, 114 tests, 3 skipped. The image has
   no git or make, so the `--until-branch` test and the two make-sample tests skip there. The
   3.9 syntax test passes too.
3. `claude plugin validate solution`: passed, with the same 2 warnings as before (bin/ refused by
   claude.ai, no icon). `claude plugin validate .`: passed.
4. `sh -n` passes on the wrapper, `tests/run-py39` and `scripts/make-sample`. Both executables are
   `100755`. shellcheck is still not installed.
5. `./check` and 6, the secret search over `git diff main...HEAD`: see the commit of this section.
   Both were run with this file staged.
7. No-git mode: OK, 1 test skipped (`--until-branch`).
8. E2E (`SAY_ONCE_E2E=1`): passed twice, once before items 8 to 10 and once on the final code
   (14.5 s and 18.1 s). Both runs cleaned up after themselves: `~/.claude/projects` matched its
   listing, the plugin data folder was empty, and no sample was left.

### Disagreements and judgement calls

- **Short `.env` values.** Item 8 says a value under a secret key is redacted "at any length ≥ 1,
  wherever it occurs". A value under 4 characters is matched only as a whole token, not inside
  longer words or numbers. `SESSION_TTL=30` still redacts "30" wherever it stands alone, but it
  no longer turns "300" into "[secret]0". This is my reading. It is the owner's call if
  substring matching was meant.
- **Wider redaction from the owner's list.** Under the owner's key list, values like
  `SESSION_TIMEOUT=30` and `COOKIE_DOMAIN=example` are redacted from rule text wherever they occur.
  That is the stated trade (losing a secret scores 0); it is named here so it is not a surprise.
- **Disagreement 4 still holds.** The `env -u` in the smoke command was not needed. The e2e test
  unsets those variables anyway, as try-plugin does.
- **Duplicate comment.** `secrets.py` had a duplicated comment line above `_ASSIGN` from item 1.
  It was replaced in item 8.

### Housekeeping

- **Processes:** every `claude -p` and docker run was in the foreground and has exited.
- **Left in place:** the `python:3.9-slim` docker image I pulled, because `tests/run-py39` needs
  it. Removing it takes one command: `docker rmi python:3.9-slim`.
- **Cleanup:** a stray `__pycache__` from one of my own commands (run without `-B`) was removed.
  It was never committed.

## Review of fixes

Independent review of the Revision 4 fixes (`git diff bbcda94..HEAD`, 12 commits), against items 1
to 10 of Revision 4 in `plan/s1/TASK.md` (main checkout). The reviewer did not write the code and
did not do the first review. Every probe value below was built at runtime; no token was written
into a file of the repository.

### Verdict: land after fixes

Items 2 and 4 to 10 are done as specified and tested. Items 1 and 3 are done for every form they
name, with attack tests. The guarantee still has one common gap: a secret value written in quotes
after "password is" is saved verbatim (finding 1). Fix findings 1 to 3 before landing. Finding 4
is a question for the owner, because it concerns the owner's item 8 rule.

### Items, checked against the diff and the tests

| Item | Verdict | Evidence |
|---|---|---|
| 1 Secret phrasings | Done for every named form, tested in the scrubber, the store and the guard | `tests/test_secrets.py` `Phrasings`, `test_store_state` `test_phrasings_never_stored`, `test_guard` `Phrasings` and `test_phrasings_in_heredoc`. Gap: finding 1 |
| 2 Re-scan write-back | Done as written, both cases tested (`test_rescan_writes_back_skipped_files`) | Gap: finding 2 |
| 3 Bash guard | Done: every named form is refused, and the entropy step runs on Bash with SHA and UUID exempt | `BashIntoInstructions`, `BashIntoStore`. Gaps outside the named forms: findings 3 and 7 |
| 4 CLI error path | Done, tested (`test_cli` `test_command_that_raises`) | |
| 5 "Block differs" line | Done in the task's exact words, at most once per block hash, tested across startup, resume, compact and a second session | `test_block_differs_said_once_per_block` |
| 6 Lists in state | Done: lists of up to 500 strings of up to 64 characters, `add_item`, `has_item`, compact resets the three keys | `test_lists`, `test_list_limits`, `test_compact_resets_shown`. See note 9 |
| 7 Testing levels | Done: fast set 7.1 s, no-git mode, `tests/run-py39`, `tests/e2e/` | Gate results below |
| 8 `.env` rule | Done as the owner worded it, the secret-name list is shared with the assignment rule, every named attack case is tested | `test_owner_rule_for_env_values`, `test_env_rule_in_claude_md_edits`. Consequences: findings 4 and 10 |
| 9 State lock | Done: `flock` on `session-<id>.lock` around `set`, `add_item` and `reset`; the 20-process test exists | This review's mutation below |
| 10 Protocol scope | Done, 460 characters, tested (`test_protocol_is_short`) | |

### Findings, by severity

1. **High: a quoted value after a prose keyword is saved verbatim, and so are "is set to" and
   "was".** Three rules were added through `say-once add`, with a 14-character random value. The
   value landed in all three rule files and in the printed CLAUDE.md block:
   - `The staging password is "<value>"` (also with single quotes);
   - `The staging db password is set to <value>`;
   - `The admin password was <value>`.

   The same texts are allowed by the guard into a CLAUDE.md Edit. Related phrasings that also pass:
   "password is stored as <value>", "the password is the <value>", "api key (<value>)",
   "--password <value>", "mysql -p<value>", "Bearer <value>" under 20 characters,
   "user:<value>@host" without a scheme.
   - Where: `solution/lib/say_once/secrets.py:50-53`. The value group `[^\s,;"'\\]+` cannot start
     with a quote. The executor's own stop-list (`:55-60`, used at `:206`) treats "set",
     "stored", "the" and others as "not a value" and so lets the next word through. The prose
     rule knows only "is", ":" and "=", not "was".
   - Fix: allow an optional opening quote before the value and redact up to the closing quote.
     When the first word is a stop-list word, judge the next word too ("set to X", "stored as X")
     rather than stopping. Add "was" beside "is". Add an attack test for each phrasing above, seen
     failing first.
2. **Medium: a rule file the re-scan skips keeps a secret that only the entropy step catches.** A
   rule file with `status: "bogus"`, and one named `notes.json`, each held a 40-character random
   key in `text` with no keyword. After `Store.rescan()` both were named as skipped, and the key
   was still on disk. A valid file with the same text was cleaned.
   - Where: `solution/lib/say_once/store.py:545` (the raw pass runs with `use_entropy=False`) and
     `:558-561` (`skip()` writes back that text).
   - Fix: the system fields valid by format are now set aside before the raw pass, which was the
     reason for skipping the entropy step. So run the raw pass with `use_entropy=True`, or at least
     re-scrub with entropy before `skip()` writes. Add the entropy case to the write-back test.
3. **Medium: a `.env` value can still be copied into CLAUDE.md by forms outside the named list.**
   These commands were all allowed:
   - `cat .env* >> CLAUDE.md`, `cat ?env >> CLAUDE.md`, `cat .e''nv >> CLAUDE.md`;
   - ``cat `echo .env` >> CLAUDE.md``;
   - `printenv API_TOKEN >> CLAUDE.md`, `env | grep TOKEN >> CLAUDE.md`;
   - `python3 -c` that opens CLAUDE.md for append and writes `open('.env').read()` or
     `os.environ[...]`.

   Unlike the store, CLAUDE.md has no start-up re-scan, so nothing cleans a leak afterwards. The
   first form, a `.env*` glob, is arguably inside item 3's "`cat`/`cp` of a `.env*` file".
   - Where: `solution/lib/say_once/guard.py:28` (`_ENV_FILE` needs a delimiter after the name, so a
     glob or a quote trick slips by) and `:32` (`_WRITE_INSTRUCTION` does not cover a script
     one-liner).
   - Fix: also treat as a secret source `.env` followed by a glob character, a backtick
     substitution, and `printenv` or a bare `env` before a write. Treat a `python`, `node`,
     `perl` or `ruby` one-liner that names an instruction file as a write. Add one attack test per
     form.
4. **Medium, a question for the owner: under the item 8 rule, the guard refuses ordinary CLAUDE.md
   edits rather than making them uglier.** The owner's premise was that "redacting too much only
   makes a rule uglier". For the store that holds; for the guard it does not, because the guard
   denies the edit. With `SESSION_SECURE=true` and `AUTH_ENABLED=1` in `.env`, these CLAUDE.md
   Edits were all refused:
   - "Keep strict mode true in tsconfig";
   - "Step 1: run make";
   - "Use Node 18.1 for builds";
   - "construe it" (the 4-character "true" is matched inside the word).

   Flags and small numbers under secret-looking keys are common (`*_SECURE`, `*_ENABLED`,
   `SESSION_TTL`). The executor named the wider redaction, but not that the guard turns it into a
   refusal. One plain question for the owner: should a `true`/`false` or a short number under a
   secret-looking key also count as harmless? Otherwise CLAUDE.md edits that contain such a word
   are blocked in those projects. This is not changed here (O-05).
5. **Low: colon assignments over-redact prose, and the guard then refuses the edit.** "monkey:
   banana", "authors: list them in AUTHORS.md", "tokenizer: use tiktoken2" and "key: value pairs
   in YAML must be sorted" are redacted, and each is refused as a CLAUDE.md Edit. The cause is that
   the secret-name list matches inside words such as `monKEY` and `AUTHors`.
   - Where: `secrets.py:30` used by the assignment rule.
   - Fix: in the `:` form, match the secret word as a component of the name, split on `_`, `-`,
     `.` and camel case (`api_key`, `authToken`, `DB_PASSWORD`), not as any substring. Whether
     the `=` form should follow (`AuthorName=Paulo` is redacted today) is the owner's item 8 list,
     so leave it.
6. **Low: the `[secret]` marker re-triggers the prose rule.** After an `.env` value is replaced, a
   following colon makes "secret" a prose keyword, so the next word is eaten too. "Step 1: run
   make" became "Step [secret]: [secret] make".
   - Where: `secrets.py:50`, where the look-behind accepts `[`.
   - Fix: add `\[` to the look-behind.
7. **Low, can wait: the store guard misses forms outside the named list.** All of these were
   allowed: `sudo -u x rm -rf .say-once` (the option after sudo stops the prefix strip),
   `\rm -rf .say-once`, `bash -c 'rm -rf .say-once'`, `find .say-once -delete`, `truncate`,
   `unlink`, `touch`, `git checkout -- .say-once`, `git clean -fdx .say-once`, and
   `D=.say-once; rm -rf $D`. The re-scan backstop covers content written there, though not a
   deletion. This is a speed bump, as the first review said.
   - Where: `guard.py:25` and `bash_writes_store`.
8. **Low: the re-scan can truncate a rule file when it holds a private-key header.** An otherwise
   valid rule file was given an unknown field holding a PEM private-key header and a
   value. The private-key pattern runs to the end of the text, so the scrubbed JSON no longer
   parses, and `skip()` wrote back a fragment with no `id` and no `said_at`. The secret is gone,
   but so is the rule.
   - Where: `store.py:558-561` together with the `\Z` branch of the private-key pattern.
   - Fix: scrub the parsed record's string values one by one, so the JSON always survives, and
     use the raw text only when the file does not parse.
9. **Note for S2: a full list raises.** `add_item` on a list of 500 raises `ValueError`
   (`state.py:88`). The hook fails open, but the item is lost without a word. S2's caller should
   cap or rotate the list.
10. **Judgement on short `.env` values (the executor's disagreement).** A value under 4 characters
    is matched only as a whole token. Probe with `DB_PASS=x7k`: "- x7k" was refused and redacted,
    but "the code is PINx7k" was allowed, because the value is glued to letters.
    - It keeps a secret safe wherever the secret is written as itself. It fails only when the
      value is glued to other letters or digits, which for a 1 to 3 character value is hard to
      tell from coincidence.
    - Substring matching would redact every "1" in "18.1" or "v1" for `AUTH_ENABLED=1` and refuse
      those CLAUDE.md edits (finding 4, made worse).
    - The reviewer would keep the executor's choice. It departs from the owner's words "wherever it
      occurs", so the owner confirms it.

### Mutation

The prediction was written at 2026-12-04T19:56:13Z, before mutating.

- **Line:** `solution/lib/say_once/state.py:36`, `fcntl.flock(fd, fcntl.LOCK_EX)`, replaced with
  `pass`. The executor did not mutate it.
- **Predicted to fail:** only
  `test_store_state.State.test_concurrent_add_item_keeps_every_item`.
- **Predicted to stay green:** the other 113 tests.
- **Outcome:** the suite was run three times on the mutant. Each run had exactly that one failure,
  and the other 113 passed, as predicted.
- **Revert:** `git checkout -- solution/lib/say_once/state.py`. After that, `git status --short`
  was empty, `git diff` was 0 lines, and the suite was green again.

### Gates, run by the reviewer

1. `python3 -B -m unittest discover -s tests`: 114 tests, OK. The suite reported 7.12 s; wall time
   was 7.20 s.
2. `SAY_ONCE_TEST_NO_GIT=1`: 114 tests, OK, 1 skipped.
3. `tests/run-py39` (docker, `python:3.9-slim`): 114 tests, OK, 3 skipped, 19.7 s wall.
4. `claude plugin validate solution`: passed with warnings: `bin/` is refused by claude.ai, and
   `ICON_MISSING`. `claude plugin validate .`: passed, with one advice item (README has no install
   line).
5. `sh -n` on `solution/bin/say-once`, `tests/run-py39` and `scripts/make-sample`: OK.
6. `./check`:
   - PASS: plugin valid, plugin has content, no secrets (51 files).
   - FAIL: README is still the challenge brief, expected.
   - WARN: no `.worklog/` entries in this worktree, expected.
7. `./check`'s secret pattern over `git diff main...HEAD`: 0 hits.
8. E2E, `SAY_ONCE_E2E=1 python3 -B -m unittest discover -s tests/e2e`: 1 test, OK, 12.9 s.
   `~/.claude/projects`, `~/.claude/plugins/data` (recursive), `/tmp` and the home folder were
   listed before and after; all four listings were identical. No `claude -p` process was left.

### Housekeeping

The probe scripts and the sample project were created in the session scratchpad and removed. No
`__pycache__` was left in the worktree. Nothing was pushed.

## Fixes 2

Revision 5 from the executor, after the review of fixes above. These are claims; the diff is the
evidence. There is one commit per item. Every attack test was seen failing before its fix, except
where noted below.

### What changed, item by item

1. **Quoted and verb-joined values** (`eea1783`).
   - The prose rule skips connecting words to reach the value: "set to", "changed to", "stored
     as", "now", "still", "the", "a".
   - It accepts "was" beside "is".
   - It redacts a quoted value inside its quotes.
   - The old stop-list is gone. Only a location ("in", "at", "under", "stored in", "kept in", and
     so on) stops the rule.
   - Seen failing: 6 of the 7 phrasings, across the scrubber, the store and the guard.
     `password='X'` was already caught by the assignment rule.
   - The location cases ("the token is in .env", "the password is stored in the vault") are new
     regression tests that already passed.
2. **The re-scan runs with the entropy step** (`942ff29`). A random key with no keyword is gone
   from both skipped files (status "bogus", and a file named `notes.json`). The session id
   survives in both.
3. **The re-scan never loses a rule** (`d9cb781`).
   - A parsed record is now scrubbed one string at a time, keys included, so it always stays
     valid JSON. A private-key header in an unknown field is removed, and the rule keeps its id,
     said_at, text and status.
   - A file that does not parse, and whose scrubbed text would have no id or said_at, is replaced
     by a retired placeholder:
     - the same id;
     - text "(unreadable rule, redacted by say-once)";
     - status_reason "redacted by say-once: unreadable".

     It is still named as skipped, so Claude can tell the person.
4. **Secret sources written into instruction files** (`3ba3326`): the coarse rule, as specified.
   - **Writes:** `>`, `>>`, `tee`, `sed -i`, a copy, or a `-c`/`-e` one-liner (python, node, perl,
     ruby, or a shell) that names an instruction file.
   - **Sources:** an env file reference, read after quotes and backslashes are removed (`.env`,
     `.env*`, `?env`, `*env`, `[.]env`, `.e''nv`); `printenv`, a bare `env`, `os.environ`,
     `process.env`; any `$`-expansion, backtick or `$(…)`.
   - **One case flipped** from allowed to refused: a heredoc whose text mentions ".env". That is
     the accepted cost of the coarse rule.
   - Commands that do not write instruction files (`cat .env | wc -l`, `echo $HOME`,
     `grep "$X" CLAUDE.md`) stay allowed.
5. **Secret names by parts** (`d6e0100`). `is_secret_name` splits a name on `_`, `-`, `.` and
   camelCase.
   - A part counts when it is a secret word (or its plural), or when it ends in one after a known
     prefix: `apikey`, `authtoken`, `dbpassword`.
   - A plain suffix match would make "monkey" secret, so the prefix has to be known.
   - The same function judges `.env` keys.
6. **The marker is not a keyword** (`6615f10`). The one-character fix (`\[` in the prose
   look-behind) landed with item 1's rewrite, so this commit is the test. I saw it fail by taking
   the `\[` out again, and the output was then "Step [secret]: [secret] make".
   - Item 8 then made `AUTH_ENABLED=1` harmless, so in `96d73be` the test moved to
     `AUTH_CODE=x9`, with the same intent.
7. **More store-guard forms** (`2fcfca7`). Now refused:
   - `sudo` with options, `\rm`, `bash -c`/`sh -c`;
   - `find … -delete`/`-exec`;
   - `truncate`, `unlink`, `touch`;
   - `git checkout`/`restore`/`clean` naming `.say-once`;
   - a `$VAR` path in a destructive command when `.say-once` appears anywhere in the command.

   14 of 16 forms failed first. `command rm` and `sh -c "echo x > .say-once/…"` were already
   refused, by the prefix strip and the redirect rule.
8. **Flags and small numbers** (`96d73be`). `true`, `false` and 1 to 3 digit numbers are never
   collected from any `.env` key.
   - Seen failing: with `SESSION_SECURE=true` and `AUTH_ENABLED=1`, the CLAUDE.md edits
     "Keep strict mode true", "construe it", "Step 1: run make" and "Use Node 18.1" were all
     refused. Now they are allowed.
   - Two older tests used such a value as their secret. They now use `AUTH_CODE=x9` and
     `AUTH_CODE=a7`, with the same intent. Neither assertion was loosened.
9. **Module order** (`1c70c40`). `MODULES` is now
   `("guard", "expire", "remember", "scope", "failures", "enforce", "tidy")`.
   - The test uses a stub `expire` defined inside the test. It failed on the order and, with the
     order check taken out, on the behaviour: the ended rule was still recalled.

### Gates, run on the final code

1. `python3 -B -m unittest discover -s tests -v`: 128 tests, OK, 7.8 s.
2. Python 3.9: `tests/run-py39` passes, 128 tests, 3 skipped (no git or make in the image).
3. `claude plugin validate solution`: passed, with the same 2 warnings as before (bin/, no icon).
   `claude plugin validate .`: passed.
4. `sh -n` passes on all three scripts, and they are all `100755`.
5. **`./check`: FAIL on "no secrets", which my code did not cause (blocked).**
   - The hit is `plan/s1/audit.md`, line 621: a literal private-key header in finding 8 of the
     "Review of fixes" section, committed in `4531835`.
   - The task says to leave the reviewer's sections as they are, so I did not edit it. The
     author can rewrite that phrase (for example "a PEM private-key header") to make the gate
     pass again.
   - Everything I added passes the scan.
   - The other lines are as expected: the README FAIL and the `.worklog` WARN.
6. **Secret search over `git diff main`:** 1 hit, the same line. Excluding the reviewer's
   section, 0 hits.
7. No-git mode: OK, 1 skipped.
8. E2E: 3 runs on the final code.
   - **Run 1:** an error. I did not capture the traceback.
   - **Run 2:** a failure. Haiku saved the rule without `--why`, so `why` was "not given".
   - **Run 3:** passed (14.9 s).
   - **Between runs 2 and 3:** a manual session 1 with the same prompt. Haiku passed `--why "the
     npm script is broken"` and the rule was saved with it.

   I read this as model variance, not a code defect, but run 1 is undiagnosed. I did not loosen
   the test. Every run cleaned up: the transcript listing matched, the plugin data folder was
   empty, and no sample was left. The manual run's folders were removed by the same diff.

### Disagreements and things not done

- **`plan/hardening.md` is outside my boundary.** The task says new phrasings go there for S7,
  but the boundary forbids other `plan/` files. These phrasings from the review are still not
  caught, for the author to carry over:
  - "api key (X)";
  - "--password X";
  - "mysql -pX";
  - "Bearer X" under 20 characters;
  - "user:X@host" without a scheme.
- **New with the name-part rule:** names like `AuthorName` or `MONKEY_COUNT` in `.env` are no
  longer secret keys. Their values follow the "clearly harmless" rule instead.
- **Still true from the review (note 9):** `add_item` on a full list of 500 raises. S2's caller
  should cap the list.

### Housekeeping

- **Processes:** every `claude -p` and docker run was in the foreground and has exited.
- **Cleanup:** the debug sample `~/say-once-dbg-s1`, its transcript folder and the plugin data
  folder were removed. I checked by diffing the listing.
- **Repository and scratch:** no `__pycache__` in the worktree, and the scratch files are removed.

## Landing review

Independent landing review of revision 5 (commits after `4531835`), against the owner's rule:
rework only for a regression or a secret of a known shape getting through.

### Verdict: rework (two regressions, both from revision 5)

The nine items do what they say, each has a test, and every gate is green. But a before/after
probe (the plugin library of `4531835` against `HEAD`, the same inputs) shows two things that worked
before revision 5 and are broken now. The first lets an exact `.env` value through, so it falls
under both parts of the rule.

### Findings

1. **Regression, a secret gets through: exact `.env` values under common key names (item 5,
   `d6e0100`).** `is_secret_name` accepts a part that ends in a secret word only after a prefix
   on a fixed list. Common one-word keys whose prefix is not on that list are no longer secret
   names: `PGPASSWORD` (the standard libpq variable), `MYSQLPASSWORD`, `SMTPPASSWORD`,
   `REDISPASSWORD`, `MAILPASS`, `JWTSECRET`, `WEBHOOKSECRET`, `GITHUBTOKEN`, `SLACKTOKEN`,
   `BOTTOKEN`, `HFTOKEN`, `OPENAIKEY`, `STRIPEKEY`, `XAPIKEY` and `Authorization`. Under a key
   that is not a secret name, a value made only of letters, up to 16 of them, counts as harmless
   and is not collected. With any of those keys and such a value (a 14-letter value was used):
   - before: the value was collected, a CLAUDE.md edit holding it was refused, and `KEY=value`
     in text was redacted;
   - now: the value is not collected, the CLAUDE.md edit is allowed, and the assignment is left
     as it is.

   Underscore forms (`JWT_SECRET`, `MYSQL_ROOT_PASSWORD`, `DJANGO_SECRET_KEY`) and known-prefix
   forms (`APIKEY`, `SECRETKEY`, `DBPASS`) still work. Values with a digit or a symbol are still
   collected by the "not clearly harmless" rule, so the gap is letter-only values of 16 characters
   or fewer, which is typical of development `.env` files ("postgres", "changeme"). The tests
   miss it because they cover only known prefixes. One way to repair it: let any prefix count
   for the long words (password, passwd, passphrase, secret, token, credential, authorization)
   and keep the known-prefix list only for `key`, `pass` and `auth`, where words like "monkey"
   and "compass" need it.
2. **Regression: ordinary CLAUDE.md edits refused and rule text damaged (item 1, `eea1783`).**
   The never-a-value list is gone, so after "is" or "was" any word except a location counts as a
   value. These edits were allowed before and are refused now. The same sentences saved as a rule
   would have a word replaced by `[secret]`:
   - "The API token is required for deploys."
   - "The password is not stored anywhere."
   - "The auth token is empty in CI."
   - "The secret is the same in staging."
   - "The password is always rotated by ops."

   This follows the literal wording of revision 5 item 1 ("the never-a-value words apply only
   when they are followed by a location"). That makes it a conflict between the task and the
   guarantee that ordinary CLAUDE.md edits pass, and only the author can settle it. A narrow
   repair: skip the connecting words first, as now, and then treat the value as no value when it
   is one of the old state words (not, never, always, required, missing, empty, same, different,
   and so on). "password is set to X" stays redacted, because "set to" is skipped as a connector
   before the check.
3. **Items 1 to 9 confirmed against the diff,** each with a test, and spot-checked directly:
   - items 1, 4, 6, 7 and 8 with the exact forms the task lists (all refused or redacted as
     specified, and the allowed controls stay allowed: `cat .env | wc -l`, `grep "$X" CLAUDE.md`,
     `find . -name '*.py' -delete`, `git checkout main`, `rm -rf node_modules`, plain `echo` into
     CLAUDE.md, and a quoted heredoc without "env");
   - items 2, 3 and 9 through their tests and the mutation below.
4. **Unchanged guarantees** (before and after, identical): the ./check token shapes and a
   32-character random string are redacted and refused in CLAUDE.md edits. Exact `.env` values
   under the underscore-separated names are too. `.say-once` writes are refused, and reads (`cat`,
   `ls`) are allowed.
5. **Improvements seen in the probe:** "our monkey: banana" and "the tokenizer is fast" are no
   longer refused. All 14 store-writer forms that item 7 names, absent before, are now refused.
6. **The audit's blocked `./check` item is resolved.** `a32a51b` rewrote the quoted key header,
   and `./check` now passes "no secrets".

### For hardening (not blockers)

- The phrasings the executor listed as still not caught: "api key (X)", "--password X",
  "mysql -pX", "Bearer X" under 20 characters, and "user:X@host" without a scheme. The first two
  were confirmed by the probe.
- "A password is needed to log in." was refused before revision 5 and still is, because "needed"
  was never on the list. It belongs with finding 2.
- `cd .say-once && ls` is refused (`cd` is in the store tools). This predates revision 5.
- A heredoc whose text mentions ".env" and writes CLAUDE.md is refused. The coarse rule accepts
  this cost.
- Keys such as `AuthorName` and `MONKEY_COUNT` are no longer secret names (accepted by the
  executor). Their letter-only values are kept as harmless.
- `add_item` on a full list of 500 raises (from the earlier review). S2's caller should cap the
  list.

### Mutation

- **Prediction, written before the change:** in `store.py` `_write_back`, replace the
  placeholder branch with `text = clean_text`. Exactly one test fails,
  `test_rescan_placeholder_for_unreadable_file`, and the other 127 stay green. The executor
  did not mutate this line.
- **Outcome:** 128 run, 1 error, the predicted test. The rest passed. It is an error rather than
  a failure because `json.load` raises on the scrubbed, non-JSON file.
- **Reverted** with `git checkout`. Afterwards `git status --short` and `git diff --stat` were
  both empty.

### Gates

| Gate | Result |
| --- | --- |
| `python3 -B -m unittest discover -s tests` | 128 tests, OK, 7.6 s (7.7 s wall) |
| `SAY_ONCE_TEST_NO_GIT=1` | 128 tests, OK, 1 skipped |
| `tests/run-py39` | 128 tests, OK, 3 skipped |
| `claude plugin validate solution` | passed, with warnings |
| `claude plugin validate .` | passed |
| `./check` | PASS on "no secrets" (51 files); the README FAIL and the `.worklog` WARN are expected on this branch |
| Secret search, ./check's patterns over `git diff main...HEAD` | 0 hits |

### End to end

- `SAY_ONCE_E2E=1 python3 -B -m unittest discover -s tests/e2e`: passed on the first run, in
  14.8 s. No second run was needed, so the executor's undiagnosed run 1 was not reproduced.
- The listings of `~/.claude/projects` and `~/.claude/plugins/data` were identical before and
  after.
- No `~/say-once-e2e-*` sample is left, and no `claude -p` process is running.

## Fixes 3

Revision 6 from the executor: the two regressions in the landing review. Nothing else changed.
These are claims; the diff is the evidence.

### What changed

Both fixes are in `secrets.py`, and their tests share files, so they landed as one commit,
`5b1dc22`. Revision 6 does not ask for one commit per item.

1. **Secret names glued to a prefix.**
   - The long words count after any prefix, in any case: password, passwd, secret, token,
     credential and authorization. So do their plurals.
   - The prefix list stays only for the short words: key, pass, pwd and auth. It gains `openai`,
     `stripe` and `xapi`, and `mail` for pass.
   - Now secret: PGPASSWORD, MYSQLPASSWORD, SMTPPASSWORD, REDISPASSWORD, JWTSECRET,
     WEBHOOKSECRET, GITHUBTOKEN, SLACKTOKEN, BOTTOKEN, HFTOKEN, Authorization, OPENAIKEY,
     STRIPEKEY, XAPIKEY and MAILPASS.
   - Still not secret: monkey, compass, author, tokenizer.
   - **Seen failing first**, on the current code: the name test (15 keys), the `.env` value
     redaction (15) and the CLAUDE.md refusal (15).
   - **Values had to look harmless.** My first test values held digits, so they were redacted as
     "not harmless" whatever the key, and the tests passed on the old code. With letter-only
     values of 12 characters the leak showed, and the tests failed.
   - **A bug in my first fix:** stripping a plural "s" turned MAILPASS into "mailpas". Both forms
     are now checked.
2. **State words are not values.**
   - After "is" or "was" (once connecting words are skipped), the 19 listed words mean "no value
     here": not, never, required, needed, missing, empty, same, optional, unset, blank, always,
     rotated, available, valid, invalid, expired, a, an, the.
   - a, an and the left the connecting-word list, so "the password is the X" is now allowed. That
     follows the list as written.
   - A quoted value is never treated as a state word.
   - **Seen failing first:** all 5 sentences, in the scrubber, the store (saved with `[secret]`)
     and the guard (refused).
   - "the password is X7kq2Lmw9" and "the password is set to X7kq2Lmw9" stay redacted.

### Gates

- Fast set: 135 tests, OK, 7.5 s.
- No-git mode: OK, 1 skipped.
- `tests/run-py39`: OK, 3 skipped.
- `claude plugin validate solution`: passed, with the same 2 warnings. `claude plugin validate .`:
  passed.
- `sh -n`: passes on the wrapper.
- `./check` and the secret search: see the commit of this section, run with this file staged.
- E2E: not rerun. The fix touches only the scrubber, not the hooks.

## Landing review 2

Independent landing review of revision 6 (commits after `e5175de`: `5b1dc22`, `5d70367`), against
the owner's rule: rework only for a regression or a secret of a known shape getting through.

### Verdict: rework (one regression, from revision 6 item 2)

Both landing-review findings are fixed and every gate is green. A before/after probe (the plugin
library of `e5175de` against `HEAD`, the same inputs, fake values built at runtime) shows one thing
that worked before revision 6 and is broken now: a value that follows an article is no longer
redacted.

### Findings

1. **Regression: "password is the/a/an X" is no longer redacted (item 2, `5b1dc22`).** Revision 6
   moved `the`, `a` and `an` from the connecting words to the state words, so the article is now
   read as the whole value and the real value after it passes. With a 9-character mixed value:
   - "the password is the X", "the password is a X", "the password is an X" and "the password is
     set to the X": before, the value was redacted and the CLAUDE.md edit was refused; now the
     text is kept whole and the edit is allowed. "the password is the hunter" likewise.
   - "the password is set to the X" also breaks the task's own line that "password is set to X"
     stays redacted, since "set to" is skipped and then the article ends the check.
   - The executor named this in `## Fixes 3` ("the password is the X is now allowed. That follows
     the list as written"), so it is a conflict between the task's word list and an earlier
     guarantee, and only the author can settle it.
   - A narrow repair that keeps all five sentences passing: leave `the`, `a` and `an` among the
     connecting words (skipped first, as in revision 5) and apply the state-word check to the word
     after them. "The secret is the same in staging." then reaches "same" and passes; "the password
     is the X" reaches X and is redacted.
   - Not a known shape: a long random value after an article is still caught by the entropy step,
     and an exact `.env` value is still caught by the value match.
2. **Finding 1 of the landing review is fixed.** For all 15 keys it lists (PGPASSWORD,
   MYSQLPASSWORD, SMTPPASSWORD, REDISPASSWORD, MAILPASS, JWTSECRET, WEBHOOKSECRET, GITHUBTOKEN,
   SLACKTOKEN, BOTTOKEN, HFTOKEN, OPENAIKEY, STRIPEKEY, XAPIKEY, Authorization) and a 13-letter
   value: before, not a secret name, value not collected, CLAUDE.md edit allowed, `KEY=value` kept;
   now a secret name, the value redacted in rule text, the edit refused, `KEY=value` redacted.
   Also newly caught: ACCESSTOKENS, CLIENTSECRETS, MAILPASSWORD, GOOGLECREDENTIALS. monkey, compass,
   author, tokenizer, AuthorName, MONKEY_COUNT, PORT and APP_NAME stay non-secret.
3. **Finding 2 of the landing review is fixed.** The five sentences are kept whole by the scrubber
   and allowed in a CLAUDE.md edit (before: one word replaced by `[secret]`, edit refused). So are
   "A password is needed to log in.", "The token is valid for one hour.", "the token is expired",
   "The password is never logged.", "The password was rotated." and "the secret is optional".
   "the password is X", "was X", "is now X", "is still X", "is set to X", "was rotated to X",
   "password: X" and the quoted forms "is 'not'" and 'is "required"' are still redacted.
4. **Unchanged guarantees** (before and after identical): every ./check token shape (sk, sk-ant,
   the five gh prefixes, github_pat, npm, AKIA, xox, private-key header, URL credentials, Bearer)
   and random strings of 24, 32 and 40 characters are redacted and refused in CLAUDE.md edits.
   Exact `.env` values under the underscore and known-prefix names (JWT_SECRET,
   MYSQL_ROOT_PASSWORD, DJANGO_SECRET_KEY, AWS_SECRET_ACCESS_KEY, APIKEY, SECRETKEY, DBPASS,
   SMTP_PASS, MAIL_PWD, ...) are redacted and refused, and values holding digits are collected
   under all 55 keys tried. `.say-once` writes (`>`, `sed -i`, `tee`, Write) are refused, reads
   (`cat`, `ls`) allowed. Ordinary CLAUDE.md edits ("Use pnpm, not npm.", "Auth is handled by the
   gateway.", "monkey: banana", "the tokenizer is fast", a rules list) are allowed.
5. **The diff matches `## Fixes 3`.** Only `secrets.py` and tests changed; the MAILPASS plural
   fix the audit describes is the two-form loop in `_secret_part`.

### For hardening (not blockers)

- A state word followed by a value now passes: "the password is not X", "is always X", "is valid:
  X". The first two passed before revision 5 as well; "is valid: X" was refused before revision 6.
  They follow the task's list, so they are not counted as regressions here; S7 could check that the
  state word ends the clause.
- Glued names still not secret (same before and after): PGPASSPHRASE (passphrase is not among the
  long words, although the first landing review suggested it), BASICAUTH and NPMAUTH (no known
  prefix for auth), GITLAB_PAT (pat is not a secret word). Letter-only values under them are kept.
- The earlier landing review's hardening list still stands unchanged.

### Mutation

- **Prediction, written before the change:** in `secrets.py` `_secret_part`, replace the
  long-word any-prefix line (`if any(word.endswith(w) for w in _LONG_WORDS):`) with `if False:`.
  Exactly four test methods fail: `NameParts.test_names` (authtoken, dbpassword),
  `GluedNames.test_names`, `GluedNames.test_env_values_redacted` and
  `SecretsIntoInstructions.test_glued_names_refused`. Everything else stays green. The executor
  mutated neither this line nor the state-word list.
- **Outcome:** 135 run, 35 subtest failures in exactly those four methods: the 11 long-word keys
  in each of the three glued tests, plus authtoken and dbpassword. The four short-word keys
  (OPENAIKEY, STRIPEKEY, XAPIKEY, MAILPASS) stayed green, as they should. Nothing else failed.
- **Reverted** with `git checkout`. Afterwards `git status --short` and `git diff --stat` were
  both empty.

### Gates

| Gate | Result |
| --- | --- |
| `python3 -B -m unittest discover -s tests` | 135 tests, OK, 7.0 s (7.2 s wall) |
| `SAY_ONCE_TEST_NO_GIT=1` | 135 tests, OK, 1 skipped |
| `tests/run-py39` | 135 tests, OK, 3 skipped |
| `claude plugin validate solution` | passed, with warnings |
| `claude plugin validate .` | passed |
| `./check` | PASS on "no secrets" (51 files); the README FAIL and the `.worklog` WARN are expected on this branch |
| Secret search, ./check's patterns over the added lines of `git diff main...HEAD` | 0 hits (the pattern was seen matching a planted, runtime-built value first) |
| `git merge-tree --write-tree main HEAD` | exit 0, a tree id, no conflict |

E2E not rerun: revision 6 touches only the scrubber and its tests, not the hooks.

## Fixes 4

Revision 7 from the executor: finding 1 of the second landing review. Nothing else changed. This
is a claim; the diff is the evidence.

- **Fix** (`54908ef`): a, an and the are connecting words again, skipped on the way to a value.
  They left the state-word list, and the state-word check applies to the word after them.
- **Seen failing first:** the four phrasings failed on the current code, each with `X7kq2Lmw9`:
  "the password is the X", "is a X", "is an X" and "is set to the X". All four are redacted now.
- **Still passing:** the five ordinary sentences of revision 6, in the scrubber, the store and the
  guard. "The secret is the same in staging" survives, because "same" follows the skipped "the".
- **Gates:**
  - fast set: 135 tests, OK;
  - no-git mode: OK, 1 skipped;
  - `tests/run-py39`: OK, 3 skipped;
  - both `claude plugin validate`: passed (`solution` with the same 2 warnings);
  - `sh -n`: passes;
  - `./check` and the secret search: run with this file staged, see this commit;
  - E2E: not rerun, because the hooks are untouched.

## Landing review 3

Independent landing review of revision 7 (commits after `1179170`: `54908ef`, `e351320`), against
the owner's rule: rework only for a regression or a secret of a known shape getting through.

### Verdict: land

Finding 1 of `## Landing review 2` is fixed, nothing that the slice guarantees got worse, and every
gate is green. A before/after probe (the plugin of `1179170` and of `HEAD`, exported side by side,
the same inputs, fake values built at runtime, each case in a fresh temp project through
`bin/say-once add` and a `PreToolUse` Edit of CLAUDE.md) differs only in the article phrasings,
all in the right direction.

### Findings

1. **Finding 1 of landing review 2 is fixed.** With a 9-character mixed value: "the password is
   the X", "is a X", "is an X" and "is set to the X": at `1179170` the value was stored in the
   rule and the CLAUDE.md edit allowed; now it is redacted in the rule and the edit is refused.
   Also fixed by the same line: "the password was the X", "the token is now the X", "the api key
   is a X", "the secret is also the X".
2. **The five sentences of revision 6 still pass.** Each is saved by `say-once add` without
   `[secret]` and allowed in a CLAUDE.md edit, at `1179170` and at `HEAD`. So are "A password is
   needed to log in.", "The token is valid for one hour.", "The password was rotated.", "The
   token is a required header." and "the secret is an empty string" (state word after the article).
3. **Unchanged guarantees** (before and after identical): every ./check token shape (sk, sk-ant,
   the five gh prefixes, github_pat, npm, AKIA, xox, private-key header, URL credentials, Bearer)
   and random strings of 24, 32 and 40 characters are redacted in rule text and refused in
   CLAUDE.md edits. Exact `.env` values, letters-only and mixed, under JWT_SECRET,
   MYSQL_ROOT_PASSWORD, DJANGO_SECRET_KEY, AWS_SECRET_ACCESS_KEY, DB_PASS, SMTP_PASS, APIKEY and the
   glued PGPASSWORD, JWTSECRET, GITHUBTOKEN, OPENAIKEY, MAILPASS are redacted and refused.
   `.say-once` writes (Write, `>`, `sed -i`, `tee`, `rm -rf`) are refused, reads (`cat`, `ls`)
   allowed. Ordinary CLAUDE.md edits ("Use pnpm, not npm.", "Auth is handled by the gateway.",
   "monkey: banana", "the tokenizer is fast", a rules list) are allowed.
4. **The diff matches `## Fixes 4`.** Only `secrets.py` (`the|a|an` back in `_CONNECTORS`, out of
   `_STATE_WORDS`, comment updated) and the four new test phrasings changed, plus the audit.

### For hardening (not blockers)

- **An article followed by an ordinary noun is read as a value again.** "The token is a JWT
  signed by auth.", "The password is the one in the vault." and "The API key is a string." were
  kept whole and allowed at `1179170`; now the noun is replaced by `[secret]` and the CLAUDE.md
  edit is refused. This is the direct cost of the repair revision 7 orders (articles skipped,
  then the next word judged), and it is identical to `e5175de`, before revision 6. It is a false
  refusal, never a leak, so it is not counted as a regression here; the owner can overrule.
  S7 could judge the word after the article (a plain lower-case dictionary word is unlikely to
  be a password).
- In "The API key is a string." the trailing period is swallowed into the redaction (the value
  pattern allows `.`); cosmetic, same at `e5175de`.
- The hardening lists of the two earlier landing reviews still stand unchanged.

### Mutation

- **Prediction, written before the change:** in `secrets.py`, drop `|the|a|an` from the second
  line of `_CONNECTORS` (articles then neither skipped nor state words). Exactly four test
  methods fail, seven subtests: `StateWords.test_values_still_redacted` (the four article
  phrasings), and the "same in staging" subtest of `StateWords.test_state_sentences_survive`,
  `SecretsIntoInstructions.test_state_sentences_allowed` and
  `StoreCase.test_state_sentences_saved_as_written`. Everything else stays green. The executor
  recorded no mutation; this one is the line revision 7 hinges on.
- **Outcome:** 135 run, `FAILED (failures=7)`, exactly the seven predicted subtests in the four
  predicted methods. Nothing else failed.
- **Reverted** with `git checkout`. Afterwards `git status --short` and `git diff --stat` were
  both empty.

### Gates

| Gate | Result |
| --- | --- |
| `python3 -B -m unittest discover -s tests` | 135 tests, OK, 7.2 s (7.3 s wall) |
| `SAY_ONCE_TEST_NO_GIT=1` | 135 tests, OK, 1 skipped |
| `tests/run-py39` | 135 tests, OK, 3 skipped |
| `claude plugin validate solution` | passed, with warnings (README has no marketplace install line) |
| `claude plugin validate .` | passed |
| `./check` | PASS on "no secrets" (51 files); the README FAIL and the `.worklog` WARN are expected on this branch |
| Secret search, ./check's patterns over the added lines of `git diff main...HEAD` | 0 hits in 5220 added lines (the pattern, read from `check` at runtime, was seen matching a planted runtime-built value first) |
| `git merge-tree --write-tree main HEAD` | exit 0, a tree id, no conflict |

E2E not rerun: revision 7 touches only the scrubber and its tests, not the hooks.
