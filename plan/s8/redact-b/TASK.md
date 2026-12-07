# S8 lane "redact-b": a path field say-once wrote itself is not re-scrubbed for looking random

Read this file first; it is the only source of truth. Planner: Opus 5.5.

Source: the owner's answer of 2026-12-07: "Redaction part (b): yes, with one guard. A path field skips
the random-name check on a rescan only if it is byte-identical to what say-once itself last wrote,
checked against a digest kept in the per-person data folder, not in the rule file. A field edited by
hand is scrubbed as today, and .env values and known token patterns are always redacted. Test: a
hand-pasted token in a path field is still redacted on rescan."

Background, read in full from the main checkout (read-only): `plan/s8/redact-middle/TASK.md` (all
revisions) and `plan/s8/redact-middle/critique.md`. Part (a), PR #88 on branch `fix/s8-redact-middle`,
keeps a random-looking segment when its path exists inside the project. Part (b) covers a path whose
folder is gone at a rescan (moved, not yet created, on another machine): today it becomes `[secret]`
and the rule stops matching. A rescan runs at every session start (`remember.py`, about lines
541-543) and after say-once's own writes (the watcher, `store.watch`, about store.py:906-938). The
data folder already holds a per-rule fingerprint file (`store._load_fingerprint`,
`_save_fingerprint`); read how it is written and used before choosing where the digest lives.

## Setup
Branch `fix/s8-redact-b`, worktree `.worktrees/redact-b`, **from `origin/fix/s8-redact-middle`** (#88,
not yet merged; once #88 merges with a merge commit, this branch's PR shows only its own commits). No
rebase. Audit `plan/s8/redact-b/audit.md`, committed, model recorded. Owns `store.py`, `secrets.py`
(only an option for the caller to skip the entropy step for a given field; the `.env` and token
passes stay unconditional), `remember.py` only where the rescan calls the scrubber, new test files,
and `docs/secrets.md` and `docs/storage.md` lines that become false. Not README.md, not
`tests/test_s8_redact_paths.py` (#88's). Never `git stash`. Do not push.

## Change
1. When say-once writes a rule (add, update, and a rescan that rewrites a file), it records, in the
   per-person data folder and never in the rule file, a digest (sha256) of each path field's exact
   written bytes, per rule id and field. Path fields: the ones `store._scrub_free_text` treats as
   paths (scope, anchor, until-path, check glob, and any other the code lists; name them in the
   audit).
2. On a rescan, a path field whose bytes hash to the recorded digest for that rule and field skips
   only the random-name (entropy) check. The `.env` value pass and the known token patterns still run
   on it, every time. A field with no recorded digest, a different digest, or an unreadable or
   corrupt digest file is scrubbed exactly as today.
3. The digest store is bounded (entries for rules that no longer exist are dropped when it is
   written) and written atomically with the existing `state.atomic_write`, mode 0600 in a 0700 folder
   as the fingerprint file is.
4. Nothing changes for free-text fields (text, why), for the guard, or for output scrubbing.

Tests, fail-first on #88's branch where they can be:
- the owner's test: a rule written by say-once, then its path field edited by hand to hold a pasted
  token (both a random-looking string and a known shape such as `ghp_` + 36 characters), the folder
  not on disk: after a rescan the token is redacted;
- a rule written by say-once with a random-named path whose folder is gone: after a rescan (a new
  SessionStart through the real hook) the path is kept and the rule still shows and matches;
- a `.env` value in a path field that say-once wrote (the value set in `.env` after the write): still
  redacted on rescan;
- the digest file missing, corrupt, or from another project: everything is scrubbed as today;
- no digest and no path bytes appear in the rule file, and the digest file holds hashes only, never
  the field text.

Mutations, prediction first: skip the digest comparison (always trust); let the skip also bypass the
token pass.

## Gates
The suite, `SAY_ONCE_TEST_NO_GIT=1`, `tests/run-py39`, `./check`, `git merge-tree` against
origin/main and against origin/fix/s8-redact-middle. Report the suite time; the 60 s budget is met
through the parallel runner (lane `test-runner`), so the serial time is recorded, not gated.
Conventional Commits, no attribution, clean tree. Aim for 4 hours.

---

## Revision 1 (author, after `plan/s8/redact-b/critique.md`, verdict rework; this section wins)

Read the critique in full at `/home/raoni/projects/say-once/plan/s8/redact-b/critique.md` (main
checkout, read-only). Apply findings 2 to 12 as written there, with these author decisions (recorded
in `plan/status.md`, "Decided while Paulo was away"):

- **Finding 1, how the CLI reaches the data folder:** `main._append_env_file` already writes
  `export SAY_ONCE_PROJECT=<root>` to `CLAUDE_ENV_FILE` at SessionStart (main.py:149-154), and Claude
  Code runs that file before each later Bash command (docs/storage.md). Add a second line,
  `export SAY_ONCE_DATA=<the hook's data folder>`. The CLI uses `SAY_ONCE_DATA` only when
  `SAY_ONCE_PROJECT` equals its own `project_root()` exactly and the folder's last component equals
  the hook's digest of that root (the same `hashlib` line as `build_ctx`); otherwise it has no data
  folder and records nothing (a full scrub later, as today). Only the CLI's `add` and `update` record
  digests; reading `SAY_ONCE_DATA` never makes anything trusted on its own. Tests add rules through the
  real `say-once add` with both variables set as the hook would set them, and once with a wrong pair
  (nothing recorded). Update the `CLAUDE_ENV_FILE` row of `docs/storage.md` and add a row for the
  digest file.
- **Finding 7:** this lane owns
  `test_a_folder_gone_at_a_rescan_is_still_redacted_OPEN_OWNER_QUESTION` in
  `tests/test_s8_redact_paths.py`: move it to this lane's new test file, renamed, with the new
  expectation (the path is kept when its digest matches), a comment citing the owner's answer of
  2026-12-07, and a twin case where the digest does not match (still redacted). Nothing else in that
  file changes.
- **Finding 11, the base:** the author has merged `origin/main` into this branch before dispatch (a
  merge commit, no rebase), so `docs/` exists. Own `docs/secrets.md` and `docs/storage.md` lines that
  this lane makes false; not README.md.
- **Finding 6:** the header's scope is what finding 6 says: a folder that existed when say-once
  wrote the rule and was moved or deleted later, on the same machine and data folder.
- **Finding 12, the visible result:** as the critique words it, in a scratch project, recorded in the
  audit.
- Owns, replacing the Setup list: `store.py`, `secrets.py` (the `_kept_path` trust only, finding 5),
  `remember.py` and `expire.py` only where they pass the data folder or call update, `main.py`
  (`_append_env_file` and `build_ctx` only), `common.py` only to pass `data_dir` to `Store`, `state.py`
  (the `prune` docstring and its never-match list only), the one moved test, new test files, and the
  two docs files. Not README.md.
- Aim for 7 hours; write a halfway note in the audit.

---

## Revision 2: the fix round (author, after the landing review in the audit; this section wins)

Read `plan/s8/redact-b/audit.md`, "## Landing review", and fix findings 1 to 4 as the review words
them:
1. The CLI uses `SAY_ONCE_DATA` only if the folder already exists, is a real directory (not a
   symlink), is owned by the current user and has no group or other permission bits, and the digest
   file in it is a regular file owned by the user with no group or other bits. The CLI never creates
   the folder. On Windows, where ownership and modes cannot be checked this way, the CLI uses no data
   folder (nothing trusted; a full scrub, as today). Tests: the reviewer's forged folder (wrong mode,
   symlink, missing) gives no trust.
2. A Store-level laundering test that fails when `(field, value) not in before` is removed from
   `Store.update`; show it failing under that mutation, then revert.
3. `addCleanup` (or try/finally) for the folder in the owner's pasted-token test.
4. The trailing whitespace at common.py:84.
Update #88's file header line that still says "open question" only if this lane owns that line;
otherwise leave it and say so. One fix round: commit, clean tree, gates as before.
