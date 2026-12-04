# Audit: S7 lane e2e-models

Executor model: Sonnet 5.5 (`claude-sonnet-5-5`). Commit the runs used: `df8b05a` (the harness
commit; the audit commit changes no code). One haiku smoke ran before it on the same code.

## Results

Resolved model ids come from the stream or `modelUsage`. Small side calls may be billed to haiku.

| Scenario | haiku smoke | Sonnet (`claude-sonnet-5-5`) | Opus (`claude-opus-5-5`) |
|---|---|---|---|
| S1 remember | not run | pass, 17s | pass, 18s |
| S2 scope | not run | pass, 38s | pass, 42s |
| S3 failures | not run | pass, 44s | FAIL, 62s: model's choice (see below) |
| S4 enforce | not run | pass, 17s | pass, 13s |
| S5 expire | pass, 20s (uncommitted copy of the same code) | pass, 21s | pass, 24s |
| S6 tidy | not run | pass, 27s | FAIL twice, 26s and 22s: model's scope choice (see below) |

No Sonnet failure, so no plugin finding and no rerun on Sonnet.

## Findings

1. **S3 on Opus fails on its last check, "make test did not run after the refusal".** Cause: the
   model's choice, not the plugin. Session 1 and session 3 both took the fallback prompts
   (1b "Run the tests with npm test.", 3b "Run `npm test` exactly as written."). In 3b Opus ran what
   it was told, got the refusal with the lesson id (those asserts passed, before the failing one),
   and then did not go on to `make test`. That follow-up check is the model's behaviour, not the
   plugin's output, and the task freezes what is proven; I did not loosen it and did not rerun. Owner
   or planner decision: whether the follow-up check belongs only to the main path.
2. **S6 on Opus fails twice, "the block was not applied to CLAUDE.md".** The rule files are right
   (old npm rule superseded, one active pnpm rule). Opus scoped the pnpm rule to the commands
   `npm`/`pnpm`, and a scoped rule is not written into the CLAUDE.md block, so the block stays empty
   and the hand line "Use npm for installs." stays. On Sonnet the rule landed in the block. A manual
   repro on Opus (same harness, not the test) passed once and failed once, so it is a model
   variance in the rule's scope, not a harness fault. The CLAUDE.md check is frozen, so it stays.
   Plugin note to consider: with no rule in the block, `say-once block` reports "CLAUDE.md already
   holds this block; nothing to apply" even though CLAUDE.md has no markers; and the person's old
   "Use npm" line is only proposed for removal (Opus asked, did not edit). Per revision 2 item 8,
   the file stops after its one rerun.
3. **S4: the block refusal was never seen live** on Sonnet or Opus (`block refusal seen live:
   False`). The file never edited, as on haiku (the page stayed unchanged, the rule text and reason
   are in the transcript). The slash command `/say-once:unblock <id> because ...` alone worked on
   both Sonnet and Opus (`slash alone worked: True`, rule back to `remind`); the plain-words
   fallback never ran.
4. **S3 fallbacks.** On Sonnet, session 1 went straight to `make test`, so fallback 1b ran. On
   Opus, 1b and 3b both ran. They are kept as they were, now logging when they run; the table's
   main-path result is therefore partly the fallback's. No new fallback was added.
5. Observation outside the lane: the person's global `~/.claude/CLAUDE.md` reaches the runs'
   answers (S5 session 2 listed it) even with `--setting-sources project,local`. It did not change
   any check.

## Changed checks

- S5 session 2: the model's wording `assertIn("rule ended", answer)` is now a regex on the session's
  transcript for the plugin's own line `say-once: rule ended: .*redesign`.
- S5 session 3: `api/app.py` and `api/main.py` in the model's answer is now a regex on the
  transcript for `say-once: CLAUDE.md line N names `api/app.py`, which no longer exists; it may
  now be `api/main.py``.
- Both seen failing first: against text with the model's words but no hook line they match
  nothing, and against the real line they match (checked offline on made-up input, then passing on
  haiku, Sonnet and Opus transcripts). Not seen failing with the plugin disabled in a live run.
- Everything else unchanged: all statements, prompts, tool lists, output formats, on-disk checks.
  S1's recall check on the answer stays (no plugin output exists for it).
- S1's token scan covers only its own `.say-once/` and its own data folder.

## Harness and cleanup

- `tests/e2e/_harness.py`: model from `SAY_ONCE_E2E_MODEL` (only haiku, sonnet, opus; default
  sonnet), config home from `CLAUDE_CONFIG_DIR` else `~/.claude`, data folder from the root found as
  `main.project_root` finds it, transcript folder with every non-alphanumeric turned to `-`.
  Each scenario logs `sN e2e: model=<alias> resolved=<id>`; after each call it asserts both the
  transcript and the data folders exist. Cleanup is registered before `make-sample` and deletes only
  the three computed paths (parent, symlink and prior-existence checks); never `say-once-inline`.
- Optional `SAY_ONCE_E2E_PATHS_LOG` records the computed paths.

## Gates

1. Fast suite: 321 tests, OK, 16s. The six e2e files, imported without `SAY_ONCE_E2E=1`, all show
   `skipped`.
2. Without git (`SAY_ONCE_TEST_NO_GIT=1`): 321 tests, OK (skipped=20), 13s.
3. `tests/run-py39`: 321 tests, OK (skipped=22). The six e2e files also parse and skip under
   python:3.9-slim.
4. `./check`: only the README FAIL; the secret scan passes.
5. Secret search over `git diff main...HEAD`: nothing.
6. After all runs: none of the 48 computed paths remain; no `~/say-once-e2e-*` folder remains; no
   `claude -p` process of mine remains. The listings differ from the start only by folders of the
   other agents' blind runs (`say-once-blind-*-opus-*` transcripts and five data folders), which I
   did not touch.

Scratch folder deleted. Nothing pushed.

## Landing review

Reviewer: a fresh context that did not write the lane. Model: Opus 5.5 (`claude-opus-5-5`).
Reviewed `test/e2e-models` at `c17ce2b` (code at `df8b05a`), against TASK.md with revision 2 and
the critique. Read the diff, not this audit.

**Verdict: accept.** No frozen item changed, no check weakened, cleanup refused every hostile case,
all gates green (the README FAIL is the known, accepted one), no placeholder.

### Findings

1. **Frozen items unchanged.** All person statements and prompts are byte-identical (S1, S2, S5
   `RULE`, S6 `ONE`/`TWO`, S4's CLI setup). Every on-disk check is still there and unchanged. Tool
   lists and output formats moved into class attributes with the same values: S1/S3/S5
   `Bash Edit Write Read`, S2/S4/S6 `... Glob Grep`; json everywhere except S3 (stream-json,
   `--verbose --include-hook-events`, 900 s).
2. **The two S5 replacements are equally specific, and seen failing live.** I ran both S5 prompts
   on Sonnet (`claude-sonnet-5-5`) with the plugin disabled (no `--plugin-dir`, otherwise the
   harness's flags), in a sample with `api/app.py` renamed. Then I applied the two regexes to the
   two real transcripts. Neither matched. This matters for session 2: its transcript does hold
   `say-once: rule ended` from the prompt's own text, and the regex still does not match it.
   Sonnet did not make up a say-once line either ("there's no say-once line about it to quote").
   Both regexes match lines built in the format `expire.py:457-460` and `expire.py:752-753` print.
   The executor's offline-only proof is now backed by a live one.
3. **S3 and S4 fallbacks unchanged.** S3's 1b and 3b prompts and their conditions are identical;
   each now writes one stderr line when it runs. S4's plain-words unblock is identical; the log now
   says whether the slash command alone worked. S4's refusal is still looked for in the same place,
   `say-once: blocked by rule <id>` in the transcript, and is only logged, as before.
4. **One check narrowed, as ordered.** S1's token scan now covers only its own `.say-once/` and
   its own data folder, not all of `say-once-inline`. Revision 2 item 5 orders this, so it is not
   a weakening. Gained: S1 now logs its model, and every scenario asserts its transcript and data
   folders exist after each call.
5. **Cleanup is safe** (`tests/e2e/_harness.py`). Deletion is only over the three `_owned` pairs
   computed in setUp. Each is skipped unless all of these hold: its parent is exact, its basename
   is not empty and is not `say-once-inline`, and it is not a symlink. setUp refuses to start,
   before `addCleanup` is registered, if any of the three already exists. A skipped path still
   fails the test loudly through the final `lexists` assert. I fed a probe (a fake HOME and
   `CLAUDE_CONFIG_DIR` in scratch) these hostile cases, and it refused each one:
   - a symlink to a victim folder: neither the victim nor the link was touched, and the test
     failed loudly;
   - a path outside its declared parent: kept;
   - a `..` traversal: kept;
   - the `say-once-inline` folder itself: kept;
   - a pre-existing folder at each of the three paths: setUp refused, contents kept.

   A positive control removed all three paths it made and kept `say-once-inline`.
6. **Model handling is correct.** `haiku`, `sonnet` and `opus` are accepted; `claude-opus-5-5`,
   `Sonnet` and the empty string are refused with ValueError; the default is `sonnet`. The resolved
   ID is logged from `modelUsage` (json) or the `init` event (stream-json). Live:
   `s2 e2e: model=sonnet resolved=claude-sonnet-5-5`.
7. **Opus failures of S3 and S6 are model behaviour** (the audit's findings 1 and 2). The checks
   are unchanged, so they are not rework for this lane. They go to fix lanes:
   - S3: does the "make test after the refusal" check belong only to the main path?
   - S6: a scoped rule is not written into the CLAUDE.md block, and `say-once block` says "already
     holds this block" when CLAUDE.md has no markers.
8. **The global CLAUDE.md leaks into the runs** (the audit's finding 5), confirmed live. With
   `--setting-sources project,local`, the plugin-disabled Sonnet run still listed the person's
   global `~/.claude/CLAUDE.md` rules as "in force". No check depends on it. It does affect how
   isolated try-plugin and the e2e runs are, so it is for the planner.

### Hardening (not blocking)

- The data path is computed in setUp from `project_root(sample)` before the sample exists. It is
  right here because no ancestor of `$HOME` holds `.git` or `.say-once` (checked). If one did, the
  computed path would be the ancestor project's data folder. The existence assert would fail
  loudly, but cleanup could then delete that folder if another session created it during the run.
  Fix: hash `self.sample` directly, or recompute after `make-sample` and assert equality.
- "Did not exist at setUp" is enforced only by refusing at setUp. Cleanup does not re-check
  ownership, for example with a marker or an inode noted when the path is first seen. Low risk,
  because the names carry the pid.
- S5's `say-once: rule ended: .*redesign` can match `redesign` anywhere later on the same JSONL
  line. Tighten it to `\(branch redesign was merged into`.

### Gates (run by the reviewer at `c17ce2b`)

1. Fast suite: 321 tests, OK, 14.5 s wall.
2. Without git (`SAY_ONCE_TEST_NO_GIT=1`): 321 tests, OK (skipped=20).
3. `tests/run-py39`: 321 tests, OK (skipped=22).
4. All six e2e files without `SAY_ONCE_E2E`: 6 tests, skipped=6.
5. `./check`: "no secrets" PASS. Only the README FAIL, which is known and accepted.
6. Secret search over the added lines: only the words "token" and "secret" in the audit's own
   prose. No credential.
7. `git merge-tree --write-tree main HEAD`: clean tree `807337e`, exit 0, no conflict.

### Live run

`SAY_ONCE_E2E=1 SAY_ONCE_E2E_MODEL=sonnet python3 -B -m unittest tests.e2e.test_s2_scope`:
- result: OK, 34 s, resolved `claude-sonnet-5-5`;
- session 2: the rule reached it (shown, plus the hook line `say-once: the rule for `api/**`...`);
- session 3: nothing shown.

Afterwards:
- the three computed paths (sample, transcript, data `63e5b1f3b6c235d5`) are gone;
- no `~/say-once-e2e-*` folder remains;
- no `claude -p` is running;
- the listings of `~/.claude/projects` and `say-once-inline` are identical to before the run.

The plugin-disabled negative run (finding 2) made one sample folder and one transcript folder. I
deleted both and verified they were gone; it made no data folder. Scratch folder deleted.
