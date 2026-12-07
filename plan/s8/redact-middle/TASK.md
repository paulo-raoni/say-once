# S8 lane "redact-middle": a path that exists is not redacted for looking random

Read this file first; it is the only source of truth. Planner: Opus 5.5, on main.

Source: the owner's answers of 2026-12-06. The rule: "a path segment that exists on disk at write
time is not redacted for looking random; .env values and known token patterns still are", plus "a
field byte-identical to what is already stored is not re-scrubbed on a later update or rescan".
Order item 4 of about 21:00 UTC.

Investigation (`plan/s8/redact-paths/investigation.md` on main, Opus; read it in full, especially
"Middle option estimate"): rule path fields (scope, anchor, until-path, check glob, command, fails)
are scrubbed by `store._scrub_free_text` (store.py:219-246) on every add and update; a random-looking
segment becomes `[secret]` and the rule never matches. The entropy check is `secrets._redacted` /
`_entropic_run` (secrets.py:442-457), next to the existing commit-hash exception. The `.env` and token
passes run before it. Estimate 10-12 h.

Open point for the owner (do not decide it): on a rescan (a rule file changed outside say-once: hand
edit, pull, clone) there is no earlier stored copy to compare with. Until the owner answers, apply
only part (a) on rescan (exists on disk at that time); part (b) on update only. Record this in the
audit.

## Setup
Branch `fix/s8-redact-middle`, worktree `.worktrees/redact-middle`, from main. Owns `secrets.py`
(the entropy exception only), `store.py` (update, scrub_record, _scrub_free_text, _rescan_file),
`tests/support.py` only if a helper is needed, and new test files. Not README.md. Never `git stash`.

## Change
(a) In the entropy step only: a token that is a path whose random-looking segment exists on disk
(relative paths against the project root the scrubber already knows; none known: no exception) is
kept. Cache and cap the stat calls; never stat for ordinary text. `.env` values and token shapes are
redacted first and stay redacted.
(b) On `update`: a path field byte-identical to the stored one is not scrubbed again.
Tests, fail-first on main: unit tests for (a) and (b); one hook-level test per broken case (a scoped
rule shown and enforced in a random-named folder; a forbid check firing there; an until-path rule not
ending while its file exists; an anchor going stale on rename). Must-still-redact tests: a real-looking
token used as a folder name that does not exist; a `.env` value as a folder name that exists; a known
token shape (for example `ghp_...`) as an existing folder name. The existing secrets and store
red-team tests stay green unchanged.
Mutations, prediction first: drop the exists check; drop the byte-identical skip.

## Gates
The suite (timed, 60 s), `SAY_ONCE_TEST_NO_GIT=1`, `tests/run-py39`, `./check`, `git merge-tree`.
Conventional Commits, no attribution, clean tree, no push. Aim for 10 hours of work; report at the
halfway point in the audit (what works, what is left).

---

## Revision 1 (author, after `plan/s8/redact-middle/critique.md`, verdict rework; this section wins)

Read the critique at `/home/raoni/projects/say-once/plan/s8/redact-middle/critique.md` (main
checkout, read-only) in full.

The lane is split. **Build part (a) only**, with every finding of the critique that concerns (a)
applied. **Part (b) is not built** in this lane: the critique showed that a rescan runs at every
session start (remember.py:541-543) and after every say-once write (the watcher, store.py:938), so
(b) on update alone would be undone at the next hook. Whether a rescan may skip the random-string
check for path fields is now a question for the owner; do not decide it. Drop the (b) tests and the
(b) mutation. Keep the hook-level tests for the four broken cases as far as (a) fixes them (the path
exists at write time and at every rescan), and add one test that pins today's behaviour for a path
whose folder is gone at a rescan (still redacted), with a comment that this is the open owner
question, not desired behaviour. Aim for 5 hours.

---

## Revision 2: the fix round (author, after the landing review in the audit; this section wins)

Read `plan/s8/redact-middle/audit.md`, "## Landing review". Fix:
1. Finding 1, the leak: a segment is kept only for the part that was checked to exist. Text joined
   to it in the same segment or token (before an `=`, `:`, `@` or any other split you use) is judged
   on its own and redacted if random-looking. Must-still-redact tests: `<secret>=src/x`,
   `<secret>:src/x`, `<secret>@src/x` with `src/` present, also through the guard on a CLAUDE.md
   write and through the real PreToolUse hook.
2. Finding 2, the cap: a rescan or add must never write a path redacted only because the stat budget
   ran out. Stat only candidates that contain a `/` (a path), raise the cap to a value that costs
   under 10 ms when all stats miss (measure it), and when the cap is hit, keep the earlier behaviour
   only for text that is not written back to a rule. If that cannot be told apart in the scrubber,
   say so in the audit and use a cap of at least 512 with a test of 40 rules in their own random
   folders surviving SessionStart.
3. Finding 4, symlinks: after the stat, keep only if the resolved path is inside the resolved root.
   Test with a symlink pointing outside.
Finding 3 (laundering via mkdir) is the owner's rule's accepted residual; say so in the audit, no code.
Mutations, prediction first: undo each of 1-3 in turn. Gates as before. One fix round; aim for 2 hours.

---

## Revision 3: a red CI check on PR #88 (author; this section wins)

macOS CI, all five versions, one failure:
`test_s8_redact_paths.Unit.test_a_path_under_the_root_given_as_absolute_is_kept`:
`'/private/var/folders/q2/[secret]/T/say-once-rp-.../cache/k8f....txt' !=
'/private/var/folders/q2/p1t6rgxj5fj32g1dc7dmd49r0000gn/T/say-once...txt'`.
The macOS temp folder's random segment is above the project root, so redacting it is right (as the
README says); the test's expectation is wrong on macOS. Fix the test the way the macOS lane did
(`tests/support.py` `scrubbed()` for the part above the root, or a realpath-consistent root), so it
still asserts that the random folder *inside* the root is kept whole, and passes on Linux and macOS
without a skip. Check every other test in the file for the same pattern (absolute temp paths in an
expected value). Do not change product code. Suite, `./check`, commit, no push.
