# Audit: lane secrets-store (B5, B6)

Model: Sonnet 5.5 (claude-sonnet-5-5). Branch `fix/secrets-store`: two fix commits and the audit (three before the landing review; see "Fix round" for what followed). Nothing pushed.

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

## Landing review

Reviewer model: Opus 5.5 (claude-opus-5-5). I did not write this lane. I read the diff, TASK.md
(base, Revision 1, Revision 2), red-team B5 and B6, and the critique.

**Verdict: rework.** The new watcher leaves a secret in a rule file for the rest of the session
through two routes Claude can take with Bash, with no hand-crafted hook call (findings 1 and 2).
Both fixes are small. The rest holds: no secret left by any B5 or B6 route, the walker never
touched anything outside `.say-once/`, no regression, all gates green.

### Attacks (real `solution/bin/say-once hook <Event>`, git project, `.env` with a token, a UUID and a 40-hex value, all built at runtime)
39 checks, 34 pass on the branch (8 pass on main). Passed:
- Plain, dot, nested, `rules/.h.json`, `rules/notes.md`, `rules/sub/x.json`, a PEM file, a file
  named after the token: all removed by PostToolUse for Bash, Write, Read and an MCP tool, by Stop
  and by SessionStart. The rule survives; the context line never echoes the token.
- Symlinks to an outside file, to an outside folder, `rules/up -> ../../..`, a symlinked `rules`,
  a symlinked `.say-once` (all three events): links removed, targets byte-identical, `.env` intact.
- Hard links: a hard link to an outside file is unlinked, the outside file keeps its content; a
  rule file hard-linked to an outside file with a token is replaced by `os.replace`, the outside
  file is unchanged.
- `.tmp-*.json`: older than 60 s removed; a top-level one removed at any age; a young one in
  `rules/` kept (as Revision 2 orders), removed at the first pass after 60 s.
- A secret in every field, an extra key named after the token, `source.session_id` = the `.env`
  UUID, `until.branch.tip` = the `.env` hex (also in upper case only): all `[secret]`, `unknown`,
  `null` after one PostToolUse.
- CLI `add` with `CLAUDE_CODE_SESSION_ID` = the `.env` UUID: stored `unknown`.
- A rule added through a symlinked `rules` between two passes: `add` scrubbed it outside, the next
  pass removed the link; nothing under `.say-once/`.
- Committed `.say-once/` with two clean rules, five hook passes: `git status` empty, same inode and
  mtime.
- 12 parallel `say-once add` racing 12 PostToolUse hooks: 13 rules, every exit 0, no temp left.

### Findings
1. **Rework. One rule file over 2 MiB is never re-scanned and starves the watcher.** In `watch`,
   `read += st.st_size` and the cap check run before the first scan, so a file larger than 2 MiB
   caps the pass before anything is read, on every pass. A token in that file, and in every rule
   file sorted after it, stays after PostToolUse and Stop; the context line repeats the cap
   message on every tool call. Remember's SessionStart re-scan clears it next session. Fix: always
   scan at least one file per pass, and remove or placeholder a rule file larger than a sane
   limit.
2. **Rework. Fingerprint evasion.** A same-size in-place edit with the mtime set back
   (`os.utime`) keeps `(size, mtime_ns, inode)` equal, so the token stays all session (the
   executor named this limit). Fix: add `st_ctime_ns` to the stamp; user code cannot set ctime.
3. **Pre-existing, not a regression: `.say-once` as a regular file** holding a token stays
   forever (`watch` returns when it is not a folder; same on main). Cheap to fix in the same
   rework: remove it like any non-rule entry.
4. **Pre-existing, not the walker: remember's SessionStart re-scan writes through a symlinked
   `rules`.** `remember` runs before `store`, so its re-scan reads and rewrites (scrubbed, by
   `os.replace`) rule files in the outside folder before the walker unlinks the link. Same on
   main. Revision 2 says never follow those links; worth fixing by making the re-scan refuse a
   linked `rules` or `.say-once`.
5. **Question for the owner, not counted: the 60 s temp grace** keeps a token Claude writes to
   `rules/.tmp-x.json` until the first pass after 60 s, or the next session if it ends first.
   `add` only ever writes scrubbed text, so a young temp file the scrubber flags could be deleted
   at once without risk to a parallel `add`.
6. **Judgement: deleting a user's README or notes in `.say-once/`** is acceptable for a folder the
   plugin owns, but it is not documented to the person: the skill says only "never edit those
   files", the README says nothing, the context line goes to Claude after the fact, and a clean at
   Stop is silent. Add one line where the person reads it: everything in `.say-once/` that is not
   a rule is deleted.
7. **Judgement on the named conflict (unlink a symlinked `.say-once`):** safe for data, since the
   target is never touched, and Revision 2 is the recorded decision, so it stays. The cost is that
   a person who links `.say-once` on purpose (a shared store) loses the link every session and the
   plugin silently starts a new local store. That trade is the owner's to confirm.
8. Audit accuracy: it says "two commits"; the branch has three (the audit is the third). Its
   counts, timings, py39 result and mutation reproduce.

### For hardening (not reachable by Claude through a normal tool call)
- A swap of `rules` for a link between the walker's `_is_link` check and its `listdir` needs a
  concurrent process timed into the hook.
- Windows junctions are simulated only.

### Mutation (mine, different line from the executor's)
Prediction, written first: in `_pop_system`, `if _is_env_value(system["session_id"], env_values):`
to `if False:` fails exactly `test_add_with_env_uuid_session_stores_unknown` and
`test_add_with_env_uuid_uppercase_form`; the re-scan test stays green because `_take_system`
catches the value first. Result: exactly those two failed, 354 passed. Reverted with
`git checkout`; `git status --short` empty.

### Gates (branch)
- Suite: 356 OK, 14.67 s wall; main in a detached worktree 321 OK, 14.32 s (+0.35 s, limit 1.5 s).
- No-git run: 356 OK, 20 skipped. `tests/run-py39`: 356 OK, 22 skipped.
- `claude plugin validate solution`: passed with warnings.
- `./check`: only the README FAIL; "no secrets" PASS.
- Secret search over the added lines of `git diff main...HEAD` (PEM header, AWS, GitHub, OpenAI,
  Slack, Google key shapes, 40+ base64 runs, password literals): nothing.

### Merged tree
`git merge-tree --write-tree main HEAD` gave tree 6fd77403, no conflict; a throwaway
`git commit-tree` (c9d36752) checked out detached in scratch: 356 OK in 15.10 s, no-git 356 OK
(20 skipped). Worktree removed, no branch created.

## Fix round
Model: Sonnet 5.5. One `fix(store)` commit for items 1 to 5, plus this section. Each new test in
`FixRound` (tests/test_store_redteam.py) was run against the previous `store.py` first: 6 of the 7
failed; the seventh (at least one file per pass) already held for a file under the cap and guards
the new `seen > 1` condition.
- **1.** A rule file over 2 MiB is deleted and reported. Every pass scans at least one file; the
  cap message only appears while unscanned files remain, and each pass makes progress.
- **2.** The stamp is `(size, mtime_ns, inode, ctime_ns)`. A same-size edit with the mtime reset is
  re-scanned.
- **3.** A regular file named `.say-once` is deleted and reported.
- **4.** `Store.rescan()` returns nothing when `.say-once` or `rules` is a link, and never reads or
  writes through it. `remember`'s SessionStart re-scan calls `store.rescan()`, so this covers it
  without touching `remember.py` or the module order.
- **5.** A young `.tmp-*.json` is kept only if it is at most 64 KiB and the scrubber (with `.env`
  values) finds nothing; otherwise deleted at once.
- **8.** The commit count in the header is corrected.
- Gates: suite 363 green, 14.83 s (main was 14.07 s: +0.8 s, under 1.5 s); no-git green (20
  skipped); `run-py39` green (22 skipped); `plugin validate` passes with warnings; `./check` only the
  README FAIL, secrets PASS; no secret shapes in the added diff lines; merged with current main in
  a throwaway detached worktree (removed): 363 green.
- Left as before: findings 6 and 7 (README line, symlinked `.say-once` unlink) are not this lane's.
