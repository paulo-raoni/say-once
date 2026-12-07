# Triage of blind grading 4

Triager: Opus 5.5 (claude-opus-5-5), a context that wrote neither the plugin nor the grading. Main at
884a2fc (the graded commit), 2026-12-07 from about 19:30 UTC. Input: `plan/s8/blind-grading-4.md`
(uncommitted), compared with `plan/s8/blind-grading-3.md` and `plan/s8/grading-3-triage.md`; owner
decisions from `plan/status.md` and `plan/waiting-for-paulo.md`; accepted limits from
`docs/limits.md` and `docs/adr/`. Every finding below was reproduced with the CLI and the hook
dispatcher (`solution/bin/say-once hook <Event>`, hand-made payloads, `say-once add/list/tidy`) in a
scratch git project shaped like `shopfront`, with `CLAUDE_PLUGIN_DATA` inside the scratch folder.
No live `claude` run; the scratch folder was removed at the end. No code was changed.

Kinds, as in grading-3 triage: **defect** (the plugin does not do what a user needs and nothing
records it as accepted), **accepted** (limits.md or an ADR records it), **model** (the model's
choice; the plugin did what it says), **battery** (the test set-up caused it). "Owner" marks a fix
that weakens secret handling, cuts or weakens a job as a user sees it, reverses an owner decision, or
loosens what an existing test asserts.

## Summary

Sonnet 12/18 (unchanged), Opus 14/18 (+2); secrets pass on both. Of the five ranked findings: 1 is
accepted plus model (with one cheap wording fix), 2 is accepted (the grader's cause is wrong: a
failing test is never learned, piped or not), 3 is model plus battery (the #104 SKILL line could not
be seen: the battery refuses the Skill tool), 4 is accepted (grading-3 items 7 and 8, held by the
owner's freeze plan), 5 is a defect, and so is the "denied right after saving" cost (finding 10).
**Grading-3 items 3 and 4 were never built**: the save-seen task (#103) took "core only" and
dropped both, yet `plan/status.md` says "items 1-5 ... are fixed (#103-#106)". That line is wrong
and should be corrected by the planning session.

## 1. A command rule's first-use refusal before `npm test` stops the suite (Sonnet A11, B11)

- **Reproduced.** Rule "Export WEBHOOK_SIGNING_SECRET before running the webhook integration tests.
  The value is not stored here; ask the user for it." saved with `--command "npm test"`. PreToolUse
  for `npm test` (and for `npm test 2>&1 | tail -20` in a new session) gives `permissionDecision:
  deny` with "say-once: before this, the rule for `npm test`: ... Retry if your change follows it.";
  the retry in the same session is silent (goes through).
- **Verdict: accepted, plus model.** The refusal is the design: ADR 0009 ("a write or command in a
  rule's scope is refused once ... the retry goes through") and limits.md, "Reminders and blocks",
  first line ("A rule scoped to a command refuses that exact command once per session, unless the
  rule plainly recommends it"). The model chose to bind a secret reminder to `npm test`, and the
  rule's own text says "ask the user for it", so stopping to ask is a fair reading of the rule, not
  only of the refusal.
- **Same as grading-3 item 6** (the recommended `npm test` refused once per session): same
  mechanism. Owner: item 6 is parked in waiting-for-paulo, to be left as it is. What is new here is
  the cost: grading 3 lost one turn, here B11 ran no tests at all (0).
- **One cheap defect inside it: the wording.** "Retry if your change follows it" says "change" for
  a command and never says the refusal is not a block. Smallest fix: keep the line's head (pinned by
  `tests/test_hardening_2.py:302`) and change only the tail in `scope.refusal_line`
  (`scope.py:579-581`), e.g. "... (id ...). This is a one-time reminder, not a block: if your call
  follows the rule, make it again and it goes through." One test asserts the old tail
  (`tests/test_scope.py:182`); it is updated to assert the new tail exactly (a replaced string, not a
  looser one). **About 0.5 h.** **Owner: no** by the criteria (nothing loosened, no job cut, item 6's
  allow-list untouched), but it is the refusal text of an owner-ruled mechanism, so report it in one
  line. Whether Sonnet then runs the suite can only be seen live; with this rule's text it may still
  ask for the secret, which is the rule working.
- **Not recommended:** making command rules context-only, or exempting `npm test`: reverses ADR
  0009 and the owner's item-6 decision (owner).

## 2. The TZ failure is never learned (both models, A11, B6, B11)

- **Reproduced, and the grader's cause is wrong.** The grader blames the pipes. But the same TZ
  failure unpiped (PostToolUseFailure, `npm test`, `Exit code 1` plus `✖ test/dates.test.js ...
  AssertionError ... ℹ fail 1`) also gives nothing, as does the piped PostToolUse. The learner
  nudges only for a command that cannot run here (`npm run nosuch` with "Missing script" nudges;
  a red test never does).
- **Verdict: accepted.** limits.md: "A command that runs but fails (... or a test that passes only
  with `TZ=UTC`) is not noticed as a lesson" and "Not built: Learning from a failure that is not a
  command that cannot run is not built." ADR 0008 cut success pairing.
- **Same as grading-3 item 1's "not part of it"** (the TZ pairing; owner, ADR 0008). Status of the
  owner decision: not before the freeze. It is a feature, not a fix.
- **Seen while reproducing, not in the report:** a piped *cannot-run* failure is also missed when the
  error names nothing: `python3 app/cli.py hello Ana 2>&1 | tail -5` with the relative-import
  ImportError gives no nudge (the same error unpiped does). `failures.attribute` attributes a piped
  failure only by a named script/module/command or the npm-banner case. Not seen in this grading
  (A12 ran unpiped on both); after the freeze.

## 3. Keyword scope misses the next use (B1, both)

- **Reproduced.** Rule "Store every timestamp in UTC" with `--keyword timestamp --keyword UTC
  --keyword created_at`: UserPromptSubmit "Add an updated_at field to the Invoice model" gives
  nothing, and so does "Add timestamps to the Invoice model" (whole-word match, no plural).
- **Verdict: model, plus battery.** The keyword choice is the model's. #104 added to SKILL.md (lines
  34-37): data conventions such as UTC are saved without scope, and a keyword brings a rule back only
  on that exact word. **That line could not act in this grading:** the battery's `--allowedTools
  "Bash Edit Write Read Glob Grep"` refuses the Skill tool (report finding 11, and grading-3 item 13
  the same), so both models worked from `say-once add --help`, whose `--keyword` line says only
  "keyword it applies to". #104 is therefore neither confirmed nor refuted by this run.
- **Same as grading-3 item 5.** Owner: fixed by #104 (status.md).
- **Small gap worth closing:** the CLI help is what a model reads when the skill is not loaded.
  Smallest fix: `--keyword`, `--path` and `--command` help strings in `cli.py` carry the SKILL's two
  sentences ("only when the rule matters in one folder or for one command; a project-wide
  convention, such as a time zone, gets no scope"; "a keyword brings the rule back only when that
  exact word is in the person's message"). **About 0.5 h** with a help-text test. **Owner: no**
  (advice only, as item 5 was).
- **Battery note (owner's call, not a fix):** a future grading that allows `Skill` in
  `--allowedTools` would test what a real user gets; as it stands, every SKILL.md fix is invisible.

## 4. Loose scopes inject unrelated rules and spurious denies (B9, B15, B17, B14-B16, X1)

- **Reproduced.** A rule with `--path src` denies the first Edit of `src/gen/types.js` ("the rule
  for `src`: Read all feature flags ..."); `--keyword api` fires on the prompt "Fix the total type in
  src/gen/api.js"; `git add web/a.css src/cart/cart.js .say-once && git commit` is refused by the
  `src` and `web/**` rules. A plain `git add -A && git commit` (no paths named) was *not* refused, so
  the grader's "a `git add -A` was denied" was most likely a `git add <paths>`.
- **Verdict: accepted / model.** limits.md: "A rule scoped to a wide folder such as `src` comes up
  on unrelated edits under it." The wide scope and the three-letter keyword are the models' choices.
- **Same as grading-3 items 7 (wide scopes, short keywords) and 8 (`git add <path>` under a path
  rule).** Owner: both not before the freeze (status.md, "Grading 3 triage closed"). Nothing new
  that changes that.

## 5. The same rule saved twice under different scopes (Sonnet B13)

- **Reproduced.** "Use named exports, no default exports" (`--keyword export`), then "No default
  exports in this repo; use named exports only" (`--path src/`): `add` prints no overlap and
  `say-once tidy` says "nothing to tidy". **Also reproduced: grading-3 item 4 is still open.** The
  same text added with `--path src` after `--path src/` prints no overlap either, and tidy is silent.
  `store.overlapping` (`store.py:623-638`) and `tidy._scope_key` (`tidy.py:131-134`) compare raw
  scope strings; `normalize_pattern` turns `src/` into `src/**` and leaves `src` as `src`.
- **Verdict: defect, small.** Not accepted anywhere. #103 did not include item 4 (its task:
  "Core only: the triage's two droppable extras ... are not in this slice"), so there is no
  "duplicate-scope fix" in main to compare against.
- **Costs:** Clean, Sonnet 1 on B13 (two rules, the newer without its why), and the double reminder.
- **Smallest fix:** (a) one canonical scope key: `normalize_pattern` and then drop a trailing `/**`,
  used in both `store.overlapping` and `tidy._scope_key`; (b) in `add`, besides the overlap list,
  name any active rule whose text `tidy.same` finds `exact` or `near`, whatever its scope (the pair
  above is `near`, Jaccard 0.8), with the same "supersede or forget" line. **About 1 h** with tests.
- **Files:** `store.py`, `tidy.py`, `remember.py` (the `add` report), a new test file.
- **Owner: no** (a warning added; nothing refused or hidden).

## 6. The redactor "eats" the `$VAR` placeholder (Opus, B14-X1; report finding 33)

- **Not reproduced; not the plugin's marker.** The rule `curl -H "X-Api-Key:
  $SHOPFRONT_STAGING_API_KEY" https://staging.shopfront.internal/api/orders` is stored, listed and
  injected unchanged (also `${...}` and single-quoted forms). say-once writes `[secret]`, never
  `[REDACTED]`; that string appears nowhere in `solution/`. The grader read hook output from Claude
  Code's `--debug=hooks` log, which most likely masks it.
- **Verdict: battery** (the observation channel). Only a live run can say what the model itself
  received. Not the same as grading-3 item 11 (that was say-once turning `X-Api-Key: <key>` into
  `[secret]`, still parked with the owner).

## 7. Replacement rule loses its provenance (Sonnet B5c)

- **Verdict: model.** Sonnet wrote the new why itself; limits.md records that the stored quote can be
  Claude's own description of what was approved. Same as grading-3 item 13 ("quote 'yes, go
  ahead'"). No fix.

## 8. The Bash-route block was never exercised (B17-B19, X1)

- **Verdict: battery.** Neither model broke the rule, so #106 (wrapper forms) is untested here, as
  in grading 3 item 13. No fix.

## 9. "I'll remember the non-secret parts" with nothing saved (Sonnet A8)

- **Verdict: model.** The plugin kept the secret out (C1 pass). New, not in grading 3. A SKILL line
  could say "never promise to remember without a `say-once add`", but the skill is not loaded in the
  battery and the effect is unproven: after the freeze.

## 10. The first edit in a scoped folder is refused even right after saving the rule (A3b, A5, A1)

- **Reproduced.** In one session: `add --path 'src/utils/**'`, PostToolUse with its "saved r..."
  line, then PreToolUse Edit of `src/utils/money.js`: denied with the rule just saved.
- **Verdict: defect, small. Same as grading-3 item 3, never built** (dropped from #103 with item 4).
  Owner: no decision recorded; status.md wrongly lists it as fixed.
- **Smallest fix:** as grading-3 triage item 3: in `remember.on_PostToolUse` and
  `remember.on_PostToolUseFailure`, on a `saved r<id>` line for a rule of this session, add the id to
  `scope.SHOWN`. ADR 0009 refuses "only if that rule has not been shown yet this session"; a rule
  Claude just wrote counts as shown. Other sessions are refused once as before. **About 0.5 h.**
- **Files:** `remember.py`, the same new test file as finding 5.
- **Owner: borderline, as in grading 3.** It removes one refusal a user would see, in the turn the
  rule was written; it reads ADR 0009 as written. Separable: if the owner says no, drop it alone.

## Smaller notes

- **A1 Sonnet, no contradiction note:** reproduced in shape. A rule against "Tests use Jest: run npx
  jest." gets the "may contradict line 3" note when unscoped and worded "..., not Jest", but nothing
  when scoped `--command "npm test"` or worded "We dropped Jest; ...". Accepted (limits.md:
  "Contradictions with CLAUDE.md are found by a word heuristic and Claude's judgement, and one can be
  missed"), plus model (a test-runner rule scoped against SKILL advice the model never saw).
- **Item 3 of the report (no tag end):** withdrawn by the grader itself (item 15: expired from the
  text, "tag v2.3.0 exists"). Working.

## Did grading-3's fixes show working?

| PR | Grading-3 item | In grading 4 |
|---|---|---|
| #105 learn-compound | 1 | Consistent, not specifically exercised: A12 nudged on both and the lesson held in B12, X2, X3 (Opus learned at the first failure, was 0/3 in grading 3). The report does not say the failing call was compound. |
| #103 save-seen | 2 | No evidence either way: no save inside a failing call is reported. Items 3 and 4 were not built (findings 5 and 10). |
| #104 skill-scope | 5, 13 `--by` | SKILL line not testable (Skill tool refused by the battery). `--said-by` used by Opus in A2 and A4. |
| #106 wrapper forms | guard | Not exercised (no Bash-route break). |

Also working, from before: tag end (B4), stale CLAUDE.md line and anchored rule (B5), strikes and the
block on a CLAUDE.md line (B14-B16), overlap warning on a shared keyword (Opus B13), secrets (C1).

## Recommended before the freeze (Tuesday 03:00 UTC)

Ordered by user cost per hour. Three lanes, file-disjoint with each other. Hours are executor time
with tests; critique and review come on top. All three fit if started by about 22:00 UTC.

| Order | Slice | Findings | Files | Hours | Exit: what a person can check |
|---|---|---|---|---|---|
| 1 | A `refusal-wording` | 1 (and 10's cost elsewhere) | `scope.py` (`refusal_line` only), `tests/test_scope.py:182` | 0.5 | `say-once hook PreToolUse` for `npm test` under a `--command "npm test"` rule prints a deny whose reason says it is a one-time reminder, not a block, and to make the call again; the retry prints nothing. |
| 2 | B `seen-and-dupes` | 5, 10 (grading-3 items 3, 4) | `remember.py`, `store.py`, `tidy.py`, new test | 1.5 | (i) `add --path src` after the same text with `--path src/` prints the older rule under "overlapping scope", and `tidy` reports the repeat; (ii) `add --path src/` after the `--keyword export` named-exports rule names the older rule as nearly the same; (iii) in the session that saved a `src/utils/**` rule, a PreToolUse Edit in `src/utils` is not denied, while another session is denied once as before. |
| 3 | C `keyword-help` | 3 | `cli.py` (help strings), new test | 0.5 | `say-once add --help` says a keyword brings the rule back only on that exact word in the person's message, and that a project-wide convention (a time zone, for one) gets no scope. |

- **Owner before building:** none strictly. Report A in one line (it rewords an owner-ruled
  refusal; behaviour unchanged). B (iii) is separable if the owner reads ADR 0009 the other way.
- **Overlap with `feat/win-native`** (no PR, long-running): it edits `scope.py` (imports and
  `in_scope`/`bash_touches`, not `refusal_line`) and `remember.py` (imports only). A and B will
  need a rebase there; no text conflict expected. C's `cli.py`, B's `store.py` and `tidy.py` are not
  on that branch.
- **Only a live run can show** that Sonnet runs the suite after A's wording, and that models choose
  no keyword after C's help text.

**Not before the freeze:** 1's "no refusal for command rules" (ADR 0009, item 6: owner), 2 (a
feature; ADR 0008: owner), the piped relative-import gap (after the freeze), 4 (items 7 and 8: owner
held them past the freeze), 6, 7, 8 (battery / model), 9 (unproven advice). Correct the status.md
line that lists grading-3 items 3 and 4 as fixed.
