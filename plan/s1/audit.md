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
