# Critique of plan/s8/refactor-b/TASK.md

Critic: Opus 5.5 (claude-opus-5-5), a fresh context that did not write the task. Checked against
main at e74ec8a, read-only. Store.list counts were measured with a probe in the scratchpad (not
in the repo).

## Verdict: accept with changes

The helper claims hold on e74ec8a. Two parts need fixing before an executor starts: the cache
design, which the task leaves open where it matters, and the read-count baseline, which is out
of date. The rest are small precision fixes.

## Findings

1. **Helper locations and differences: true on e74ec8a.** `_who`: remember.py:115,
   scope.py:516, failures.py:580. Scope's copy gives `the person (Ana)` and the other two give
   `Ana`. Scope's copy also gives `Claude (X)` for a Claude rule with a name, where the other
   two give `Claude`. The task names only the person case.
   `_store`: remember.py:100, enforce.py:101, expire.py:515. All three are now identical,
   `Store(ctx.root, now=ctx.now)`, and none passes `env_values`.
   `_scrubbed`: scope.py:571 (`use_prose=False`), enforce.py:77 and failures.py:590 (default).
   `_answer`: scope.py:578, enforce.py:82, expire.py:543. `secrets.SKIP_DIRS` is at
   secrets.py:229, `expire.SKIP_DIRS` at expire.py:43 and `enforce._SCAN_SKIP` at
   enforce.py:1083.
   *Change:* under item 1, also name the `Claude (X)` difference, so the executor pins it too.

2. **The inline Store list comes from verify.md and is stale.** The task says "verify.md lists
   the places". verify.md gives scope.py:335, failures.py:527 and "tidy.py (4 places)". On
   e74ec8a the inline constructions are: scope.py:404, failures.py:556, usage.py:70, tidy.py at
   351, 367, 414, 430 and 458 (five), written.py:450 and 550, and store.py:884 (the watcher's
   own `Store(..., env_values=...)`). verify.md does not list written.py.
   *Change:* put this list in the task. Every one of them reads or writes rules inside a
   dispatch, so it matters for the cache (finding 4).

3. **The per-event read counts in the task are wrong for e74ec8a.** The task says 2-5. A
   `main.dispatch` probe on e74ec8a, with `CLAUDE_PLUGIN_DATA` set, measured these. Without it,
   `enforce._has_state` returns early and hides enforce's reads.

   | Event | No rules | One rule |
   | --- | --- | --- |
   | SessionStart | 2 (remember, enforce) | 6 (expire 4, remember, enforce) |
   | UserPromptSubmit | 3 (scope, enforce 2) | 4 (+ expire) |
   | PreToolUse, Bash | 3 (scope, failures, enforce) | 3 |
   | PreToolUse, Edit | 2 | 2 |
   | PostToolUse | 1 (enforce) | 1 |
   | Stop | 1 (enforce) | 1 |

   verify.md says Stop has 0 and PostToolUse has 1 for other reasons. Both are now out of date.
   *Change:* write "1-6", and require the "before" table to be measured on the lane's base with
   a data dir set and with at least one rule. Copying the table is not enough.

4. **Cache design: where it lives (the task leaves this open, and the obvious choice is wrong).**
   - A cache on the Store instance does nothing. Every `_store(ctx)` call and every inline
     construction (finding 2) makes a new Store, so each read would still hit the disk.
   - A cache at module level in store.py would outlive the dispatch. Tests call `main.dispatch`
     many times in one process. `main.py` is not owned, so the lane cannot clear it at the end
     of dispatch.
   - **Wanted:** keep the cache on the `ctx` object, for example
     `ctx._say_once_rules = (generation, rules)`. `main.Ctx` is a plain object, and the 8 test
     uses build it through `main.Ctx(`, so setting an attribute works. A new ctx is built for
     every dispatch, so the cache goes with it. That needs no change to main.py and meets
     "dropped when the dispatch ends" by construction. Every hook-path read goes through
     `common.rules(ctx, status=None)`, or a `common.store(ctx)` whose `list` reads through that
     cache. That covers the inline constructions in scope, failures, usage, tidy and written,
     not only the three `_store` copies. Cache the whole list (`list(None)`) once and filter by
     status from it, so `list("active")`, `list("stale")` and `list()` share one read.
     `Store.list` does not use `now` or `env_values`, so building the store with a different
     `now` cannot change what the cache returns.
   - The CLI (`run_cli`) also builds a ctx, so CLI commands get the cache too. With finding 5
     in place that is safe. *Change:* have the audit say so. Do not add a hook-only switch,
     which would need main.py.

5. **Cache design: dropping the cache on a write has to work across instances.** In-process
   writes go through other Store instances: the watcher's own instance (store.py:884) rewrites
   and removes entries, tidy passes a fresh Store to `new_rule_hits`, and
   `remember.on_SessionStart`'s rescan runs `_write` and `_write_raw` through its own Store. So
   an "invalidate on my own add/update" is not enough.
   *Wanted:* a module-level write counter in store.py. Every path that changes the rules folder
   bumps it: `Store._write` (add, update, rescan), `Store._write_raw`/`_write_back`, and the
   watcher's removals (`_remove_entry`, `_remove_link`). The ctx cache is valid only while its
   recorded counter equals the current one.

   I checked that nothing outside store.py writes under `.say-once/rules`. written.py writes
   `.say-once/written`, and no hook module runs a `say-once` subprocess: the only subprocess
   calls are git, through `gitrun`. The order in `main.MODULES` is guard, expire, remember,
   scope, failures, enforce, tidy, store, backstop. In SessionStart, expire writes status
   changes and remember rewrites files before enforce reads, so the counter is what keeps that
   event's output unchanged.

   One remaining difference is a `say-once add` started by Claude in another process while a
   hook runs (parallel tool calls). Today a second read inside the same dispatch could see the
   new rule. With the cache it will not. Today's result is already a race between modules (scope
   reads before enforce), so this is acceptable.
   *Change:* name it in the audit as an accepted difference. Do not build a per-file stat check
   for it.

6. **Callers that change the returned rules.** I found no in-place change to a rule returned by
   `list` in the hook modules. That was a grep, not a proof. A cache that hands out the same
   dicts would carry any future change from one module into the next.
   *Change:* the cache returns a fresh deep copy of the list on every call. That costs much less
   than re-reading and parsing the files. Add a test that changes the returned rule and reads
   again.

7. **One SKIP_DIRS: the move can create an import cycle and break an identity test.** common.py
   will need `secrets`, for scrubbing, and `store`. If secrets imports common at the top to get
   `SKIP_DIRS`, the import goes secrets → common → secrets. Also, tests/test_s8_perf.py:152
   asserts `backstop.SKIP_DIRS is secrets.SKIP_DIRS`.
   *Change:* common.py defines `SKIP_DIRS` with no import of secrets or store at the top. Its
   helpers import them inside the function, or in a small leaf section that imports nothing.
   secrets and backstop then bind `SKIP_DIRS = common.SKIP_DIRS`, the same object, so the
   identity test still passes.

   The outcome for the two variants is already known. `expire.SKIP_DIRS` lacks `.tox`,
   `vendor` and `.worktrees` and has `.next`. `enforce._SCAN_SKIP` is a three-name filter on
   `git ls-files` output. Switching either one changes what it finds, so both stay, named and
   commented. The "show for each one" step can be a short comparison in the audit. It needs no
   probe run.

8. **Keep the test patch of `store_mod.Store` working.**
   tests/test_expire.py:342 patches `expire.store_mod.Store` (the attribute on the store module)
   to prove that a path does no store I/O.
   *Change:* common.py must look up `store_mod.Store` when it is called, never through
   `from .store import Store`. Otherwise that test stays green without checking anything.

9. **Tests: make them cover the risky paths, and say which ones fail first.** On main, the helper
   tests fail on import, because common does not exist yet, which proves little. Of the cache
   tests, only "one read per dispatch" fails before the change. "Fresh read after a write" and
   "none across dispatches" pass on main without a cache.
   *Changes:*
   - (a) The write-then-read test must write through a **different** Store instance than the one
     that read: a direct `Store(root)` and the watcher's removal. A test that writes only
     through the cached instance would pass with a cache kept on the instance.
   - (b) Add a test for a whole SessionStart with a rule that expire marks stale or expired. It
     checks the hook output equals main's.
   - (c) Add the mutation-isolation test from finding 6.
   - (d) Write the expected strings as literals taken from main's copies. Do not call the old
     copies, which this lane removes.

10. **The edge of point b.** The task lists `remember._scrub(text, env)` and
    `expire._scrub(ctx, lines)` as near-copies but does not say whether they move.
    *Change:* say they stay where they are. They have other signatures, and folding them belongs
    with 4e.

    Removing the old private names breaks the callers from other modules:
    `enforce → scope._body`, `remember._scrub`, and enforce's use of `scope._who` through
    `_body`. Say to update those callers and keep no aliases. A grep of the tests found no test
    that names `_who`, `_store`, `_scrubbed` or `_answer`.

    Nothing else in the task goes beyond point b.

11. **Boundary and the lanes in flight: no collision.** tidy-e2e owns only
    `tests/e2e/test_s6_tidy.py` and no plugin code. skill-supersede owns the body of `SKILL.md`
    and its own new test. Neither touches `solution/lib`. All three worktrees are clean at
    e74ec8a.

    Two side effects for the executor to know about:
    - tests/test_s8_job6.py:340 scans the strings of every `say_once/*.py` file, so common.py's
      strings join that check.
    - `secrets.own_text` reads every loaded `say_once.*` module. Moving a string such as
      "the person" into common keeps it in the plugin's own text only because common is always
      imported with its callers.

    *Change:* note both in the task. It is fine to leave the owned set broad.
