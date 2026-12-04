# Audit: lane secrets-store (B5, B6)

Model: Sonnet 5.5 (claude-sonnet-5-5). Branch `fix/secrets-store`, two commits, nothing pushed.

## Done
- **B6.** `source.session_id` and `until.branch.tip` equal to a `.env` value (any letter case) become
  `unknown` and `null`, on write and on re-scan, and count as an `.env value` hit.
- **B5 and the `python3 -c` gap.** New hook functions in `store.py` (`on_SessionStart`,
  `on_PostToolUse` for any tool, `on_Stop`); `store` is last in `main.MODULES`.
  - Deleted without reading: every entry under `.say-once/` that is not `rules/<id>.json`,
    dot files, folders, a user's README, uppercase names. Links are unlinked, never followed.
  - A symlinked `.say-once` or `rules` is unlinked and reported; the walk stops there.
  - Temp pattern: `^\.tmp-.*\.json$` (what `mkstemp` makes). Younger than 60 s stays; older goes.
  - Windows: reparse points count as links; `os.rmdir` is the fallback when `os.unlink` fails.
  - Rule files go through the existing re-scan (refactored into `_rescan_file`, same behaviour),
    only when `(size, mtime_ns, inode)` changed since the last pass; fingerprint in
    `<plugin data>/storewatch.json`; with no data dir every pass is full. A clean rule is never
    rewritten (tested by inode and mtime).
  - Limits: 500 rule files and 2 MiB per pass, then one line says it stopped. Deleting is uncapped.
  - Context line as specified, plus up to 10 paths (scrubbed, 80 chars each), plus separate lines
    for a removed top link, failures and the cap.

## Stored fields and how each is scrubbed (write and re-scan)
- Free text, full scrub with entropy: `text`, `why`, `said_by_name`, `source.quote` (capped 200),
  `scope.*`, `fails`, `anchors`, `until.path_exists/path_absent/text`, `until.branch.name`,
  `check.tool/prefix/glob`, `status_reason`. Then the whole serialized record again.
- Checked against `.env` values (new): `source.session_id`, `until.branch.tip`.
- Format-bound only (regex or enum, cannot hold a secret unless it equals a `.env` value by
  chance): `id`, `said_at`, `said_by`, `mode`, `strikes`, `status`, `supersedes`,
  `superseded_by`, `until.date`. I did not extend the env check to these; low value, and `id`
  is the file name.
- On re-scan, unknown keys are scrubbed and removed.
- No other unscrubbed field found.

## Boundary and conflicts
- **Conflict, named:** Revision 2 item 2 says unlink a symlinked `.say-once` and report it. The
  critique (finding 16) said to leave the link to the person. I followed Revision 2.
- `main.py` needed only the `MODULES` edit. `failures.py` untouched (Revision 1).
- Existing tests adjusted: none. The pinned `MODULES[:3]` checks in `test_store_state.py`,
  `test_dispatcher.py` and `test_hooks.py` still hold, since `store` is appended.

## Limits left (findings)
- `Store._write` still writes through a symlinked `.say-once/rules` between two passes; the
  walker removes the link at the next pass. Not built (outside the task).
- The fingerprint trusts `(size, mtime_ns, inode)`: a script that edits a rule in place, keeps the
  size and resets the mtime is not seen until the file changes again or the data dir is cleared.
- A temp-named file can hold a secret for up to 60 s; Stop and the next call remove it.
- `Stop` has no way to show a context line, so a clean at Stop is silent.
- `SessionStart` leaves rule files to `remember`'s own re-scan and does not write the fingerprint,
  so the first PostToolUse re-checks every rule once.

## Evidence
- `tests/test_store_redteam.py`: 35 tests, one per attack (non-rule file by any tool, hidden file,
  symlink to store, symlinks and hard links to outside files, symlinked `.say-once` and `rules`,
  young and old temp files, clean rule untouched, fingerprint, caps, SessionStart, Stop, Windows
  fallbacks, real hook process, B6 on add and re-scan). Seen failing before the fix (the hook
  functions and the module did not exist; B6 tests failed 5 of 6).
- Mutation, predicted first: dropping the `not _is_link` guard on the `rules` entry should fail
  exactly `test_symlinked_rules_is_unlinked_not_walked`. Result: exactly that one failed. Reverted
  (`git checkout`; tree clean). Second check: removing `store` from `MODULES` failed the 3 hook and
  order tests only.
- Fast suite: 321 before, 356 now; 14.07 s before, 14.60 s after (+0.5 s, limit 1.5 s). No-git run
  green (20 skipped). `tests/run-py39` green on 3.9 (22 skipped). `claude plugin validate solution`
  passes with warnings. `./check`: only the README FAIL; secret scan PASS. Secret search over
  `git diff main...HEAD`: nothing.
- Hook time, project with 200 rule files, whole `PostToolUse` process: 110 ms on the first
  (full) pass, 76-81 ms after.
- Merged tree (branch + main at 56e0151, throwaway detached worktree, removed): 356 tests green.
- Not verified: Windows junction behaviour (only simulated), a live Claude session.
