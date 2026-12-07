# S8 lane "refactor-b": one shared module for the copied helpers; the rule list read once per hook

Read this file first; it is the only source of truth for this lane. If it disagrees with the repo's
CLAUDE.md, name the conflict in your audit, skip that part and report it as blocked.

Planner: Opus 5.5 (claude-opus-5-5), on main at e74ec8a.

## Source

`plan/slices.md`, S8 item 4 (owner, 2026-12-05), point b: "One shared module for the copied helpers
(`_who`, `_store`, `_scrubbed`, `_answer`, one SKIP_DIRS); read the active rule list once per hook
call." Item 4's rules: verify each point first; no behaviour change and no weakened test; one PR
each. The verification is `plan/s8/code-review/verify.md`, section b (written on d2cad04). Read it
at `/home/raoni/projects/say-once/plan/s8/code-review/verify.md` (main checkout, read-only).

## Setup

- **Branch:** `refactor/s8-shared-helpers`, in worktree `.worktrees/refactor-b`, from main at e74ec8a.
  This file is copied to the worktree root.
- **Audit:** `plan/s8/refactor-b/audit.md`, committed. Record the model.
- **Scratch:** only `/tmp/claude-1000/s/210135349012/scratchpad/refactor-b-exec/`. Never `git stash`.
- **Owns:** `solution/lib/say_once/*.py`, except `guard.py`, `main.py` and `secrets.py`'s scrubbing
  logic. You may read `SKIP_DIRS` from secrets and re-home it. Also a new module (name it
  `common.py`, or say why another name) and a new `tests/test_s8_shared_helpers.py`.
- **In flight at the same time:**
  - tidy-e2e, which owns `tests/e2e/test_s6_tidy.py`;
  - skill-supersede, which owns `solution/skills/say-once/SKILL.md` and
    `tests/test_s8_skill_supersede.py`.

  Do not touch their files.
- **Not this lane:** moving Parser (4c), merging the splitters (4d), removing the tolerance for
  missing modules, `expire.subprocess` and the unused names (4e). Change no existing test's
  assertions.

## What main does (re-located on e74ec8a by grep; re-check)

- `_who`: three copies, remember.py:115, scope.py:516 and failures.py:580. **They differ.** For a
  person rule with `said_by_name` "Ana", scope's gives `the person (Ana)`, the other two give `Ana`.
  Scope's copy also feeds enforce, through `scope._body`.
- `_store`: three copies, remember.py:100, enforce.py:101 and expire.py:515. Store is also built
  inline elsewhere (verify.md lists the places). Since PR #44, expire's copy no longer passes
  `env_values`; re-check what each passes now.
- `_scrubbed`: scope.py:571 (`use_prose=False`), enforce.py:77 and failures.py:590 (default prose
  pass). Near-copies with other signatures: `remember._scrub(text, env)` and
  `expire._scrub(ctx, lines)`.
- `_answer`: scope.py:578, enforce.py:82 and expire.py:543, with different signatures.
- `SKIP_DIRS`: `secrets.SKIP_DIRS` (secrets.py:229, shared with backstop since PR #44), and
  `expire.SKIP_DIRS` (expire.py:43), which differs. Also `enforce._SCAN_SKIP` (enforce.py:1083),
  which is applied as a path filter.
- `Store.list` is read several times per hook: verify.md's table counts 2-5 per event.

## What to build

1. **The shared module** holds one copy of each helper. Where copies differ today, keep each
   distinct behaviour as its own named function, and say which caller uses which. Example: one
   `who` for the short form and one for "the person (Ana)". So no output changes. List every
   difference you keep in the audit, as a candidate for the owner, and unify nothing that changes
   a line a person or Claude sees.
2. **One SKIP_DIRS.** The shared module owns the set that secrets and backstop use today. For
   `expire.SKIP_DIRS` and `enforce._SCAN_SKIP`, show for each one whether switching it to the shared
   set changes what it finds. Switch it only when nothing changes. Otherwise keep it, named and
   commented, and list it in the audit.
3. **The rule list once per hook call.** Cache `Store.list()` for the length of one dispatch. The
   cache must be dropped on any write through the store (add, update, supersede, watch's
   deletions, expire's status changes), so a module that runs after a write sees the write. It must
   also be dropped when the dispatch ends. Show the per-event `Store.list` read count before and
   after, with a `main.dispatch` probe, in the audit.
4. **Tests** (`tests/test_s8_shared_helpers.py`):
   - each shared helper's outputs, pinned to today's outputs from the old copies;
   - the cache: one read per dispatch with no writes, a fresh read after a write in the same
     dispatch, and none kept across dispatches.

   The whole existing suite must pass unchanged. That is the "no behaviour change" proof.
5. **Mutation:** write a prediction first. Then drop the cache invalidation on write, run the
   tests, revert, and show the revert is clean.

## Gates

- `python3 -B -m unittest discover -s tests` green, under 60 s.
- `SAY_ONCE_TEST_NO_GIT=1 python3 -B -m unittest discover -s tests` green.
- `tests/run-py39` green.
- `claude plugin validate solution` passes.
- `./check` all PASS.
- Live, normal config (never set CLAUDE_CONFIG_DIR, and never read credentials): run
  `tests.e2e.test_s1_remember`, `test_s4_enforce`, `test_h3_block` and `test_s8_written_rules` on
  sonnet, one at a time, in the foreground.
- Conventional Commits, with no attribution lines.
- Clean tree, and no process left.

---

## Revision 1 (author, after `plan/s8/refactor-b/critique.md`; this section wins)

All eleven findings are taken. Read the critique at
`/home/raoni/projects/say-once/plan/s8/refactor-b/critique.md` (main checkout, read-only). Its file:line
evidence and its designs are part of this task. In short:

- **Finding 2:** the inline Store constructions on e74ec8a are scope.py:404, failures.py:556,
  usage.py:70, tidy.py at 351, 367, 414, 430 and 458, written.py:450 and 550, and store.py:884.
  Every one of them goes through the cache design below.
- **Finding 3:** the reads per event are 1-6 today. Measure the "before" table yourself on the
  lane's base, with a data dir set and with at least one rule.
- **Finding 4:** the cache lives on the per-dispatch `ctx`. Cache the whole list once and filter by
  status from it. All hook-path reads go through `common.rules(ctx, status=None)` or a store whose
  `list` reads through it. Say in the audit that the CLI gets the cache too.
- **Finding 5:** a module-level write counter in store.py, bumped by every path that changes the
  rules folder: `_write`, `_write_raw`/`_write_back`, `_remove_entry` and `_remove_link`. The ctx
  cache is valid only while its counter matches. Name the parallel-process `say-once add` race as
  an accepted difference in the audit, and do not build a stat check.
- **Finding 6:** the cache returns a fresh deep copy on every call. Add a test that changes a
  returned rule and reads again.
- **Finding 7:** common.py defines `SKIP_DIRS` with no top-level import of secrets or store.
  secrets and backstop bind `SKIP_DIRS = common.SKIP_DIRS`, the same object. `expire.SKIP_DIRS` and
  `enforce._SCAN_SKIP` stay, named and commented. A short comparison in the audit is enough.
- **Finding 8:** common.py looks up `store_mod.Store` at call time. Never
  `from .store import Store`.
- **Finding 9:** add tests (a) to (d) exactly as the critique says: a write through another
  instance and through the watcher's removal, a whole SessionStart equal to main's, the
  isolation test, and literal expected strings. Say which tests fail before the change.
- **Finding 10:** `remember._scrub` and `expire._scrub` stay where they are. Update the callers of
  the removed private names in other modules, with no aliases.
- **Finding 11:** note in the audit the job6 string scan (tests/test_s8_job6.py:340) and the
  `secrets.own_text` effect the critique describes.
- **Owns:** add `store.py`, for the write counter only.

---

## Revision 2 (author, resuming the lane; this section wins)

The author stopped this lane while it was in progress, because the owner ordered that the tidy
change (PR #49) land first: both touch tidy.py. Your work so far is uncommitted in the worktree.
Main is now 11610ea. It holds PR #48 (SKILL.md and new tests) and PR #49 (tidy.py's `compare_line`
and new helpers, new tests, and tests/e2e/test_s6_tidy.py).

1. Commit your work in progress on the branch as it stands, with a Conventional Commit message.
2. Bring main in with `git merge main`. This repo never rebases. Resolve any conflict in tidy.py by
   keeping all of PR #49's behaviour.
3. Then finish the task as written, now on top of main. The inline Store constructions in tidy.py
   may have moved: re-locate them. Every test from PR #48 and #49 must pass unchanged.
4. Never `git stash`.
