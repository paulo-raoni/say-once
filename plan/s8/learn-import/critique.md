# Critique: S8 lane "learn-import"

Critic: Opus 5.5 (claude-opus-5-5), a fresh context that did not write the task. On main at
a7b67bf, 2026-12-06. Read-only except this file. Sources checked: `plan/slices.md` "Owner answers
and the order to the freeze" items 2 and 3, `plan/s8/grading-2-triage.md` findings 2 and 8b,
`solution/lib/say_once/failures.py`, `scope.py`, `tests/test_failures.py`,
`tests/test_s8_decisions.py`, `tests/test_s8_cli_and_cycles.py`, `check`. One trial: on a
throwaway `git archive` copy in the scratchpad, `len(words) <= len(want)` changed to `<` in
`scope.recommends` and the whole suite run (removed afterwards).

## Verdict: accept with changes

Scope matches the owner's items 2 and 3 (ImportError, 8b with the polarity tests and mutation);
nothing beyond them is asked. File-disjoint from "said-by" (`remember.py`, `SKILL.md`) and the
secrets lane (`secrets.py`, `tests/test_s8_fix_secret_nested.py`). The 8b change is safe: in the
trial, with `<=` turned into `<`, exactly one test of 1046 failed, `test_refuses_23_same_as_prefix`;
no other test pins the strict length. Findings 1 and 2 must be fixed in the task before dispatch,
because as written they send the executor to decide something already decided and to show
"failing on main" for tests that cannot fail.

## Findings

1. **`no module named` is already in `_UNUSABLE`; the ModuleNotFoundError "decision" is moot.**
   Evidence: `failures.py:58-63` holds `no module named` in `_UNUSABLE`, and
   `tests/test_failures.py:111` pins `"Exit code 1\n/usr/bin/python3: No module named pytest"` as
   unusable. The task asks the executor to "decide from the code whether `ModuleNotFoundError: No
   module named ...` belongs too", which invites removing it (a change to existing behaviour and an
   existing test, outside the owner's items). Change wanted: state that it is already covered and
   pinned on main, and that the lane leaves it as it is; drop the audit judgement.

2. **Two of the three Part A tests pass on main, so "show each new test failing on main" cannot
   hold.** Evidence: a lesson saved with `--fails` is refused by `failures.on_PreToolUse`
   (`failures.py:627-651`) whatever its error text; `_UNUSABLE` only gates the nudge in
   `on_PostToolUseFailure` (575-590). A plain failing test run (exit 1, assertion output) getting no
   nudge is already pinned (`tests/test_failures.py:119-121, 195`). Change wanted: name only the
   nudge test (and a direct `looks_unusable` case) as the one that must fail on main; mark the other
   two as coverage expected green on main. A useful extra negative: a test run whose output is an
   assertion failure plus an unrelated traceback stays silent.

3. **"The exact grading payload" is not inlined.** The grading file
   (`plan/s8/blind-grading-2.md:89, 134`) describes it but does not give the hook payload, and the
   triage only says "the same payload with exit 127". Change wanted: inline it, e.g. `tool_name`
   Bash, command `python3 app/cli.py hello Ana`, `error` "Exit code 1\nTraceback (most recent call
   last):\n  File \"app/cli.py\", line 1, in <module>\n    from .core import greet\nImportError:
   attempted relative import with no known parent package".

4. **Judgement the executor should record: pytest collection errors.** With the new pattern a
   `pytest` run whose collection fails with "attempted relative import" also gets the nudge
   (`pytest` is not read-only). That is arguably right ("this way of running does not work here"),
   but it narrows "not a failing test". Change wanted: one line asking the executor to record it in
   the audit; no code beyond the pattern.

5. **Case 23 sits in the `MUST_REFUSE` table; "changes its expected value" means moving it.**
   Evidence: `tests/test_s8_decisions.py:112` is a row of `MUST_REFUSE`, turned into
   `test_refuses_23_same_as_prefix` by the loop at the table's end; its comment "Only the
   strictly-longer check (A1) refuses this one" becomes false. Change wanted: say the row leaves
   `MUST_REFUSE` and becomes an allow test in `RecommendedCommand` (e.g. `self.allowed(...)` for
   "Use `npm publish`" scoped to `npm publish`), with the owner quote as its comment, and the old
   comment removed. Also name the `recommends` docstring (`scope.py:366`, "The segment is strictly
   longer than `prefix`") as text to update in the same commit.

6. **The three forbid tests are good, and two already pass on main; the mutation is what proves
   them.** "Never run `npm publish`" is refused by the before-ban word, "`npm publish` requires
   approval" by the after-ban word (`_AFTER_BAN` holds "requires"), "don't run `npm test`, use
   `pnpm test`" by "don't" (and `pnpm test` is not an occurrence, since `p` is not an opener). On main
   they pass only because of the length check; after the change they pass by polarity. Change
   wanted: say they are expected green on main and after, and that the "return True for every
   equal-length command" mutation must turn all three red (plus `MUST_REFUSE` 01, 03, 06 and the old
   23 row if not moved yet). That prediction is what the audit compares.

7. **Gates are adequate; the e2e is a regression run only.** `tests.e2e.test_s3_failures` checks a
   `command not found` lesson, not the ImportError; it costs one Sonnet run. No change needed, but
   the audit should not cite it as proof of Part A. The ast check in `tests/test_s8_cli_and_cycles.py`
   (no module reaches another module's private name) is not at risk if the change stays inside
   `failures.py` and `scope.py`; new tests may call `failures.looks_unusable` and
   `scope.recommends`, which are public.
