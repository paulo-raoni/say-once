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
