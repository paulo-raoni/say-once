# Critique: S8 lane "said-by"

Critic: Opus 5.5 (claude-opus-5-5), a fresh context that did not write the task. On main at
a7b67bf, 2026-12-06. Read-only except this file. Sources checked: `plan/slices.md` "Owner answers
and the order to the freeze" item 3, `plan/s8/grading-2-triage.md` finding 6,
`solution/lib/say_once/remember.py`, `common.py`, `store.py`, `main.py`,
`solution/skills/say-once/SKILL.md`, the tests that read SKILL.md, `check`.

## Verdict: accept with changes

Scope matches the owner's item 3 and triage finding 6; no schema change, nothing beyond the
option and one SKILL line. File-disjoint from "learn-import" (`failures.py`, `scope.py`,
`tests/test_s8_decisions.py`) and the secrets lane (`secrets.py`,
`tests/test_s8_fix_secret_nested.py`). Claims about `--by` (`remember.py:188`, choices
person|claude), `said_by_name` from `git config user.name` (`remember.py:259`), the schema field
(`store.py:26, 143`) and the display path (`common.who`, `common.who_labeled`, `store.rule_line`
at `store.py:313-320`) are true. But finding 1 is a wrong claim the visible result and one test
rest on, and finding 2 is a secret-leak trap in the order of cap and scrub; both must be fixed
in the task before dispatch.

## Findings

1. **`say-once why <id>` does not show a rule; it sets its reason.** Evidence:
   `remember.py:323-347`, `cmd_why` takes `id` and a required `reason` ("Set the reason of a saved
   rule"); `why <id>` alone is an argparse error. The task's "`why`, `list` and the session-start
   reminder show it", the test "`why` shows Marta" and the visible result "`say-once why <id>`
   naming Marta" cannot be met. Where the name is shown: `say-once list` (`_describe` through
   `common.who`, `remember.py:111-113, 361`), the SessionStart reminder (`remember.py:424-460`),
   the scoped-rule context on PreToolUse (`scope.body` through `common.who_labeled`), and the
   managed CLAUDE.md block for a global rule (`store.rule_line`). Change wanted: replace `why` with
   `list` in the test and the visible result ("`say-once list` shows the rule with Marta"), and
   check `list`, SessionStart and one scoped PreToolUse context in the audit.

2. **Cutting before scrubbing can leak part of a secret.** Evidence: the scrub of `said_by_name`
   happens in `store.add` (`store.py:228`, `s(rec["said_by_name"])`, no `max_len`), after
   `cmd_add` builds the fields. If `remember.py` cuts the value at 80 first, a token straddling the
   cut is shortened and may no longer match the scrubber's shapes, so its first part is stored.
   Change wanted: refuse an over-long value with a plain error (exit non-zero, nothing saved)
   instead of cutting it (a name over the cap is not a name), or, if cut, scrub it first with
   `secrets.scrub(value, secrets.load_env_values(ctx.root))` and cut the result. Replace the test
   "an over-long value is cut" accordingly. Note the scrub itself needs no new code: the store
   already does it, and `_scrubbed_rule` scrubs it again on display (`remember.py:120`).

3. **The secret-shaped test value must be built at runtime, and should not depend on the
   secrets lane.** Evidence: `./check` greps every repo file for secret shapes (`check:67-72`), and
   the test files say "Every secret-shaped value is built at runtime". The secrets lane is
   changing `secrets.py` now. Change wanted: tell the executor to build the value at runtime and
   use a shape main already catches and the nested-secret lane does not touch (a `.env` value
   written into the test project is the most stable).

4. **"Absent, byte-identical to main" needs a concrete check.** Change wanted: state it as: with
   the option absent, the saved JSON's `said_by_name` equals `git config user.name` (or "" under
   `SAY_ONCE_TEST_NO_GIT=1`) for `--by person` and "" for `--by claude`, and the existing
   remember/store tests pass unchanged. That is what the gates can see.

5. **Define the `--by claude` refusal order.** `--supersedes` and `--forbid` errors are checked
   before the store is opened; the new check should sit with them, before `common.store(ctx)` and
   before `written.find`, so "nothing saved" holds with no side effect. Also say whether
   `--said-by` with `--by claude` is refused even when empty (it should be; one message).

6. **SKILL.md is pinned by several tests; `allowed-tools` needs no change.** Evidence: the
   `add` pattern `Bash(say-once add *)` already covers the new flag; SKILL.md is read by
   `tests/test_blind_a.py`, `test_s8_skill_supersede.py`, `test_s8_permissions.py` and
   `test_s8_job6.py` (346, 418). Change wanted: none to the task, but name those tests as the ones
   most likely to react to the new line, so a failure there is read, not worked around (no test
   may be loosened).

7. **Private-name ast check.** `tests/test_s8_cli_and_cycles.py` fails when one module uses
   another module's private name. If the executor scrubs or validates in `remember.py`, it must use
   public `secrets.scrub` / `secrets.load_env_values` (as `remember.scrub` already does), not a
   `_` helper of `store` or `secrets`. One line in the task.

8. **Gates are adequate; the e2e is a regression run.** `tests.e2e.test_s1_remember` does not
   exercise `--said-by`; it costs one Sonnet run and proves the SKILL line did not break saving.
   The audit should not cite it as proof of the feature.
