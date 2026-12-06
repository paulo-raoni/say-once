# S8 lane "tidy-scoped": tidy reports a CLAUDE.md line that contradicts a scoped rule naming it, proven live

Read this file first; it is the only source of truth for this lane. If it disagrees with the repo's
CLAUDE.md, name the conflict in your audit, skip that part and report it as blocked.

Planner: Opus 5.5 (claude-opus-5-5), on main at e74ec8a.

## Source

The owner, 2026-12-06, about 06:30 UTC, choosing option (1) of `plan/waiting-for-paulo.md` ("tidy
does not report a CLAUDE.md line against a scoped rule"):

> tidy: (1). Scope it tight:
> - tidy only reports; it never edits CLAUDE.md.
> - A hand line is checked against a scoped rule only when the line names the rule's own command or
>   keyword (here: the line mentions npm and the rule is scoped to npm), so a scoped rule for one
>   folder doesn't flag unrelated lines.
> - The hint after `add` uses the same check, so Claude points at the contradicting line right away.
> - Unit tests for: scoped rule plus contradicting line is reported; scoped rule plus an unrelated
>   line is not; unscoped behaviour unchanged. Mutation-check the new condition.
> Then the tidy-e2e test as I chose in (a).

The owner's earlier choice (a), for the live test `tests/e2e/test_s6_tidy.py`
`test_switch_from_npm_to_pnpm`:

> Branch the CLAUDE.md checks on the active pnpm rule's scope, and for the scoped case assert
> something deterministic: `say-once tidy` reports the hand line "Use npm for installs." as
> contradicting the active pnpm rule, and `say-once block` has no npm line. Keep the marker check for
> an unscoped rule. In the same change, make this test exclude my global CLAUDE.md the way
> test_s8_jobs23 does.

Background, read-only in the main checkout:
- the triage: `/home/raoni/projects/say-once/plan/s8/e2e-triage.md`, section 1;
- the earlier task and its critique: `/home/raoni/projects/say-once/plan/s8/tidy-e2e/`. The critique
  ran the CLI and showed tidy prints "nothing to tidy" for the scoped variants.

## Setup

- **Branch:** `feat/s8-tidy-scoped`, in worktree `.worktrees/tidy-scoped`, from main at e74ec8a or
  later. This file is copied to the worktree root.
- **Audit:** `plan/s8/tidy-scoped/audit.md`, committed. Record the model.
- **Scratch:** only `/tmp/claude-1000/s/210135349012/scratchpad/tidy-scoped-exec/`. Never `git stash`.
- **Owns:** `solution/lib/say_once/tidy.py` (`compare_line`, plus a helper next to it if needed),
  `tests/e2e/test_s6_tidy.py`, and a new `tests/test_s8_tidy_scoped.py`. Nothing else. The
  shared-helpers refactor (refactor-b) is paused until this lane lands; do not touch
  `.worktrees/refactor-b`.

## What main does (tidy.py on e74ec8a)

- `compare_line(rule, text)` (tidy.py:191) returns "repeat" when the texts are the same. It returns
  "contradiction" only when `store_mod.is_global(rule)` (no paths, commands or keywords) and the
  texts contradict.
- Both callers use it: `say-once tidy`'s report and `new_rule_hits` (tidy.py:312, the hint after
  `add`, which loops over `hand_lines(root)` at the end).

## What to build

1. **`compare_line` also returns "contradiction"** for a scoped rule when (a) the hand line names
   one of the rule's own scoped commands or keywords, and (b) the texts contradict.
   - **A command:** a scoped command names the line when the command's first word appears in the
     line as a whole word, case-insensitively.
   - **A keyword:** a scoped keyword names the line when it appears as a whole word,
     case-insensitively.
   - **Plurals:** say whether you accept a plural or other inflection ("install" against
     "installs") and why. Record the decision in the audit. Prefer the exact word, unless a
     variant the models use (`--keyword install --command pnpm` against "Use npm for installs.")
     needs more.
   - **A rule scoped only by paths** is never checked against a hand line.
   - **"repeat"** is unchanged.
2. tidy only reports. Nothing in this lane writes CLAUDE.md. The hint after `add` follows
   automatically, because it calls `compare_line`. Confirm that, and show the hint line from a CLI
   run in the audit.
3. **Unit tests** (`tests/test_s8_tidy_scoped.py`), through `say-once tidy` and `say-once add`, as
   the existing tidy tests do:
   - a rule scoped `--command npm`, "Use pnpm, not npm", with the CLAUDE.md line "Use npm for
     installs.": tidy reports the line, and the hint after `add` names it;
   - the triage's other variants, each with the result the decision in 1 implies;
   - a scoped rule with an unrelated line (for example "Run the linter before commits.", or a
     line about another tool): not reported;
   - a rule scoped only by a path, with a line naming that folder: not reported;
   - an unscoped rule: behaviour unchanged, pinned to today's output.

   Watch the first group fail on main.
4. **Mutation:** write a prediction first. Then drop condition (a), so that a scoped rule is
   checked against every line, and see which tests fail. Revert, and show it is clean.
5. **The live test**, exactly as the owner chose in (a):
   - Keep every check up to and including `npm_lines(self.say_once("block")) == []`.
   - Unscoped active pnpm rule: keep the marker and on-disk block checks as they are.
   - Scoped rule: assert that `say-once tidy` reports the hand line "Use npm for installs." as
     contradicting the active pnpm rule (match the line and the rule id), and that `say-once block`
     has no npm line.
   - Exclude the global CLAUDE.md, as `tests/e2e/test_s8_jobs23.py:59-64` does.
   - Loosen no assertion. Keep the stderr logging.
6. **Live, normal config** (never set CLAUDE_CONFIG_DIR, and never read credentials): run
   `SAY_ONCE_E2E=1 SAY_ONCE_E2E_MODEL=sonnet python3 -B -m unittest tests.e2e.test_s6_tidy` twice,
   and once with opus. Record which branch, scoped or unscoped, each run took.

## Gates

- `python3 -B -m unittest discover -s tests` green, under 60 s.
- `SAY_ONCE_TEST_NO_GIT=1 python3 -B -m unittest discover -s tests` green.
- `tests/run-py39` green.
- `claude plugin validate solution` passes.
- `./check` all PASS.
- Conventional Commits, with no attribution lines.
- Clean tree, and no process left.

## Visible result

The `say-once tidy` output and the hint after `add`, for the npm/pnpm case, in the audit.

---

## Revision 1 (author, after `plan/s8/tidy-scoped/critique.md`; this section wins)

All seven findings are taken. Read the critique at
`/home/raoni/projects/say-once/plan/s8/tidy-scoped/critique.md` (main checkout, read-only).

- **Finding 2:**
  - The Stop hook now blocks once for a scoped contradiction too, through `tidy_pending`. Add the
    unit test the critique describes (a scoped `--command npm` rule, a hand line, PostToolUse,
    then Stop blocks once), and say so in the audit.
  - Run the unscoped test on a store with no scoped rule.
  - The hint after `add` is the PostToolUse hook output, not `add`'s stdout. Take the audit's hint
    line from the hook. Write a new rule helper for the new test file.
- **Findings 3 and 4, the rule "names the line" (replaces build item 1's rule):** using tidy's own
  tokens (`tidy.tokens`):
  - a scoped command names the line when every word of the command is a word of the line, in any
    order;
  - a scoped keyword names the line when every word of the keyword is a word of the line;
  - a word matches a line word that equals it, or equals it plus a trailing "s". No other stemming;
  - a rule scoped only by paths never names a line.

  Add the critique's `npm run build` probe as a not-reported test.
- **Finding 5:** in the live test, a model that scopes the pnpm rule only to pnpm, or words it
  "pnpm instead of npm", gets no report under the owner's rule. Such a run is recorded as a failure,
  with the rule's text and scope. It is never made green by loosening. The "instead of" case being
  read as a repeat is a pre-existing defect, out of scope: name it in the audit. The author takes
  this to the owner.
- **Finding 6:**
  - The not-reported tests use lines that do contradict the text but name no scoped word: "Use
    yarn for the docs site." for a `--command npm` rule, and "Use npm for installs in web/." for a
    rule scoped `--path web/**`.
  - Mutation prediction: with condition (a) dropped, both not-reported tests fail, and the
    reported group and the unscoped test stay green.
- **Finding 7:** step 5's "`say-once block` has no npm line" is the same check already kept at
  test_s6_tidy.py:82. Do not add it twice.

---

## Revision 2 (author, after the executor's live runs; this section wins)

In 2 of 5 live runs the model had already removed "Use npm for installs." from CLAUDE.md, acting on
the plugin's hint. So `say-once tidy` had nothing left to report, and the scoped check failed. The
owner's aim is that the plugin points at the contradicting line, deterministically. The plugin's own
output proves that whatever the model did next.

- **The scoped branch passes when either:**
  - the session's hook output (the stream-json hook events of the second session, from the
    PostToolUse hint after the pnpm rule was saved) names the hand line "Use npm for installs." as
    contradicting the active pnpm rule's id; or
  - `say-once tidy` after the session reports it, as now.

  Assert at least one of the two, and log which one held, and whether the line is still in
  CLAUDE.md.
- `say-once block` still has no npm line. That check is unchanged.
- If neither holds, that is a real failure: the plugin never pointed at the line. Record the rule's
  text and scope.
- Re-run live: sonnet three times, opus once. Record each run's scope, the branch, which proof held
  and whether the line was removed.
- **`git stash`:** do not use it again. The repo's stash stack is shared with other sessions.

---

## Revision 3 (owner, 2026-12-06, about 07:15 UTC; this section wins)

The owner agrees with Revision 2:

> Your test change is right: the plugin naming the line is what we check, and Claude deleting the
> line afterwards is the outcome we want. Make the re-run keep the hint and tidy outputs in the log,
> so any failure can be explained.

And widens the check, small:

> Also flag a hand line when it and the rule's own text share a command name as a whole word (npm
> in "use pnpm instead of npm" and in "Use npm for installs."; pnpm must not match npm). Report
> only, as before. Tests: "pnpm instead of npm" scoped to pnpm flags the npm line; a rule mentioning
> pnpm only does not flag an npm line; an unrelated line is not flagged. Mutation-check the
> whole-word condition. One fix round. If it isn't landed by 20:00 CET, drop it, keep your known
> limit in the README, and move on.

How to build it (author):
- **"A command name"** is a member of tidy's own `ALTERNATIVES` groups (the named tools, such as
  npm, pnpm and yarn). No new word list.
- **The condition:** for a scoped rule, a hand line is reported as a contradiction when both hold:
  - the line and the rule's text share a member of one group, as a whole word, compared through
    `tidy.tokens` (so "pnpm" never matches "npm");
  - the rule's text also names a different member of that same group.

  That is what "pnpm instead of npm" against "Use npm for installs." means, and it keeps "Use npm ci
  in CI" from flagging every npm line.
- **"repeat":** this check runs before the "repeat" answer for a scoped rule, so "Use pnpm instead
  of npm for installs." is reported as a contradiction, not a repeat. Unscoped rules keep today's
  order and output exactly. Pin that.
- **Logging:** every live run writes to stderr the PostToolUse hint lines and the `say-once tidy`
  output, in full, and whether the hand line is still in CLAUDE.md.
- **Tests, added to `tests/test_s8_tidy_scoped.py`:**
  - "Use pnpm instead of npm for installs." scoped `--command pnpm` flags "Use npm for installs.";
  - a rule that mentions pnpm only ("Use pnpm for the docs site.", scoped to pnpm) does not flag an
    npm line;
  - an unrelated line ("Run the linter before commits.") is not flagged;
  - "Use npm ci in CI.", scoped to npm, does not flag "Use npm for installs.".

  Watch the first test fail before the change.
- **Mutation:** write a prediction first. Then replace the whole-word match with a substring match
  ("npm" inside "pnpm"), and see which tests fail. Revert, and show it is clean.
- **Live, normal config:** sonnet three times and opus once, with the logs as above.
- Everything else in Revisions 1 and 2 stands.

---

## Revision 4: the fix round (author, after the landing review in the audit; this section wins)

The review said land, but its finding 1 shows that the shared-command check flags lines that agree
with the rule, and each such flag also sets a Stop block. With "Use pnpm, not npm" scoped to pnpm,
it flags "Run pnpm -r build in CI." and "Never use npm for installs.". The owner's aim was to catch
a contradiction ("report only", with contradicting examples), not to flag agreement. So this round
narrows the check, and keeps every owner test case passing:

1. **The shared-command check does not fire when:**
   - the shared member is the tool the rule's own text chooses (its un-negated member, from tidy's
     `Text` tool detection, the reviewer's "`Text.tools` choice"); or
   - the shared member is negated in the line.

   Add the reviewer's three probes as not-reported tests: "Run pnpm -r build in CI.", "Never use
   npm for installs.", and "Use pnpm for installs." against "Use pnpm instead of npm".
2. **Finding 3:** the new member finder applies the existing "make sure is not the make tool"
   filter, as the rest of tidy does. Add the reviewer's probe ("Make sure to npm run lint..." with
   `--command "npm run"` against "Run npm run build in CI.") as a not-reported test.
3. **Finding 4:** label the logged hook answers accurately.
4. **Every owner case still passes,** above all "pnpm instead of npm" scoped to pnpm flagging "Use
   npm for installs.". Unscoped behaviour stays identical.

Watch each new test fail before the change. Run the gates again. Live: run `tests.e2e.test_s6_tidy`
on sonnet three times and opus once. Record each run's result, and for any failure, the step that
failed and the rule texts. Finding 2 (the model sometimes not superseding the npm rule) is
recorded, not chased. Commit and report. This is the one fix round.
