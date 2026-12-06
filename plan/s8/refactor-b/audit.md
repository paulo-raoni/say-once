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

## Landing review

Reviewer: Opus 5.5 (claude-opus-5-5), a fresh context that did not write the lane. Read the diff
`11610ea...HEAD` (the merge of main brought no change outside the lane's files) and the critique.

### What I ran
- Hook output, main against branch: one script (scratchpad, not in the repo) built a git project with
  a `.env` value, seeded it once and copied it, then fed the same 40 payloads to main's and the branch's
  `bin/say-once`: every event (SessionStart startup, resume and compact, UserPromptSubmit with a
  correction, a keyword and a lift, PreToolUse Bash, Edit, Read and Write, PostToolUse, a failing
  PostToolUseFailure twice, Stop), with no rules and with rules: a person rule with a git name, a Claude
  rule, a rule hand-edited to hold the raw `.env` value, a rule past its `--until-date`, a `--fails`
  rule, a `--forbid` code check, and a written CLAUDE.md rule struck twice then blocked. Then five CLI
  commands (list, list --all, block, tidy, check). 80 outputs compared: all identical byte for byte
  (stdout, stderr, exit code), 34 of them non-empty; the `.env` value reached no output on either.
  `.say-once/` ended identical; data-dir files differ only in inode/mtime stamps and the per-dir random
  backstop key.
- `git diff 11610ea -- tests/`: only the new `tests/test_s8_shared_helpers.py`. No existing test changed.
- Cache attacks, in process: add and update through another Store, rescan, the watcher removing a
  linked rule file and a linked rules folder, deep mutation of returned rules through `common.store`:
  all seen or isolated. With the write counter frozen (another process): 0 of 300 adds missed; 50 of 50
  in-place (non-atomic) edits of a rule file missed within one ctx. Each module imports alone with
  `sys.path` at solution/lib, `say_once.secrets` first: no cycle.
- Mutations, prediction written first. A: drop the folder stamp from the cache key. Predicted the
  stamp test in the new file and `test_hooks...test_block_differs_said_once_per_block` to fail. Only the
  second failed (finding 1). B: return the cached dicts instead of deep copies. Predicted exactly
  `test_the_returned_rules_are_copies`; exactly that failed. Both reverted with `git checkout`;
  `git status` and `git diff HEAD` empty after each.
- Gates: unit suite 955 OK in 39 s; `SAY_ONCE_TEST_NO_GIT=1` OK; `tests/run-py39` OK (70 s);
  `claude plugin validate solution` passed with warnings; `./check` all PASS;
  `git merge-tree --write-tree origin/main HEAD` after a fetch: clean (origin/main is 11610ea).
- Live, foreground, normal config: test_s2_scope (sonnet) OK, test_s5_expire (sonnet) OK, test_h3_block
  (opus) OK. test_s3_failures (sonnet) failed three times on the branch and once on main 11610ea, the
  same way (finding 4).
- Secret search of the diff: nothing (the only hit is the unchanged `SECRET = "[secret]"` marker).

### Findings
1. Low. `test_a_file_replaced_outside_the_store_is_seen_by_the_folder_stamp` does not test the stamp: it
   patches `store.writes` to return 0, which by itself changes the cache key, so it stays green with the
   stamp removed (mutation A). The stamp is still pinned by the unchanged test_hooks test, which fails
   without it. Fix: patch `writes` to return the count it had before the patch.
2. Info. The deviation from Revision 1 (one `os.stat` of the rules folder in the cache key) is justified.
   The unchanged test_hooks test reuses one ctx while a rule is added from another process, and fails
   without the stamp (confirmed by mutation A). The alternatives were to change that test (forbidden) or
   main.py (not owned). The cost is one stat per `common.rules` call, no file reads, and the read counts
   stay as the audit states. Reported as the contract asks. The author may still overrule.
3. Low. The stamp does not see a rule file rewritten in place (not by rename) within one ctx: 50 of 50
   missed. Inside one real dispatch this is the same race the audit already accepts for a parallel
   `say-once add`; across dispatches a new ctx reads fresh. The audit should name it with the accepted
   difference.
4. Info, not this lane. test_s3_failures on sonnet fails on main 11610ea exactly as on the branch: the
   refusal of `npm test` carries the lesson and its id on both, then the model, told to run `npm test`
   "exactly as written", does not go on to `make test`. A model-behaviour flake in the e2e, for the owner.

### Verdict
Land. No output a person or Claude sees changed, no existing test changed, and every gate is green
except the pre-existing e2e failure in finding 4. Findings 1 and 3 can follow in a small commit; neither
blocks.
