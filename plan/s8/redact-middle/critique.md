# Critique of plan/s8/redact-middle/TASK.md

Critic: a fresh context that did not write the task, model Opus 5.5, 2026-12-06, on `main` at
97ffd23. Read: the task, `plan/s8/redact-paths/investigation.md`, `secrets.py`, `store.py`,
`remember.py` (SessionStart), `guard.py` (`judge_text`), the Owns lines of
`plan/s8/failopen/TASK.md` and `plan/s8/8b-round2/TASK.md`. One read-only run of `secrets.scrub`
from the checkout with `python3 -B`. Nothing in the repository was changed except this file.

## Verdict: rework

Part (a) is sound and buildable with the changes below. Part (b), as cut, protects nothing that
lasts: the "rescan" it is kept off runs on every session start and after every say-once write,
not only after hand edits, so a field (b) keeps is redacted again within one hook. The owner's
open question has to be asked again with that fact before (b) is built; (a) can go ahead alone.

## Findings

1. **The rescan is not rare: (b) on update alone is undone at the next hook (blocking).**
   Evidence: `remember.on_SessionStart` calls `store.rescan()` on every rule file whenever
   `.say-once/rules` exists (remember.py:541-543), and `_rescan_file` scrubs every string with
   `use_entropy=True` (`_scrub_strings`, store.py:590-593) and writes back on any hit
   (store.py:666-668). The watcher's fingerprint is saved only by `watch` (store.py:938), never by
   `Store._write`, so a rule say-once itself just updated has a new stamp and is re-scanned at the
   next PostToolUse or Stop (store.py:916-927). The investigation's "riskiest part" says
   `_rescan_file` runs "only on a rule file whose stamp changed since say-once last wrote it", that
   is after a hand edit, pull or clone; that claim is false. Consequence: the main case (b) exists
   for, an anchor whose folder is renamed away (expire.py:779-781 writes `stale`), keeps its path at
   that update, then loses it at the next PostToolUse or SessionStart, where only (a) applies and
   the path is gone. The rule can never reactivate, which is the original bug. The task's
   hook-level test "an anchor going stale on rename" can pass while this holds.
   Change wanted: take (b) out of this lane, or block it on a restated owner question: "a rescan
   happens at every session start and after every say-once write, not only after hand edits; may a
   stored path field that the rescan finds unchanged since say-once wrote it skip the entropy
   step?" (that needs a per-field hash in the data folder, the investigation's "third way", and is
   more hours). If (b) stays, its hook-level test must run one more PostToolUse and a fresh
   SessionStart after the stale update, then rename the folder back and see the rule reactivate.

2. **A random folder at the project root is not in the path-shape branch (a gap in (a)).**
   Evidence, run on main: `scrub("k8f3j2m9x7q4w1z6v5b0n3h8t2y7r4/**")` gives `[secret]**` (the
   slash is eaten too), while `cache/<same>/**` gives `cache/[secret]/**`. The run
   `<random>/` has no plain-word segment and no leading `/`, so `_entropic_run` judges it whole
   (secrets.py:446-455). The investigation places the fix "in the path-shape branch" only.
   Change wanted: the task says the exception also covers a run whose only segment is entropic and
   which ends in or contains `/` (a root-level folder: `--path <random>/**`), and names a unit test
   and one hook-level case (the scoped-rule test) with the random folder directly under the root.

3. **Which fields are "path fields" in (b) is not named.** The header lists "scope, anchor,
   until-path, check glob, command, fails"; `scope` also holds `keywords`, and `check` holds
   `prefix` and `forbid`, all scrubbed by `_scrub_free_text` (store.py:229-243). Change wanted (if
   (b) stays): enumerate exactly `scope.paths`, `scope.commands`, `fails`, `anchors`,
   `until.path_exists`, `until.path_absent`, `check.glob`, `check.prefix`; `keywords`, `forbid`,
   `text`, `why`, `quote` are re-scrubbed as today.

4. **`_env_collides` is not required.** The task relies on pass order for `.env` values. That holds
   inside `secrets.scrub` (`_scrub_env` and `_TOKENS` run before `ent`, secrets.py:899-905 and
   965-971) and in `store` (`self.env_values` from `load_env_values(root)`, store.py:418-422). But
   the guard's entropy pass is called with `()` as env (guard.py:253) on id-normalised text, and
   `_scrub_env` does not catch a folder name that is a substring of a longer `.env` value. The
   investigation asks for `_env_collides` (secrets.py:387-393) as `_is_commit` uses it. Change
   wanted: the exception is skipped when `_env_collides(segment, root)` is true, and the
   must-still-redact test includes a folder named with part (7+ characters) of a `.env` value,
   checked through `guard.judge_text` as well as `store`.

5. **Bound where a stat may go, not only how many.** The task says "cache and cap". `os.lstat`
   cannot be timed out in-process, so a cap of N calls on a hung network mount is N hangs; the git
   budget (secrets.py:350-352) does not carry over. Change wanted: stat only paths that resolve
   inside the project root (relative ones, and absolute ones under the root, which covers the
   investigation's case 1c); do not stat `~` or other absolute paths; normalise `..` and refuse a
   path that leaves the root. State the cap as a number (the investigation suggests 16 per hook),
   keep the cache in `_GIT` so `set_project_root` resets it, and add a unit test that a text with
   more entropic paths than the cap stats no more than the cap (mock `os.lstat`).

6. **The blast radius of (a) is wider than the store, and the task does not say so.** One scrubber
   serves the guard (`judge_text`, guard.py:238-262), the backstop (`_shown`, `judge_file`, and its
   baseline hit keys), `remember.auto_anchors`, `written.extract_line` via `enforce.holds_secret`,
   status and `main.build_output`. After (a) a CLAUDE.md line naming an existing random folder is no
   longer denied, and backstop hit keys change once. That is the owner's rule, but it is untested
   here. Change wanted: list these effects in the task as intended; name `test_guard.py`,
   `test_backstop.py`, `test_s8_redteam.py`, `test_secrets_falsepos.py` with the red-team files as
   "green unchanged"; record the behaviour change and the accepted residual risk (a real secret that
   is neither a `.env` value nor a token shape, used as an existing folder name, is now stored) in
   the audit. Do not add new tests for those callers beyond what the exit needs.

7. **The interim rule on rescan has a back-door tamper gap.** `Store.update` reads the file as it is
   on disk (`get`, store.py:478-484) without a rescan first. A rule file hand-edited between two
   watch passes, then struck in PreToolUse (enforce.py:850, 1000), would have its unchanged path
   fields compared against the hand edit, so (b) keeps a token no rescan ever judged: the very
   reading the owner has not decided. The next rescan catches it only if the path does not exist.
   Change wanted: fold this into the question of finding 1; if (b) stays, the stored copy compared
   against must be one say-once wrote (by hash), not whatever `get` returns.

8. **No audit path, and no visible result.** The other two lanes name `plan/s8/<lane>/audit.md`,
   committed, model recorded; this task names none, yet asks for a halfway report "in the audit".
   It also names no visible result and how to see it (C-76). Change wanted: name
   `plan/s8/redact-middle/audit.md`, committed, model recorded; name the visible result, for example
   the stored rule JSON and the `status` / hook output for a scoped rule in a random folder, before
   and after, in a scratch project.

9. **Investigation claims checked.** True: `_scrub_free_text` at store.py:219-246 scrubs those
   fields with entropy; `_write` scrubs on every add and update (store.py:429-437); the whole-JSON
   second pass runs without entropy (store.py:300); `_redacted`/`_entropic_run` at
   secrets.py:442-457 next to `_is_commit`; `.env` and token passes before entropy; the scrubber's
   root is `_GIT["root"]` set by `set_project_root` from main.py:166 and 226, and is None in unit
   tests (so unit tests of (a) must call `set_project_root` and reset it). False: the rescan
   frequency (finding 1). No change wanted beyond finding 1.

10. **Gates are runnable; one is loose.** `./check`, `tests/run-py39`, `SAY_ONCE_TEST_NO_GIT`
    (tests/support.py:33-34) and `git merge-tree` exist. "The suite" is not spelled out as a
    command; the other lanes share the wording, so this is the convention, not a defect. Change
    wanted: none, beyond running the suite with `python3 -B` as the no-bytecode lane requires.

11. **File-disjoint from the two lanes in flight: yes, with one naming point.** failopen owns
    `solution/hooks/hooks.json`, the hooks.json assertion in `tests/test_packaging.py`, one new
    test file, one ADR and the ADR index, and `plan/look.md`. 8b-round2 owns `scope.py`
    (recommend/condition code) and `tests/test_s8_decisions.py` plus one new test file. This lane
    owns `secrets.py`, `store.py`, possibly `tests/support.py`, and new test files: no overlap, and
    no shared registry file. All three lanes add "a new test file" without a name. Change wanted:
    name this lane's file(s), for example `tests/test_s8_redact_paths.py`, so a later merge cannot
    collide by accident.

12. **Scope is otherwise tight.** Nothing beyond the exit is asked for: no rescan hash, no README,
    no change to auto anchors or written rules beyond what the shared scrubber gives them. The Owns
    line names `_rescan_file`, which (a) does not need to edit (it goes through `secrets.scrub`)
    and (b) on rescan is explicitly not built. Change wanted: drop `_rescan_file` from Owns unless
    the owner's answer to finding 1 puts it back.
