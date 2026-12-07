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
