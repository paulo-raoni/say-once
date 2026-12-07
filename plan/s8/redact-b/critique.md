# Critique of plan/s8/redact-b/TASK.md

Critic: a fresh context that did not write the task, model Opus 5.5 (claude-opus-5-5),
2026-12-07 02:46 UTC. Main at eb8e8b4; code read on `fix/s8-redact-middle` at b5a45f8 in
`.worktrees/redact-middle` (read-only, left clean). Read: the task, `plan/s8/redact-middle/TASK.md`
(all revisions) and its `critique.md`, `store.py`, `secrets.py` (`scrub`, `_scrub_once`, the #88
path exception, `_scrub_password_tokens`), `remember.py` (SessionStart), `expire.py` (anchor and
update callers), `main.py` (`build_ctx`, `run_cli`), `state.py` (`atomic_write`, `prune`),
`common.py`, `bin/say-once`, `tests/support.py`, `tests/test_s8_redact_paths.py`. Nothing was run
and nothing was changed except this file.

## Verdict: rework

The guard the owner set can be built, but as written the lane would ship a feature that never fires
in the real flow (finding 1), would launder hand edits through rescan writes (finding 2), and would
miss the update path the main case goes through (finding 3). Each needs a design decision in the
task before an executor starts.

## Findings

1. **The CLI that writes rules has no data folder, so no digest is ever recorded for a real rule
   (blocking).** `main.build_ctx` sets `data_dir` only when `hook` is true and
   `CLAUDE_PLUGIN_DATA` is set (main.py:60-66); `run_cli` calls `build_ctx(False)` (main.py:225).
   Rules are added by `say-once add` from Claude's Bash (SKILL.md, `remember.cmd_add`), and the
   wrapper says Bash has no plugin variables (bin/say-once:3). The test harness mirrors that:
   `support.cli` passes no `CLAUDE_PLUGIN_DATA` (tests/support.py:105-108). So "when say-once
   writes a rule (add, ...) it records a digest" cannot happen on the path that matters, and #88's
   pin `test_a_folder_gone_at_a_rescan_is_still_redacted_OPEN_OWNER_QUESTION` (CLI add, folder
   moved, SessionStart) would stay green with the lane "done". The README storage table also names
   the hooks as the only writer of the data folder.
   Change wanted: the task chooses how the CLI's own writes get a digest, and says it: for example
   (i) the CLI derives the same per-project data folder (needs a verified source for
   `CLAUDE_PLUGIN_DATA` in Bash, such as a SessionStart hook writing it through `CLAUDE_ENV_FILE`;
   unverified here, check it before relying on it), with the root computed exactly as the hook
   computes it (`project_root`, same bytes, or the digests land in another folder); or (ii) another
   mechanism the planner can show does not trust a hand edit. "The next hook adopts a new rule file
   after a full scrub" is not acceptable: it trusts bytes say-once did not write (finding 2). If no
   mechanism fits the guard, this is an owner question, not an executor choice. The hook-level
   tests must add the rule through the real `say-once add`, never `Store.add` with a data folder.

2. **A rescan rewrite, and an update, must not record digests for bytes read from disk (blocking;
   the laundering the caller flagged).** Change item 1 records digests on "a rescan that rewrites a
   file". `_rescan_file` rewrites the whole record when any field had a hit (store.py:666-668), so
   a hand-edited path field that merely passed the full scrub would get a digest. It can pass
   because #88 keeps a random segment whose folder exists, or because a hash is a real commit
   (`_is_commit`): both are true only at that moment. Once digested, the field is trusted after the
   folder is removed: a hand-pasted random token, laundered by one `mkdir` and one unrelated hit in
   `text`, kept forever. The same holds for `Store.update`, which reads the file as it is on disk
   (`get`, store.py:478-484) and writes every field, including untouched path fields a hand edit
   changed.
   Change wanted: a digest is recorded only for a path value that say-once was given to write
   (`add`, and the path fields named in `update`'s `changes`), after the full scrub. Every other
   write (a rescan rewrite, an update that carries a field over) keeps the digest of a value that
   matched and records nothing new. Add a test: hand-edit a random path into a digested rule while
   its folder exists, put a token in `text` so the rescan rewrites the file, remove the folder,
   rescan again: the path is redacted. Add it as a mutation: "let a rescan rewrite record digests
   for every path field it writes", predicted to fail only that test.

3. **The update path, not only the rescan, must honour the digest (blocking).** The main case is an
   anchor whose folder is gone. At SessionStart, remember's rescan runs first (remember.py:541-543),
   then expire finds the anchor missing and calls `store.update(... "stale" ...)`
   (expire.py:779-782). `update` goes through `_write` and `scrub_record`, whose `_scrub_free_text`
   runs the entropy step on every field (store.py:219-246, 429-437). If only the rescan skips, the
   stale update redacts the anchor in the same hook and the rule can never reactivate
   (expire.py:765). Other updates from hooks: enforce.py:850 and 1000 (strikes), expire.py:628, 632,
   1137. Change wanted: item 2 reads "on every scrub of an existing rule (rescan and update), a path
   value whose digest matches skips the random-name step". The anchor test runs SessionStart (stale),
   one PostToolUse (the watcher rescans the file say-once just rewrote, store.py:916-927), a second
   SessionStart, then puts the folder back and sees the rule reactivate with its anchor intact.

4. **"The ones `_scrub_free_text` treats as paths" is not a list: that function has no notion of
   path fields.** It scrubs every field the same way (store.py:219-246). On a rescan, strings are
   first scrubbed by `_scrub_strings`, which walks the record blind to field names
   (store.py:590-601), then again by `scrub_record`, then a third time by `_write(rule)`
   (store.py:666-667). Change wanted: name the fields: `scope.paths`, `anchors`,
   `until.path_exists`, `until.path_absent`, `check.glob`. Not `scope.commands`, `fails` or
   `check.prefix`: they are commands, not paths, and the owner said "path field"; widening that is
   the owner's call. Name the three scrub points that must all skip for a trusted value. Compute the
   trusted (field, value) set once per record from the parsed file at those exact positions, and
   pass it down.

5. **`use_entropy=False` skips more than the random-name check.** In `_scrub_once` the flag gates
   both the entropy run pass and `_scrub_password_tokens` ("password-like string",
   secrets.py:1041-1054). The owner said skip only the random-name check. Change wanted: the
   secrets.py option skips only the `_ENTROPIC` step; the password pass, the `.env` pass, the token
   patterns, the assignment, prose and flag passes and the nested pass all still run. Better still,
   implement it where #88 already decides: a trusted value counts as "exists" in `_kept_path`, so
   `_env_collides` and the judging of text left of `=` keep running. Then say in the audit what a
   bare random token without `/` does (#88 keeps only path-shaped runs), and test it. Keep secrets.py
   in Owns for this option only.

6. **The header promises cases (b) cannot cover.** "Moved, not yet created, on another machine":
   a path that did not exist when `add` ran is redacted at add (#88 needs it to exist), so its
   written bytes already hold `[secret]`. Another machine has another data folder, so no digest:
   a teammate's rule with a random folder they do not have is still redacted on their side, and the
   redacted file may be committed. Change wanted: the header says (b) covers a folder that existed
   when say-once wrote the rule and was moved or deleted later, on the same machine and data
   folder. The audit names the other two as not covered.

7. **#88's pin test is exactly what this lane changes, and it is out of the lane's bounds.**
   `test_a_folder_gone_at_a_rescan_is_still_redacted_OPEN_OWNER_QUESTION`
   (tests/test_s8_redact_paths.py:245-255) asserts that the path becomes `cache/[secret]/**`. Once
   finding 1 is fixed it must fail; the task forbids touching that file. Change wanted: the task
   owns that one test. It is replaced by the owner's answer, cited, rather than loosened (C-67: the
   behaviour changed by an owner decision, not to make a change pass). Or the test moves to this
   lane's new file with the new expectation and is deleted from #88's. Say which.

8. **Digests bound to the rule id only can be reused across clones; the "another project" test is
   vacuous.** The data folder is per project path (main.py:64-65), so a copied digest file only
   matters when the same rule ids exist: a clone or a fork at another path. Then the same bytes
   would match. Change wanted: hash `project root \0 rule id \0 field \0 value` (UTF-8, the decoded
   JSON string, not the file bytes, so JSON escapes do not matter), or store the root in the file
   and ignore a file whose root differs. The test copies the same rule file into two roots and the
   digest file between their data folders, and expects a full scrub.

9. **The mutation "let the skip also bypass the token pass" cannot fail on the tests listed.** The
   owner's `ghp_` test edits the field by hand, so its digest never matches and the skip never
   applies, mutated or not. Change wanted: add a test where the digest matches a value holding a
   known token shape, as when a pattern is added after the write: plant the digest, or write with
   `_TOKENS` patched. Predict that test, and only it, fails under mutation 2. Do the same for `.env`
   (the listed test already does). Mutation 1 ("always trust") is predicted to fail the owner's
   random-token test, the missing, corrupt and other-project tests, and the laundering test of
   finding 2.

10. **Where the digests live: a file of their own, not storewatch.json.** `_save_fingerprint`
    rewrites `storewatch.json` from the watcher's dict alone (`{"rules": rules}`, store.py:791-799),
    so anything else stored there is lost at the next pass. The claims about it are true: it is
    written with `state.atomic_write` (temp file from `mkstemp`, mode 0600) after
    `os.makedirs(data_dir, mode=0o700)`. The 0700 applies only when the folder is created.
    `state.prune` leaves unknown names alone (state.py:185-228). Change wanted: name the file (for
    example `rulepaths.json`), choose a name `prune` never matches, and add it to `prune`'s
    "never" docstring. Thread `data_dir` into `Store`: an optional argument, None by default (no
    digest: exactly today), passed by `common.store(ctx)` and `watch`. Say in the audit that
    concurrent writers can lose an entry, and that a lost entry fails safe (a full scrub).

11. **The docs the lane owns do not exist on its base branch.** `docs/secrets.md` and
    `docs/storage.md` are on main (from #89), not on `fix/s8-redact-middle`, which still carries the
    old README. Branched from #88 with no rebase, the lane can only add them fresh, which collides
    with main (add/add) and fails the merge-tree gate. Change wanted: move the docs lines to a
    follow-up after #88 and this lane merge, or name the base as a merge of #88 and main. The README
    line "data folder: written by the hooks" becomes false if the CLI writes the digest (finding 1).

12. **No visible result (C-76).** Change wanted: name one, for example the stored rule JSON and
    the SessionStart context for a CLI-added scoped rule in a random folder. Show it before and after
    the folder is removed, plus the digest file showing hashes only, in a scratch project, with the
    audit recording where it was seen.

13. **Claims checked and true.** remember's rescan at remember.py:541-543 on every SessionStart; the
    watcher's rescan at store.py:906-938 on PostToolUse and Stop only (SessionStart passes
    `rescan_rules=False`, store.py:980-985); the fingerprint helpers at store.py:774-799; the
    whole-JSON second pass without entropy (store.py:300); `.env` and token passes before entropy
    (secrets.py:976-981). Line numbers in the task are right to within a line or two.

14. **Scope.** Nothing beyond the exit is asked, apart from the bounding (fine) and the docs
    (finding 11). With findings 1-3 the estimate of 4 hours is low: the CLI mechanism, the three
    scrub points and the update path are each real work. Expect 6-8 hours, or split off the CLI
    mechanism if it needs an owner answer.
