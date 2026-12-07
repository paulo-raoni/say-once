# Audit: S8 lane redact-middle, part (a) only

Executor: Sonnet 5.5. Branch `fix/s8-redact-middle`. Task: TASK.md with Revision 1 (part (b) not built).

## Halfway note
Reached at about the 2 hour mark: the exception worked end to end in a scratch project (stored rule
JSON whole, scoped rule shown on a Read) and the unit tests were red-then-green; left was the hook
tests, mutations and gates, all done below.

## Change
`solution/lib/say_once/secrets.py` only (plus new `tests/test_s8_redact_paths.py`). In the entropy
step, a segment that looks random is kept when the path made of the text before it in the same
token plus the run's segments up to it exists inside the project root. Covers a middle segment and
a random folder directly at the root (`<random>/**`, critique finding 2: the whole-run branch).
- Only paths inside the root are stat-ed (relative, or absolute under the root); `~`, other absolute
  paths, globs and `..` leaving the root are never stat-ed. Cap `_STAT_MAX = 16` lstat calls per
  hook, answers cached in `_GIT["stat_cache"]`, both reset by `set_project_root`. No root: redacted.
- Skipped when `_env_collides(segment, root)` (critique finding 4). `.env` values and token shapes
  run earlier and are untouched.
- Ordinary text never stats: only an already-entropic segment asks.
- `_rescan_file` and `store.py` are not touched (finding 12): rescans go through `secrets.scrub`.

## Tests (tests/test_s8_redact_paths.py, 25 tests, 2.5 s)
Fail-first on main (original secrets.py in a scratch copy): 22 of 25 fail or error (all the
"kept" and hook cases); the 3 must-still-redact CLI tests and the unit must-still-redact tests
pass on main as they should.
Must-still-redact: a real-looking token as a missing folder; a `.env` value as an existing folder;
part of a `.env` value as an existing folder, through scrub and `guard.judge_text`; a `ghp_` token
shape as an existing folder; the same three through the CLI `add`.
Hook-level: scoped rule stored whole and shown on a Read (and after a SessionStart rescan); the
same with the random folder at the root; forbid check listed by `say-once check`; until-path-absent
does not end while the file exists; until-path-exists ends when the file appears; anchor goes stale
on a git rename (git-only). One test pins today's behaviour for a folder gone at a rescan
(still `[secret]`), commented as the open owner question, not desired behaviour.
Unit: cap, cache, no-stat for ordinary text, no-stat outside root and `~` and `..` escape, root reset.

## Mutations (predictions in writing first, scratchpad predictions.txt; all reverted, cmp clean)
- M1 drop the exists check: predicted 7 failures (missing-folder, root-reversed, token-missing,
  new-root, guard-reversed, rescan-pin, add-missing); got exactly those 7.
- M2 drop the env-collision line: predicted only the part-of-env test; got only it.
- M3 drop the root containment: predicted only the no-stat-outside test; got only it.
(The task's second mutation, the byte-identical skip, belongs to part (b): not built.)

## Gates
Suite `python3 -B -m unittest discover -s tests`: 1171 tests OK, 58.3 s (budget 60 s: close; my
tests add about 2.5 s). `SAY_ONCE_TEST_NO_GIT=1`: OK, 56.6 s. `tests/run-py39`: OK (100 skipped,
no git in image), 99 s of docker time. `./check`: all good. `git merge-tree main HEAD`: clean.

## Visible result (scratch project, not ~/.claude)
Before (main, per the investigation): `scope.paths ["cache/[secret]/**"]`, an `--until-path-absent`
rule ended at the next session start. After: the stored rule keeps `cache/<random>/**`, anchor,
`until.path_absent` and `check.glob` whole; the Read hook prints "the rule for
`cache/<random>/**`: Cache stuff". Same with `<random>/**` at the root. Seen in the CLI/hook run
and in the hook tests above. No screenshot (CLI only).

## For the owner
- OPEN QUESTION (not decided): a rescan with the folder gone. Observed in scratch: after the folder
  was renamed away, the next SessionStart rescan stored `cache/[secret]/notes.txt` and the rule
  ended with "cache/[secret]/notes.txt is gone". Pinned by one test. Part (b) is not built.
- Accepted residual risk: a real secret that is neither a `.env` value nor a token shape, used as
  the name of an existing folder, is now shown and stored (investigation, Risks).
- Behaviour change beyond the store (finding 6): the same scrubber serves the guard, backstop,
  auto anchors, written rules, status and build_output, so a CLAUDE.md line naming an existing
  random folder is no longer denied, and backstop hit keys change once. Existing guard, backstop,
  red-team and falsepos tests are green and unchanged; only the guard got a new test.
- Not verified: a relative path in a Bash command is resolved against the root, not the command's
  cwd (errs on the safe side); an intermediate symlink inside the root pointing at a hung mount
  would still be followed by lstat; macOS and Windows not run here (Linux/WSL only).
- No conflict between TASK.md and the standing contract found.

## Landing review

Reviewer: Opus 5.5, fresh context, did not write the lane. Commit reviewed: 429e6ed. Attacks run in
scratch projects (CLAUDE_PLUGIN_DATA in the scratchpad, `python3 -B`), branch against origin/main
97ffd23 side by side.

1. **Leak, regression (fix).** `<secret>=<existing>/...` survives. `_kept_path` cuts the first
   segment at its last `=` and asks only whether the part after it exists, but keeps the whole
   segment, secret included. `wJalr...Q2kd8=src/x` with `src/` present: main gives `[secret]/x`
   and the guard denies the CLAUDE.md write; the branch keeps it whole and the guard allows it
   (seen through the real PreToolUse hook). Any top-level folder works (`src`, `docs`). Unlikely to
   happen by accident, trivial on purpose. Suggested repair: when the first segment holds `=`, do
   not keep it if the part before the `=` is itself random-looking; add a must-still-redact test.
2. **The stat cap silently and permanently corrupts rules (fix, or owner accepts).** `_STAT_MAX`
   (16) is shared by every scrub in one hook, and a rescan writes its result back. A project with
   20 rules, each scoped to its own existing random folder: after one SessionStart, 4 rules were
   stored with `[secret]` in their paths, and the folder names are gone for good. Non-path random
   text in the same hook also spends the budget (a lockfile-like text used all 16 stats). Not worse
   than main for those rules (main redacts all of them), but it breaks this lane's promise without
   a trace. Options for the author: a per-call or larger cap, or a rescan that does not store a
   redaction caused by the cap.
3. **Laundering (accepted residual risk, for the owner to know).** `mkdir <secret>` is not judged
   (the guard judges only writes to instruction files), and after it a CLAUDE.md line naming
   `<secret>/notes` is allowed; main denies it. Takes two deliberate steps: implausible by accident,
   plausible under a prompt injection. This is the owner's rule working as written.
4. **Symlink (low).** Containment is checked on the text only; lstat follows a symlink in the middle
   of the path, so `link/<name>/x` with `link` pointing outside the root is kept when `<name>`
   exists out there. Consistent with "exists on disk"; same hung-mount caveat as the audit's.
5. **Held.** A `.env` value as an existing folder (whole, part, with and without env values passed
   to scrub, and through the guard), a `ghp_` token as an existing folder, `existing/<secret>`,
   `<secret>/existing`, `..` out of the root, `~`, other absolute paths: all still redacted. An
   absolute path inside the root and `docs/../<existing>` are kept, as intended. No stale root: the
   root is set and cleared in `finally` around each hook and each command, the process is single
   threaded, and `set_project_root` resets the stat cache and count.
6. **Cost.** Ordinary text never stats (141k characters of source: 0 stats, 0.04 s). Suite back to
   back under load from other lanes: branch 58.0 s and 60.2 s, main 60.0 s and 60.0 s; no
   measurable difference, the new file takes 2.8 s alone. The 60 s budget is under pressure on main
   itself when lanes run together.
7. **Mutation (mine).** Prefix dropped in `_scrub_once` (`""` instead of the text before the run),
   a different line from the executor's three. Predicted in writing first: exactly one failure,
   the `./cache/<RND>/a` subtest. Got exactly that one. Reverted; `git status` clean.
8. **Gates.** `./check`: all good. `git merge-tree` against origin/main: clean. Secrets search of the
   diff: only the synthetic test strings; the `ghp_` token is built at run time.

**Verdict: fix.** Finding 1 is a leak main did not have; finding 2 should be fixed or accepted by
the owner. The rest may land as it is.

## Fix round (Revision 2), executor Sonnet 5.5
1. Leak: `_kept_path` now refuses the keep when the part before the `=` (or any `=` piece of it) is
   itself random-looking; the whole segment is then redacted as on main. `:` and `@` already end the
   entropic run, so those variants were never kept; they are pinned by tests. Tests: unit, guard
   (`judge_text`), and a real PreToolUse Write to CLAUDE.md denied with the key absent from output.
2. Cap: the scrubber cannot tell a rescan write-back from display text, so I did not split the
   behaviour. `_STAT_MAX` is now 1024 (measured: 1024 missing lstat calls about 0.8 ms; a scrub of
   1100 missing paths 14 ms including the regex work). Only runs with a `/` stat already, so
   non-path text spends nothing. Test: 40 rules in their own random folders, paths and anchors, whole
   after SessionStart. Past the cap it still redacts (fail closed); the owner may accept that.
3. Symlinks: after a successful lstat the resolved path must be inside the resolved root, else not
   kept. Test: a link out of the root (redacted) and a link inside it (kept). The hung-mount caveat
   remains for the lstat itself.
Finding 3 (laundering via `mkdir`): accepted residual of the owner's rule, no code.

Fail-first on 429e6ed: 5 failures (the `=` unit, guard and hook tests, the 40-rule test, the symlink
test). Predictions in writing first, then mutations undoing each fix: M1 (no `=` check) failed the
3 `=` tests; M2 (cap back to 16) failed only the 40-rule test; M3 (no containment) failed only the
symlink test; all as predicted, all reverted. Gates: suite 1176 OK 54.9 s; NO_GIT OK 52.1 s;
`./check` good; py39 and merge-tree: see the report.

## Re-review

Reviewer: Opus 5.5, the landing reviewer, on f760e9b. Attacks in a fresh scratch folder, the branch
side by side with origin/main 44b7ea4 (after #86).

1. **Finding 1 fixed (one narrow residue, low).** Redacted now, through scrub and through the guard:
   `<secret>=src/x`, `==`, `S=a=src`, `a=S=src`, `S:src`, `S@src`, `S+src`, `S-src`, `S_src`,
   `src=S/x`, `src/S=docs/x`, `--key=S/src`. Residue: a random string of 17 to 23 characters
   glued by `=` to an existing folder (`q7Xm2Kp9Lw4Rz8Tn3Vb6=src/x`) is kept, where main redacted
   it only because the glued run reached 24 characters. The same string on its own is not
   redacted on main either (the entropy floor is 24), so this is main's floor, not a new hole.
   Not blocking; a stricter rule (keep only when the part before `=` is a plain word or flag
   name) would close it.
2. **Finding 2 fixed for realistic projects.** Cap 1024, stats only for runs with a `/`. Measured:
   ordinary text 0 stats; 1100 missing paths in one scrub 25 ms in all; a lockfile-like text of
   3000 `sha512-.../...` hashes spends the whole budget in 81 ms. A rescan can still store a
   redacted path only when more than 1024 path-shaped random strings are scrubbed in one hook
   before it; the rule rescan (remember) runs before backstop's instruction-file scan, and no
   instruction file of a real project comes near that. Fail closed past the cap: the owner may
   accept that, as the audit says.
3. **Finding 4 fixed.** A link out of the root and a chain (link to link to outside) are redacted;
   a link inside the root is kept; a symlinked root works (the path under the link is kept). A
   path given through the resolved root while the root is the link is redacted (safe side).
4. **New, low: the symlinked root is not tested.** My mutation: stop resolving the root before the
   containment test. Predicted in writing first: the suite stays green and my symlinked-root
   cases flip to redacted. Got exactly that: 1176 OK, every kept case in a linked root redacted.
   `project_root` only uses `abspath`, so a linked root reaches the scrubber in use (macOS
   `/tmp` is a link). Worth one test; not blocking. Reverted, tree clean.
5. **Finding 3** is recorded as the owner's accepted residual; no code, as the task says.
6. **Earlier leak texts re-run:** `.env` value as a folder (whole, part, with and without env
   values), `ghp_` folder, `existing/<secret>`, `<secret>/existing`, `..` out, `~`: all redacted.
7. **Gates.** Suite back to back: branch 1176 OK 53.9 s, main 1150 OK 56.5 s. `./check`: all
   good. `git merge-tree` against origin/main 44b7ea4: clean. Secrets search of the diff: only
   synthetic strings and AWS's published example key.

**Verdict: land.** Findings 1 (residue) and 4 are low and can follow in a later slice.
