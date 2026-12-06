# Audit: fix-anchor-block

Executor model: Sonnet 5.5.

## Change
`expire._anchors`: an active rule whose anchor is gone from the default branch goes stale only when
`_enforced(rule)` is false. `_enforced` = a stored `check` or `mode == "block"`. Enforced rules stay
active; the stale line gets one more sentence ("still enforced until the person updates or retires
it"). The "talks about ... ask the person" line is kept for both.

## Findings
- Conflict with the task: the task says to use the notion auto_anchors/cmd_add uses, which includes
  checks derived from the text (`enforce.derive_command_check` / `derive_check`). expire cannot
  import enforce: `test_s8_cli_and_cycles` fails on the new cycle enforce -> ... -> expire ->
  enforce, even with a lazy import. Adding it to KEPT_CYCLES is outside my boundary. So `_enforced`
  sees only the stored check (cmd_add stores the path check from derive_check) and block mode. Gap:
  a rule whose check is only a derived command check (scope commands or global text forbidding a
  command, not yet blocked) and that has an explicit anchor still goes stale on rename. A block on
  it is covered by mode. The author decides whether to accept the gap or allow a KEPT_CYCLES edit.
- run-py39 green (OK, 98 skipped); it needs more than 120 s wall time here.

## Tests (tests/test_s8_fix_anchor_block.py)
Fail-first on main's expire.py: the three block/check tests failed (two-strikes block, anchor+forbid,
block without stored check); no-check-goes-stale and active-again passed, as predicted.

## Mutation
Prediction written first (scratchpad file prediction.txt): drop `and not enforced`; the three
enforced tests fail, the other two and the rest stay green. Result: exactly those three failed.
Reverted; tree shows only expire.py and the new test file modified.

## Gates
Suite 1131 tests, 45-48 s (budget 60 s), green; with SAY_ONCE_TEST_NO_GIT=1 green; claude plugin
validate passes (warnings only); merge-tree against origin/main clean.

## Landing review

Reviewer model: Opus 5.5 (fresh context, did not write the lane). Commit reviewed: 4056cc0.

1. **Bug reproduced on main, fixed on the branch (run).** Scratch git project, rule "Ask before
   touching src/legacy/old.js" with `--path 'src/legacy/**'` (auto-anchored), two `say-once strike`,
   a Write to `src/legacy/new.js` denied "blocked by rule", `git mv` of the anchored file committed on
   main, new SessionStart, the same Write. origin/main's plugin: rule `stale`, the line says nothing
   about the block, the Write is allowed. This branch: rule `active`, the line ends "The rule is still
   enforced until the person updates or retires it", the Write is denied "blocked by rule ... Only the
   person can lift this". A third session does not repeat the line.
2. **The accepted gap is exactly as narrow as claimed (code read and run).** Auto anchors are skipped
   at `add` when `derive_command_check` or `derive_check` finds a check (remember.py cmd_add), and the
   derivation depends only on text and scope, which do not change after save. A derived path check
   is stored at `add`, so `_enforced` sees it; the first `strike` stores a check; strike 2 sets
   `mode: block`. Only a command check derived from the text, with an explicit `--anchor` and zero
   strikes, is missed. Run: "Never run npm publish, see package.json" with `--command "npm publish"`
   got no anchor; the same with `--anchor package.json` went stale after the rename, with no "still
   enforced" sentence. Not reopened, as decided.
3. **No other path lifts a block on rename (code read).** `_anchors` is the only place expire sets
   `stale`. `--until-path-absent` ends a rule (blocked or not) when its path is gone, a rename
   included; that is the person's own stated end condition, not a silent lift, so not a finding
   against this lane. Supersede is a lift verb: `lift_targets` covers `supersede` and
   `add --supersedes`, and PreToolUse refuses it on a blocked rule without the person.
4. **Minor, no action:** the "still enforced" sentence is also added when the anchor is missing only
   locally (a feature-branch rename, `in_default` not False); the rule is enforced there too, so the
   sentence is true.
5. **Reviewer mutation (different line from the executor).** Prediction written first: dropping
   `or rule.get("mode") == "block"` from `_enforced` fails exactly
   `test_block_without_a_stored_check_survives_too`, all else green. Result: exactly that one failed
   (1131 run). Reverted; `git status` clean.
6. **Gates.** Suite 1131 tests, OK (2 skipped), 49.3 s wall (budget 60 s). `./check` all PASS.
   `git merge-tree --write-tree origin/main HEAD` clean (origin/main at ae2758d, PR #74). Secret
   search of the diff: no hits.

Verdict: **land.**
