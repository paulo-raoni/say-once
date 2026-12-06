# Audit: refactor-b (S8 4b)

Executor: Sonnet 5.5 (claude-sonnet-5-5). Branch `refactor/s8-shared-helpers`, main merged in at 11610ea
(no conflict in tidy.py; its Store constructions were re-located: five in tidy.py, all now `common.store(ctx)`).

## What was built
- `solution/lib/say_once/common.py`: `who`, `who_labeled`, `scrubbed`, `scrubbed_fields`, `answer`,
  `answer_lines`, `store`, `rules`, `SKIP_DIRS`. Imports only `copy` at the top; secrets/store are imported
  inside the functions, and `store_mod.Store` is looked up at call time (test_expire's patch still bites).
- `store.py`: module write counter `writes()`, bumped (in `finally`) by `_write`, `_write_raw` (so
  `_write_back`), `_remove_entry`, `_remove_link`.
- Callers updated, no aliases: remember, scope, failures, enforce, expire, usage, tidy, written, secrets,
  backstop. `remember._scrub` and `expire._scrub` stay (4e).
- Inline Store constructions now through the cache: scope (404), failures (556), usage (70), tidy (5),
  written (450, 550). store.py:884 (watcher's own Store) is a writer and bumps the counter.
- The CLI gets the cache too (its ctx is per command).

## Differences kept, for the owner (nothing a person or Claude sees was unified)
1. `who` (remember, failures: "Ana", "the person", "Claude") vs `who_labeled` (scope and, through
   `scope._body`, enforce: "the person (Ana)", "Claude (X)"). Same rule reads differently in a rule recall
   and in a scope/enforce line.
2. `scrubbed` (prose pass; enforce, failures) vs `scrubbed_fields` (no prose pass; scope, and enforce
   answers marked fields_scrubbed).
3. scope's `_answer` was enforce's `_answer(..., fields_scrubbed=True)` exactly; now one function.
4. expire's `_answer` (entropy scrub, empty lines dropped, no deny) is `answer_lines`, fed by expire's own `_scrub`.
5. `expire.SKIP_DIRS` kept: lacks .tox, vendor, .worktrees and has .next; switching would change what its
   walk finds. `enforce._SCAN_SKIP` kept: a 3-name filter on `git ls-files` output; the wide set would hide
   tracked files under vendor, dist and so on. Both commented where they are.

## Conflict with the task (C-16)
Revision 1 said: no per-file stat check. The unchanged test `tests/test_hooks.py::test_block_differs_said_once_per_block`
calls `remember.on_SessionStart` several times with one ctx and adds rules from another process between
calls, so a ctx-only cache with the counter failed it. I added one `os.stat` of the rules folder (mtime_ns,
inode, size) to the validity key. It is not a read of the rule files, so the read counts are unchanged. It also
narrows the accepted parallel `say-once add` difference (a rule added from another process after the first
read is seen on the next call unless it lands in the same clock tick). The author may overrule.

## Other notes
- Accepted difference (finding 5): a `say-once add` in another process landing within the same mtime tick of
  the read is not seen until the next dispatch.
- Finding 11: `tests/test_s8_job6.py:340` string scan now covers common.py; `secrets.own_text` reads loaded
  `say_once.*` modules; common is always imported by its callers (secrets imports it), so "the person" stays in
  the plugin's own text. The whole suite passes.
- An existing test (`test_tidy.test_no_store_io_unless_a_saved_add`) counts Store constructions: `common.store`
  reads through the Store it built, so one construction per call is kept.

## Store.list reads per event (probe: `main.dispatch`, CLAUDE_PLUGIN_DATA set; no rules / one rule)
| Event | before | after |
| --- | --- | --- |
| SessionStart | 2 / 6 | 1 / 1 |
| UserPromptSubmit | 3 / 4 | 1 / 1 |
| PreToolUse Bash | 3 / 3 | 1 / 1 |
| PreToolUse Edit | 2 / 2 | 1 / 1 |
| PostToolUse | 1 / 1 | 1 / 1 |
| Stop | 1 / 1 | 1 / 1 |

## Tests
`tests/test_s8_shared_helpers.py`, 22 tests. On main the helper tests cannot import common; of the cache
tests only "one read per dispatch for every event" fails on main (behaviour), the others pass on main without
a cache or cannot run. The whole-SessionStart test (a rule expired by date) passes on main's snapshot, so the
literal is main's output. The write tests hide the folder stamp so only the counter can drop the cache.

## Mutation
Prediction (written before the run): neutering `store._changed` makes exactly these fail: the five
counter tests (write through another store, update through another instance, watcher removal, a store made by
common after an update, raw write counter); everything else, including the existing suite, stays green.
Result: exactly those 5 failed in the new file, 955-test run showed failures=5 and no other. Reverted with
`git checkout`; `git status` and `git diff HEAD` were empty afterwards.

## Gates
unittest 955 OK (38 s); SAY_ONCE_TEST_NO_GIT=1 OK; tests/run-py39 OK; `claude plugin validate solution`
passed (with its usual warnings); `./check` all PASS. Live on sonnet, one at a time, normal config:
test_s1_remember, test_s4_enforce, test_h3_block, test_s8_written_rules all OK.
No process left over.
