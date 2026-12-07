# Audit: S8 lane redact-b (executor model: Sonnet 5.5, claude-sonnet-5-5)

Base: origin/fix/s8-redact-middle (#88) plus the author's merge of origin/main. Task read with
Revision 1 and `critique.md` findings 1 to 14. Nothing pushed.

Scope covered: a folder that existed when say-once wrote the rule and was moved or deleted later,
on the same machine and data folder. Not covered (finding 6): a path that did not exist when the
rule was added (it was redacted at the write, so its bytes already say `[secret]`), and a
teammate's machine (it has another data folder, so no digest).

## Built
- `store.py`: `rulepaths.json` in the data folder holds, per rule id, sha256 of
  `root \0 id \0 field \0 value` (decoded string) for each path value say-once was given to write.
  Path fields named: `scope.paths`, `anchors`, `until.path_exists`, `until.path_absent`,
  `check.glob` (not commands, `fails`, `check.prefix`). `Store(..., data_dir=None)`: None means
  nothing is trusted or recorded, as before. Written with `state.atomic_write` (0600), folder made
  0700; entries of rules without a file are dropped on every write; an unreadable, corrupt or
  mis-shaped file reads as empty. The trust is checked at the three scrub points: `_scrub_strings`
  (positional, by key path), `scrub_record`'s `_scrub_free_text`, and the `_write(rule)` of a
  rescan; and on `update`, which goes through `_write`.
- Recording (finding 2): `add` records every written path value; `update` records only values it
  brought in (a changed field, value not already in the file); a rescan rewrite and carried-over
  values keep a digest only if they already matched.
- `secrets.py`: `trusting()` context manager, read only in `_kept_path`, after `_env_collides`. So
  only the random-name step is skipped; the `.env` pass, token patterns, password pass, assignment,
  prose and flag passes run as before. A bare random token without `/` is not path-shaped, so it is
  still redacted (tested). No project root known: still redacted.
- `main.py`: `_append_env_file` also writes `export SAY_ONCE_DATA=<data folder>`; `Ctx.paths_dir`
  is the data folder in a hook and, in the command, `SAY_ONCE_DATA` only when `SAY_ONCE_PROJECT`
  equals the root exactly, the value is absolute, and its last part is the hook's digest of the
  root; otherwise None. It is a separate field so the command's `data_dir` stays None and nothing
  else in the command starts keeping state. `common.store` passes it; `store.watch` passes
  `data_dir`. `state.prune` docstring names `rulepaths.json` (its never-match list is by pattern,
  so the file is never matched).
- Docs: `docs/storage.md` (CLAUDE_ENV_FILE row, digest file row and paragraph, "command keeps no
  state" line), `docs/secrets.md` (one bullet).

## Conflicts and notes
- The `CLAUDE_ENV_FILE` assertion in `tests/test_hooks.py` (`test_env_file_appended`) now expects
  the second line. That is the one existing assertion changed, because the task adds the line; it is
  an exact-content check of the very file this lane extends.
- The moved test (finding 7) is `test_a_folder_gone_at_a_rescan_is_kept_when_say_once_wrote_the_path`
  in `tests/test_s8_redact_b.py`, citing the owner's answer of 2026-12-07, with its twin
  (`..._the_digest_does_not_match_is_redacted`). It is deleted from `tests/test_s8_redact_paths.py`;
  nothing else there changed. The header docstring of that file still says "open question": it is
  #88's file and outside this lane.
- Concurrent writers can lose a digest entry (read, modify, write with no lock); a lost entry fails
  safe: the next scrub is a full one.
- The whole-record pass in `scrub_record` runs with `use_entropy=False` and outside `trusting()`,
  so the token and `.env` passes cover a field twice; a mutation of the token pass inside the skip
  therefore does not fail at the Store level, only at the scrubber (see mutation 2).
- Only the CLI's `add`/`update` and hook updates record; the CLI records nothing when the pair is
  wrong (tested).

## Mutations (prediction written before running)
1. `_is_trusted` always True (skip the comparison). Predicted to fail: the hand-pasted random
   token, the every-field paste, the twin, no digest file, corrupt digest file, other project, both
   laundering tests. Stay green: Unit tests (token, env, bare token, no root), the kept-path tests.
   Result: all of those failed, plus the four wrong-pair cases (a hook always has a data folder, so
   "always trust" trusts there too: my prediction missed that, not a coupling) and the second
   (known shape) subtest of the pasted-token test, which errored; I did not investigate why.
   Reverted.
2. Token pass skipped while `trusting()`. Predicted to fail only the scrubber-level test
   `test_trusting_skips_only_the_random_name_step`. First run: it stayed green because the Store's
   whole-record pass covers the token. Added that scrubber-level test; now it alone fails (27 tests,
   1 failure). Reverted.
3. Digest recorded for every path value on any write (item 2's laundering). Predicted to fail only
   the two laundering tests. Result: those two plus three of the four wrong-pair cases, since hook
   updates then record digests in the hook's data folder even when the command had none. Reverted.
All reverted; `git status` clean after each (checked).

## Gates
- Suite, `SAY_ONCE_TEST_NO_GIT=1`: 1227 tests OK (skipped 97 earlier run, 1226 before the added
  scrubber test). Serial time about 61 s on a busy machine (budget 60 s is the parallel runner's).
- Suite with git: 1227 OK, 2 skipped, 70 s serial.
- `tests/run-py39` (docker python:3.9): 1227 OK, 119 s.
- `./check`: all PASS.
- `git merge-tree --write-tree` against origin/main and against origin/fix/s8-redact-middle: both
  clean (exit 0, a tree id, no conflict lines).

## Visible result (C-76), seen in a scratch project, then removed
`say-once add --path cache/<random>/**` with SAY_ONCE_PROJECT and SAY_ONCE_DATA set: rule file holds
`cache/k8f3...r4/**`; `rulepaths.json` (mode 0600) is `{"rules": {"<id>": ["<64 hex>"]}}` and no
path text. After `mv cache/<random> cache/moved` and a real SessionStart hook: the stored path is
unchanged. After hand-editing the path to another random string and another SessionStart: it reads
`cache/[secret]/**`. Not a screenshot; terminal output seen by the executor only.

## Halfway note
Design settled early (positional trust at three scrub points, `given` predicate on `_write`);
the main surprise was that a rule goes stale only when git shows the file left the default branch,
so the stale/come-back test needs a repository (`GitFlow`, skipped under NO_GIT).

## Only the owner can confirm
That keeping `SAY_ONCE_DATA` in the env file is acceptable (a model-controlled Bash can set it, but
reading it trusts nothing: only a value the command is handed to write is recorded, and a hook
rescan of a hand edit never records).

## Landing review

Reviewer: an independent context that did not write the slice, model Opus 5.5 (claude-opus-5-5),
2026-12-07. Read TASK.md (Revision 1 wins), critique.md, this audit, and `git diff a255879..HEAD`.

### Mutations: predictions, written before each mutation was made
R1. `Store._digest` hashes `rule_id \0 field \0 value` without the project root (drop `self.root`).
    Predicted to fail: `test_a_digest_file_from_another_project_trusts_nothing` only. Predicted
    green: every other test in `tests/test_s8_redact_b.py` (they plant and compare with the same
    `_digest`, and `test_a_digest_of_another_field_or_rule_or_value_does_not_match` never varies
    the root).
R2. `Store.update`'s `given` drops `(field, value) not in before` (a carried-over path value under
    a changed top key counts as given). Predicted to fail: nothing, because no test (and, as far as
    the callers read, no product caller) passes a path value read from the file back under a
    changed top key; if so, the clause is unguarded by any test.

### Mutation results (each reverted; `git diff --stat -- solution` empty and `git status --short`
showing only this audit afterwards)
R1. As predicted: `test_s8_redact_b.py` 27 tests, 1 failure, exactly
    `test_a_digest_file_from_another_project_trusts_nothing`.
R2. As predicted, nothing failed: the redact test files (56 tests) and the whole suite (1227 OK)
    stayed green. The guard is unguarded by tests (finding 2).

### Gates re-run by the reviewer
- Suite: 1227 OK, 2 skipped, 72.8 s serial. `SAY_ONCE_TEST_NO_GIT=1`: 1227 OK, 97 skipped, 69.0 s.
  Not re-run: `tests/run-py39`, `./check`, merge-tree (the executor's claims, not checked here).
- Secret search of the diff: no credential. The test tokens are built at run time (`gh_token()`,
  `"AKIA" + ...`).
- The one changed existing assertion (`tests/test_hooks.py`, `test_env_file_appended`) is still a
  whole-file `assertEqual`, now with the second line added. That is stricter than before, not looser.

### Visible result (C-33), seen by the reviewer in a scratch project, then removed
Scratch git project, real `bin/say-once`, the hooks run with a plugin data folder of their own.
SessionStart wrote both `SAY_ONCE_PROJECT` and `SAY_ONCE_DATA` to the env file. `say-once add
--path cache/<random>/** --anchor cache/<random>/notes.txt`, run with that pair, stored the paths
and the derived `check.glob` as written. `rulepaths.json` held three 64-hex hashes and no path text,
mode 0600 in a 0700 folder. After `mv cache/<random> cache/moved` and a real SessionStart, the rule
file still held all three paths. The stale notice printed `cache/[secret]/notes.txt` because output
scrubbing did not change (item 4): the stored path is kept, but the path shown in that message is
redacted.

### Verdict: fix round

### Findings
1. **A forged `SAY_ONCE_DATA` makes the command trust a hand edit (security, small blast radius).**
   Steps: hand-edit a rule's anchor to `cache/<random>/x`, with no such folder. Plant
   `rulepaths.json` holding sha256(root \0 id \0 "anchors" \0 value) in `/any/where/<hash of
   root>/`, mode 0644. Run `say-once why <id> r` with `SAY_ONCE_DATA` set to that folder. The
   random anchor stays in the rule file. The same command with no `SAY_ONCE_DATA` redacts it to
   `cache/[secret]/x`. The next hook rescan (the PostToolUse watcher) redacted it, because the real
   data folder has no such digest. So the value survives only until that rescan, but Revision 1's
   "reading SAY_ONCE_DATA never makes anything trusted on its own" does not hold: a folder that
   only has the right name is enough. The command also runs `os.makedirs` on that folder, so it
   creates folders wherever it is pointed.
   Fix wanted: in `_cli_data_dir`, or where the store reads digests for the command, use the folder
   only if it already exists and is a real directory, not a link, owned by the current user, with
   no group or other permission bits. Read `rulepaths.json` only if it is a regular file owned by
   the user, with no group or other bits. Never create the folder from the command. Add a test with
   a planted digest in a lookalike folder (same final name, wrong mode or owner): the hand edit is
   redacted by the command itself. Record in the audit the limit that is left: a process running as
   the same user can still forge.
2. **`Store.update`'s carried-over guard has no test.** Mutation R2 removed
   `(field, value) not in before` and all 1227 tests stayed green. No product caller passes a
   carried-over path value under a changed top key today, so the clause is defensive, but it is the
   laundering guard of critique finding 2. Fix wanted: a Store-level test. Hand-edit `scope.paths`
   to a random path whose folder exists, call `update(rid, {"scope": <same scope, keywords
   changed>})`, remove the folder and rescan. The path must be redacted. Confirm that this test
   fails under R2.
3. **One failure in the owner's pasted-token test cascades into the next subtest.** In
   `test_a_hand_pasted_token_in_a_path_field_is_redacted_on_rescan`, the folder is renamed back only
   when the assertions pass. The audit's unexplained error under mutation 1 is most likely this: the
   second subtest's `move_away` finds no folder. Fix wanted: restore the folder with `addCleanup`
   or a `try/finally`, or give each subtest its own folder, so each subtest fails on its own claim.
4. **Nit: `common.py:84` has trailing whitespace and a misaligned continuation line.**
   `git diff --check` flags it. Fix wanted: remove the trailing space and align the continuation.

## Fix round

Changes (findings 1 to 4):
1. `_cli_data_dir` (main.py) now trusts `SAY_ONCE_DATA` only if the folder exists, is a real directory
   (not a link), is owned by the current user and has no group/other bits; `rulepaths.json`, if
   present, must be a regular file with the same owner and mode rule. On Windows it returns no
   folder. The command never creates the folder (a missing one gives no trust and nothing is
   written). Limit left: a process running as the same user can still forge a folder that passes.
   New tests: wrong folder mode, wrong digest-file mode, symlinked folder, missing folder (not created).
   Test setUp now creates the data folder 0700, as the hook does.
2. New Flow test for a Store-level update with a changed `scope` and a carried-over hand-edited path.
3. `addCleanup(self.move_back)` in the owner's pasted-token test.
4. Trailing whitespace and continuation alignment at common.py:84.
The `open question` header line of #88: not in this lane's files; left as it is.

Mutation (prediction first: exactly the named test fails, all else green):
- Replace `(field, value) not in before` with `True` in Store.update: the new Store-level test failed,
  1 failure of 32. Reverted.
- Drop the folder mode check in `_cli_data_dir`: only the wrong-mode forged-folder test failed. Reverted.
Gates: redact-b tests 32 OK; full suite 1232 OK, 2 skipped; ./check All good; git diff --check clean.
Not run: tests/run-py39.

## Re-review

Reviewer: an independent context that wrote neither the slice nor the fix, model Opus 5.5
(claude-opus-5-5), 2026-12-07. Read TASK.md Revision 2, the landing review, the fix round, and
`git diff a09df26..HEAD` (c77f734).

### Findings 1 to 4
1. Fixed. `_cli_data_dir` returns no folder on Windows (`os.name == "nt"` or no `getuid`), and
   otherwise only for an existing folder that `lstat` shows as a directory owned by the user with
   no group/other bits, and whose `rulepaths.json` (if present) `lstat` shows as a regular file
   with the same owner and mode rule. A missing folder makes `lstat` fail, so the store's
   `os.makedirs` in `_record_digests` is never reached from the command.
   Possible bypasses checked:
   - A symlink as the last part is refused, and so is `rulepaths.json` as a symlink, because both
     use `lstat`.
   - A symlink in a parent directory resolves to the real folder, whose owner and mode are then
     checked. Another user can only reach one of their own folders that way, and the owner check
     refuses it.
   - Race between the check and the read: the store reads `rulepaths.json` after the check.
     Swapping the folder in between needs write access to its parent. Another user has that only
     if the user's own `SAY_ONCE_DATA` points into a folder that user controls, and a same-user
     process can forge a folder anyway (the recorded limit). Not a finding.
   The limit is unchanged and recorded in the docstring and the audit: a process running as the
   user, which includes the agent, can still make a 0700 lookalike that passes.
2. Fixed. I reran the R2 mutation (`(field, value) not in before` replaced with `True`): exactly
   the new Store-level test failed, 1 of 61 in the redact test files. Reverted.
3. Fixed. `addCleanup(self.move_back)` is registered right after `move_away`, and `move_back` does
   nothing when the folder is already back.
4. Fixed. `git diff --check a09df26..HEAD` is clean.

### My own mutation (a different line from the executor's; prediction written first)
- Changed `os.lstat(data)` to `os.stat(data)` in `_cli_data_dir`. Predicted: only
  `test_a_forged_data_folder_that_is_a_symlink_gives_no_trust` fails. Result: as predicted, 1
  failure of 61. Reverted. `git status --short` is clean afterwards.

### Weakened tests, and changes outside the findings
No existing assertion was removed or loosened. The old manual rename back became `move_back()`.
`setUp` now makes the data folder 0700 before the command runs, as the hook does, so the existing
tests keep exercising the trusted path. Nothing outside the four findings changed besides the
docstring and the audit.

### Nit (not blocking)
In `test_a_missing_data_folder_gives_no_trust_and_is_not_created`, the variable `missing`
(`<tmp>/nowhere/<digest>`) is never passed to the command, so
`assertFalse(os.path.exists(missing))` cannot fail. The test still has teeth through
`assertFalse(os.path.exists(self.dd))` after `rmtree`.

### Gates I re-ran
- Redact test files: 61 OK.
- Full suite: 1232 OK, 2 skipped.
- `SAY_ONCE_TEST_NO_GIT=1`: 1232 OK, 97 skipped.
- `tests/run-py39` (docker, Python 3.9): 1232 OK, 102 skipped.

Not checked by me: Windows itself. That branch was read, not run.

### Verdict: land
