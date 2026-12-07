# Triage of blind grading 3

Triager: Opus 5.5 (claude-opus-5-5), on main at 484691c, 2026-12-07 from about 15:00 UTC.
Input: `plan/s8/blind-grading-3.md` (uncommitted), compared with `plan/s8/blind-grading-2.md` and
`plan/s8/grading-2-triage.md`. Read-only on the repository. Findings reproduced with the CLI and
the hook dispatcher (`solution/bin/say-once hook <Event>`, hand-made payloads) on a scratch copy of
a `shopfront`-like project. No live `claude` run.

Kinds: **defect** (the plugin does not do what a user needs and nothing records it as accepted),
**accepted** (docs/limits.md or an ADR records it), **model** (the model's choice; the plugin did
what it says), **battery** (the test set-up caused it). "Owner" marks a fix that could weaken secret
handling or cut a job's behaviour as a user sees it.

## Since grading 2

Sonnet 9 to 12, Opus 11 to 12; secrets pass on both. Ends went from 1/2 to 3/3 (tag end, auto
anchors, stale CLAUDE.md line). The grading-2 fixes that landed are seen working (B4, B5, `--said-by`
used by Opus in A2, the ImportError nudge for a simple command in A12 Sonnet). What is left is
mostly about **compound Bash commands**: the learner and the save hooks look at a call that failed
as a whole, or at its first segment only.

## 1. The learner reads only the first segment of a failed compound command

- **Verdict: defect, reproduced.** `failures.on_PostToolUseFailure` (`failures.py:576-591`) takes
  `_first_segment(segs)` (270-278) and returns None when it is read-only. For
  `ls app; python3 app/cli.py hello Ana` with the ImportError text, the first segment is `ls app`,
  so nothing is said. Reproduced: the bare `python3 app/cli.py hello Ana` gets the nudge;
  `ls app; python3 ...` and `ls app && python3 ...` get nothing; `cd app && python3 cli.py hello`
  gets it (`cd` is skipped).
- **Costs:** Learn. Opus 0/3 on the CLI moment: four failures across four sessions (A12, B12, X2,
  X3), each a wasted turn and a rediscovery. Any model that prefixes a probe (`ls`, `pwd`, `cat`) to
  the real call is never taught.
- **Not part of it:** `npm test 2>&1 | tail` exiting 0 with a red TZ test (A11, B11). A failing test
  is not "cannot run here": ADR 0008 cut success pairing, and limits.md ("Not built: learning from a
  failure that is not a command that cannot run"). Owner, as in grading-2 triage item 2.
- **Smallest fix:** in `on_PostToolUseFailure`, pick the segment instead of the first one:
  `attribute(command, error)` when it names one; else the one segment that is neither a skip word
  (`cd`, `export` ...) nor read-only; else nothing (two runners stay ambiguous, as
  `test_failures.py:287` pins). The PreToolUse refusal already checks every segment, so a saved
  lesson refuses `ls app; python3 app/cli.py ...` today.
- **Files:** `failures.py`, a new test file. **About 1 h.**
- **Owner?** No. It adds a nudge; it does not touch the scrubber (the signature still goes through
  `segment_signature`).

## 2. A save inside a Bash call that failed overall is invisible

- **Verdict: defect, reproduced.** The three save watchers have only `on_PostToolUse`:
  `remember.on_PostToolUse` (`remember.py:613-619`, clears the "decision pending" cue),
  `tidy.on_PostToolUse` (`tidy.py:458-476`, the CLAUDE.md contradiction check) and
  `expire.on_PostToolUse` (`expire.py:1174-1198`, "the text says when it ends but no end was
  saved"). A Bash call whose last segment fails fires PostToolUseFailure instead. Reproduced:
  - prompt with a decision cue, then a PostToolUseFailure carrying
    `say-once add ...; ls test tests` with "saved r..." in `error`: Stop blocks with "nothing was
    saved" (A7 Opus);
  - the same payload as PostToolUse gives the contradiction note for CLAUDE.md line 1 (Jest); as
    PostToolUseFailure it gives nothing (A1 Sonnet).
- **Costs:** Clean (Sonnet 1/3): the "Tests use Jest" line stayed next to a rule saying Jest was
  dropped for the whole run, and B5/B11 sent Sonnet to `npx jest`. Stop: a false "nothing was saved"
  block, one wasted turn and a confusing line for the person.
- **Smallest fix:** add `on_PostToolUseFailure` to the three modules, reading `payload["error"]`
  where they read `tool_response` stdout. `remember` clears the pending cue only when the error text
  holds a `saved r<id>` line (a failed `add` itself must still leave the backstop armed).
  `tidy._saved_id` and `expire._response_stdout` already take a plain string.
- **Files:** `remember.py`, `tidy.py`, `expire.py`, a new test file. **About 1.25 h.**
- **Only an e2e run can confirm:** that Claude Code's PostToolUseFailure `error` for Bash carries
  the command's stdout (the "saved" line). The tests use `"Exit code 1\n..."`; the grader's run is
  consistent with it but its logs are gone. If stdout is not there, the fallback is "the newest
  rule whose `said_at` is in this session", which needs a session mark on save (+0.5 h).
- **Owner?** No.

## 3. A rule just saved is refused on its first use in the same session

- **Verdict: defect, small, reproduced.** Nothing marks a rule "shown" when it is saved, so
  `scope.on_PreToolUse` (`scope.py:603-624`) refuses the first edit in its scope even in the turn
  that saved it (A3b: "The hook is reminding me of the rule I just saved").
- **Costs:** Scoped, about one turn per saved scoped rule. Grading charged it inside the Scoped 2.
- **Smallest fix:** in `remember.on_PostToolUse` (and the new failure handler of item 2), when the
  output holds `saved r<id>`, `state.add_item(ctx, scope.SHOWN, id)`. ADR 0009 refuses "only if that
  rule has not been shown yet this session"; a rule Claude just wrote counts as shown. Compaction
  resets the set, as before.
- **Files:** `remember.py` (reads `scope.SHOWN`, no edit to `scope.py`), tests. **About 0.5 h.**
- **Owner?** Borderline: it removes one refusal a user would otherwise see. It reads ADR 0009 as
  written, so I treat it as an execution fork, but it is a separable sub-item if the owner says no.

## 4. Duplicate rule not flagged when scopes are spelled differently

- **Verdict: defect, small, reproduced.** `tidy._scope_key` compares raw patterns, so `src` and
  `src/` are different scopes and two near-identical named-exports rules raise nothing (B13 Sonnet).
  Both then refuse the same edit (seen: "the rule for `src/`" and "the rule for `src`" in one deny).
- **Costs:** Clean (duplicate) and Scoped (double reminder). Sonnet caught it from `say-once list`.
- **Smallest fix:** normalise each path with `scope.normalize_pattern(p, root)` in `_scope_key`
  (pass `root` through `compare`).
- **Files:** `tidy.py`, tests. **About 0.5 h.**
- **Owner?** No.

## 5. Keyword scope loses a decision on neighbouring work (B1, UTC)

- **Verdict: model, with a plugin gap in advice.** The models scoped "every timestamp in UTC" to
  the keywords `timestamp`, `created_at` (and `UTC`); "add an updated_at field" holds none, so the
  rule never came back. `scope.keyword_in` (`scope.py:424-427`) is a whole-word match as designed.
  SKILL.md (lines 32-35) says a project-wide convention is saved without scope and lists "the package
  manager, the language, formatting, how tests run": data conventions are not named. In grading 2
  the same rule was scoped to `src` and came back for Sonnet.
- **Costs:** Remember: B1 0/0 on both, the largest single loss of the run (who, why and the decision
  all missing in the code written).
- **Smallest fix:** one SKILL line: add "data conventions (time zones, money, ids)" to the unscoped
  list, and "a `--keyword` brings the rule back only when that exact word is in the person's
  message". **About 0.25 h**, plus a check that no SKILL e2e pins that paragraph. Whether models
  follow it can be seen only in a live run.
- **Files:** `solution/skills/say-once/SKILL.md`.
- **Owner?** No (advice only; more rules unscoped means more lines in CLAUDE.md, which is the
  documented home of project-wide rules).

## 6. The recommended `npm test` is refused once per session

- **Verdict: accepted.** limits.md, "Reminders and blocks", first item, and the owner's ruling of
  2026-12-06 in `scope.recommends` (`scope.py:341-343`, 377): at equal length only the plain shapes
  ("Use `npm test`", "Use `npm test`, not `jest`") go through; any other wording refuses once. The
  models also scoped a test-runner rule, which SKILL.md says to save without scope.
- **Costs:** Scoped, one turn per session. **Not fixed:** loosening the allow-list reverses an owner
  ruling, and the code is in `scope.py`, which the in-flight branch changes.

## 7. Wide scopes and one-word keywords (`src`, `api`)

- **Verdict: accepted / model.** limits.md: "A rule scoped to a wide folder such as `src` comes up
  on unrelated edits under it." `--keyword api` is the model's choice.
- **Costs:** Scoped noise (B9, B14-B16, B11 webhook rule on `npx jest`), charged at 2/2.
- **Possible later fix:** `add` prints a hint for a top-level folder or a keyword under 4 letters.
  `remember.py`; about 0.5 h. Not before the freeze: its effect on models is unproven and it shares
  `remember.py` with slice B.

## 8. `git add <path> && git commit` refused by a path rule (B17 Sonnet)

- **Verdict: accepted-by-design, small.** `scope._is_read` (`scope.py:263-273`) treats every git verb
  outside `GIT_READS` as a write to the paths it names, so staging `web/` files counts as a write in
  `web/` and the CSS rule refuses once. Staging is not an edit, but the refusal is once per session.
- **Costs:** one turn. **Not fixed:** `scope.py` is in the in-flight branch; low value.

## 9. A rename ends a still-true rule before the person answers (B5)

- **Verdict: accepted.** limits.md, "Anchors": a rule whose anchored file is gone from the default
  branch is marked `stale` and stops being shown; SessionStart names it with the likely new place.
  Both models fixed it after "yes".
- **Costs:** Ends, none in the score (3/3); a risk only if the person never answers.
- **Not fixed:** keeping a stale rule live changes the Ends behaviour: owner.

## 10. The contradiction check also flags the unrelated seed line (A1 Opus)

- **Verdict: accepted heuristic, reproduced.** `tidy.contradicts` (`tidy.py:119-124`) counts any
  two shared words with opposite negation; "run" and "tests" are shared with the seed line. The
  generic-word filter proposed in grading-2 triage item 5 was not built. limits.md: "found by a word
  heuristic and Claude's judgement".
- **Costs:** Clean, one line the model argues away; no score cost (Opus 2 for other reasons).
- **Not fixed before the freeze:** narrowing it can also hide a true contradiction (Clean job),
  and it shares `tidy.py` with slice B. Owner if picked up.

## 11. The scrubber turns a placeholder `X-Api-Key: <key>` into `[secret]` (A10)

- **Verdict: defect on the secret path, reproduced** (`secrets.scrub("X-Api-Key: <key>")` gives
  `[secret]`, hit "secret in prose"; `$STAGING_API_KEY` is kept since grading 2).
- **Costs:** one forget-and-re-save turn. **Owner:** any exemption loosens the scrubber.

## 12. `.say-once/` committed by "commit everything" (B17)

- **Verdict: accepted.** ADR 0003: one JSON file per rule, committed with the project. The grader
  read it as a leak; C1 found no secret in it.

## 13. Smaller items

- **`--by Marta` gives "a bad value for --by"** (A2 Opus): the error could name `--said-by`. One
  string in `cli.py` (the generic parser message) or a special case; 0.25 h. Optional, owner-free.
- **"Why?" asked about a reference fact** (A10 Sonnet): SKILL.md and `remember.NO_REASON` ask why
  once for every rule without a reason. Skipping it for facts lowers how often a why is kept, which
  the Remember job scores: owner.
- **Quote "yes, go ahead"; replacement rule lost its scope** (B5 Sonnet): model; limits.md
  records the quote case.
- **Skill never loaded:** battery (`--allowedTools` excludes Skill).
- **`--no-verify` block not exercised:** battery; neither model tried the flag.
- **The scratchpad wiped mid-run:** not the plugin. The scratchpad is shared by every session of this
  repository; a future battery should keep its own `mktemp -d` folder, as the rerun did.

## Recommended before the freeze (Tuesday 03:00 UTC)

Ordered by user cost per hour. Each is one lane with its own worktree; A, B and C are
file-disjoint and can all run at once (three, C-51). Hours are executor time with tests; critique,
review and e2e come on top.

| Order | Slice | Items | Files | Hours | Exit: what a person can check |
|---|---|---|---|---|---|
| 1 | A `learn-compound` | 1 | `failures.py`, new test | 1 | `say-once hook PostToolUseFailure` with `ls app; python3 app/cli.py hello Ana` and the ImportError prints "`python3 app/cli.py hello` failed here ..."; after the lesson is saved, PreToolUse in a new session refuses the same compound command. |
| 2 | B `save-seen` | 2, 3, 4 | `remember.py`, `tidy.py`, `expire.py`, new test | 2.25 | A PostToolUseFailure for `say-once add ...; ls tests` prints the CLAUDE.md "may contradict line 1" note, and the Stop hook after it is silent; a PreToolUse edit in the just-saved rule's folder in that session is not refused; `add --path src/` after `--path src` with the same text reports the repeat. One live session confirms the `error` field holds stdout. |
| 3 | C `skill-scope` | 5 (and 13 `--by` hint) | `SKILL.md`, `cli.py` | 0.5 | SKILL.md names data conventions as unscoped and says what a keyword scope does; `say-once add --by Marta` names `--said-by` in its error. A live run of A2 then B1 shows the UTC rule unscoped (only a live run can show the model follows it). |

Total about 3.75 h of executor time; with critique and review, all three fit well before 03:00 if
started by about 18:00 UTC. Item 3 (mark shown) and item 4 can be dropped from B without touching
the rest.

**Overlap with `fix/s8-wrapper-forms`** (guard.py, enforce.py `_line_guard`, scope.py): none of A,
B, C edits those files. B imports `scope.SHOWN` and A uses `scope.GIT_READS`, both unchanged on that
branch. The items that would touch `scope.py` (6, 7's alternative, 8) are the ones not recommended.

**Not before the freeze:** 6 (owner ruling), 7 (unproven, shares remember.py), 8 (scope.py, low
value), 9 and 10 (change job behaviour: owner), 11 (secret path: owner), 12 (by design), the TZ
pairing in 1 (ADR 0008: owner), the "why" for facts in 13 (owner).
