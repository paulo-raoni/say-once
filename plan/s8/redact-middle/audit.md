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
