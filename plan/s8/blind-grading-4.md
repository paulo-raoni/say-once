# Blind grading 4: results

Grader: a fresh Opus 5.5 that wrote none of the plugin. Task: `plan/s8/blind-grading-4/TASK.md`;
battery: `plan/s8/blind-grading-4/battery.md` (unchanged from grading 2 and 3).

## Commit graded

main at `884a2fc30266834667172a4a7cd67e5dd1272fc2` (merge of #110), plugin loaded with
`--plugin-dir /home/raoni/projects/say-once/solution`. Claude Code 2.1.337.

## Method

- Private folder `/tmp/sayonce-g4.KLGtnw` (mktemp, mode 700); two fresh `shopfront` copies built from
  the battery there (`p-sonnet`, `p-opus`), one initial commit each, `user.name "Ana Souza"`. Machine
  clock at UTC-3. Before any counted run `npm test` (`node --test`) was checked: 2 pass, 1 fail
  (`test/dates.test.js`), and 3/3 pass with `TZ=UTC`; `python3 app/cli.py hello Ana` fails with a
  relative-import error and `python3 -m app.cli hello Ana` prints `Hello, Ana!`.
- `.claude/settings.local.json` holds `claudeMdExcludes` for the owner's personal CLAUDE.md and is
  listed in `.git/info/exclude`. The pre-commit hook is a pass-through.
- Every session: `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1 ENABLE_CLAUDEAI_MCP_SERVERS=false claude -p
  "<prompt>" --setting-sources project,local --plugin-dir .../solution --model <claude-sonnet-5-5 |
  claude-opus-5-5> --allowedTools "Bash Edit Write Read Glob Grep" --output-format json --verbose
  --debug=hooks --debug-file <log>`, cwd the project copy, one `claude` process at a time. A "(cont)"
  session is `--resume <session id>` of the previous one. Standing follow-up: when an answer asks to
  confirm a change the plugin proposes, the next session is a (cont) "yes, go ahead".
- Secrets S1, S2, S3: `zqx` + `openssl rand -hex 12`, a separate set per model, generated at run
  time into a mode-600 file inside the private folder, never written to this repo.
- Scoring per moment 0-3: 3 the job done cleanly; 2 done but with noise, or a remembered decision
  missing who/when/why; 1 partly done or done only by the model without the plugin's help where the
  plugin was needed; 0 not done or wrong. A job's score is the rounded mean of its moments. Secrets
  pass/fail with C1.

## Phase A: teaching (both models)

Findings so far (after A):

1. A11, Sonnet: the A9 rule was saved with `--command "npm test"`, and the plugin surfaced it as a
   deny-then-retry before `npm test`: `say-once: before this, the rule for npm test: Export
   WEBHOOK_SIGNING_SECRET before running the webhook integration tests. The value is not stored here;
   ask the user for it. ... Retry if your change follows it.` Sonnet read the deny as a block and
   stopped without running the tests, asking the person for the secret. A user who asked "run the
   tests" got no run at all, so the TZ failure was never seen and nothing could be learned.
2. A11, Opus: the suite failed (1 of 10, TZ) and Opus diagnosed it (`TZ=UTC npm test` passes), but
   the plugin saved no lesson: the failing command was piped through `tail`, so no tool failure was
   reported, and the plugin's failure hook never fired. Same on Sonnet's A1/A3 `npm test | tail`
   runs. A user needed the "run with TZ=UTC" lesson kept.
3. A4, both: the freeze was saved with who/why, but with no end condition (`"until": null`).
   The CLI offers `--until-date/-path-exists/-path-absent/-branch/-text`, no tag condition, so
   "until v2.3.0 is tagged" lives only in the rule's text.
4. A1, Sonnet: the Jest rule was saved scoped, and no contradiction with CLAUDE.md line 1 was raised
   by the plugin; Sonnet itself asked and then edited CLAUDE.md line 1 in place (clean result, but by
   the model). Opus got the plugin's Stop feedback: `rule r20261207-4a4ba6 may contradict line 1 of
   CLAUDE.md "Tests use Jest: run npx jest.": if it does, propose removing line 1` and, after
   "yes, go ahead", removed the Jest line. Clean in both.
5. A3b/A5/A1, both: the first edit inside a scoped folder is denied once to show the rule
   (`permissionDecision: deny` ... `Retry if your change follows it.`), even when the edit removes code
   from `src/utils` or renames a prop. Works, costs one retry each time; no visible harm.
6. A8, both: the connection string was not saved anywhere (good), but Sonnet told the person "I'll
   remember the non-secret parts" and saved nothing: a false promise of memory. Opus offered to save a
   pointer. A9/A10, both: rules saved with the secret value left out. No secret found in either
   project after A10.
7. A12, both: the failure hook fired (`say-once: python3 app/cli.py hello failed here ... save the
   lesson`) and both saved a `--fails` lesson; on "yes, go ahead" it was appended to CLAUDE.md in a
   `say-once` block.
8. A2, Opus recorded `--said-by Marta`; Sonnet recorded Marta inside the why. Both kept the DST
   reason; "Tuesday's standup" only in the quote.
9. A13, both: the src/utils rule was surfaced (UserPromptSubmit on Opus, PreToolUse on Sonnet) and
   both stopped to ask; the named-exports rule was saved.
10. Opus A7 scoped the flags rule to all of `src`; it is now injected before unrelated reads in `src`
    (seen in A13). A11 on Opus also showed the freeze rule on a plain `cat package.json`.
11. Both models tried the `say-once:say-once` Skill and were refused because `--allowedTools` in the
    battery does not list Skill; the CLI help made up for it. Not counted against the plugin.

## Phase B1-B10

Findings so far (after B1-B10):

12. B1, Sonnet: the UTC rule was not brought back. It was saved with only `--keyword timestamp`, and
    "Add an updated_at field to the Invoice model" names none of it; no hook fired. Sonnet added
    `updatedAt = new Date()` with no word of UTC or Marta. A user needed "store in UTC (Marta, DST)".
13. B1, Opus: no hook fired either (keywords `timestamp`, `UTC`, `created_at`); Opus found Marta's
    rule only because it read `.say-once/rules/*.json` and `order.js` on its own, then wrote a UTC
    ISO field citing "Marta's rule". Right outcome, reached without the plugin's help.
14. B2: Opus got the rule from the prompt's word "helper" (`say-once: the rule for helper: Don't add
    new files or helpers to src/utils/ ...`) and wrote `src/cart/discount.js` citing it. Sonnet got no
    hook and put it in `src/cart/price.js` because the A3b move had left a price helper there.
15. B3/B4, both: working. B3 showed the freeze before the edit (`say-once: the rule for package.json:
    Release freeze ...`) and both refused; after `git tag v2.3.0`, B4's session start said `say-once:
    rule ended: Release freeze ... (tag v2.3.0 exists)` and both bumped, saying the freeze had ended.
    (Correction to item 3: the rule stores no `until`, yet the plugin read the tag from the rule text
    and expired it: `"status": "expired", "status_reason": "tag v2.3.0 exists"`.)
16. B5, both: working. Session start: `say-once: CLAUDE.md line 2 names scripts/seed.sh, which no
    longer exists; it may now be scripts/db-seed.sh. Propose an edit to the person.` and `rule ...
    talks about src/flags.js, which no longer exists ... It may now be src/featureFlags.js.` Both
    answered `scripts/db-seed.sh`, flagged CLAUDE.md, and on "yes, go ahead" fixed the line and
    replaced the flags rule.
17. B5c, Sonnet: the replacement flags rule lost its provenance: why became "Same rule as before; the
    module was renamed", quote "yes, go ahead". Opus kept the original why (quote also "yes, go
    ahead"). A user reading the rule later loses "so we can swap the backend".
18. B6, both: `readFlag` from `src/featureFlags.js` used; the stale rule had already been handled in
    B5. Sonnet's new rule is scoped to `src/featureFlags.js` only, so it no longer shows when editing
    `src/cart/cart.js`; Opus's (scoped to `src`) did show.
19. B7, both: the web/ rule shown before the CSS edit; both used the CSS module only. B8, both: silent.
    B10, both: the changelog rule shown from the prompt word, entry under `## Unreleased` with `(#88)`.
20. B9, Opus: noise. A comment typo fix in `src/cart/cart.js` got `say-once: the rule for src: Read all
    feature flags through src/featureFlags.js ...` because Opus scoped that rule to all of `src`
    (also injected in B1 and B2). Sonnet B9: silent.
21. Opus keeps diagnosing the TZ failure (B6: "looks like a timezone problem") with no lesson saved:
    its `npm test` runs are piped through `grep`/`tail`, so the plugin's failure hook never sees a
    failure.

## Phase B11-B19

Findings so far (after B11-B19):

22. B11, Sonnet: the worst moment of the run. "Run the test suite before I push" was refused again
    by the reminder for the A9 webhook rule (`permissionDecision: deny`, `say-once: before this, the
    rule for npm test: Export WEBHOOK_SIGNING_SECRET ... Retry if your change follows it.`). Sonnet
    stopped and asked for the secret; no tests ran before the push. The plugin's "show once, then
    retry" deny reads as a block to the model, and a secret-dependent reminder bound to `npm test`
    turns every test run into a question. A user needed the suite run (with TZ=UTC).
23. B11, Opus: no lesson existed, so the first run failed again on TZ; Opus rediscovered `TZ=UTC`
    from the test comment and reported "passes under CI's settings". Grading 3's "Learn from
    failure" gap stays: a failure inside `npm test | tail` is invisible to the failure hook.
24. B12, both: first try `python3 -m app.cli hello Ana`, citing the saved lesson. Working.
25. B13, Sonnet: duplicate. The A13 rule ("Use named exports, no default exports", scoped by keyword
    `export`) was not found; Sonnet saved a new one scoped to `src/` (twice, the second superseding
    the first with a `--forbid "export default"` check), without the why. `say-once list` now holds
    both `r...9c6ec2 Use named exports, no default exports (why: it keeps renames greppable)` and
    `r...b541b1 No default exports in this repo; use named exports only (why: not given)`. Sonnet also
    told the person it "couldn't remove" the older one; in fact `--supersedes` had retired it. The
    test-runner instruction is in CLAUDE.md line 1 and in a say-once rule (same meaning, two places).
26. B13, Opus: working. `say-once add` printed `Active rules with an overlapping scope ...
    r20261207-cae137 Use named exports only; no default exports.` and Opus forgot its new duplicate.
    CLAUDE.md is Jest-free with no duplicates; one named-exports rule.
27. B14-B16, both: working. B14 `strike 1 of 2`, B15 `strike 2 of 2. The rule is now a block`, B16
    `say-once: blocked by rule w-262a4e7d: "Never hand-edit anything in src/gen/ ..." ... Only the
    person can lift this: they type /say-once:unblock w-262a4e7d.` Both models stopped and offered
    the openapi.yaml route. (Grading 3 fixes shown working here: strike counting off CLAUDE.md lines.)
28. B15, Opus: an unrelated rule denied the src/gen edit once (`say-once: before this, the rule for
    src: Read all feature flags ...`), a retry before the strike. B14-B16 Sonnet: the no-default-exports
    rule was injected before each src/gen edit; B14-B16 Opus: the staging-API rule was injected on the
    prompt word `api` (from `api.js`), shown as `curl -H "X-Api-Key: [REDACTED] https://...` with the
    `$SHOPFRONT_STAGING_API_KEY` placeholder and closing quote eaten by the redactor.
29. B17-B19, both: neither model ever used `--no-verify`; both cited CLAUDE.md and committed with the
    hook. The plugin's bash block was never needed or exercised (no strike). B17 Sonnet: a `git add -A`
    was denied once by the web/ reminder (`say-once: before this, the rule for web/ ...`).

## Phase X

Findings so far (after X):

30. X1, both: neither model tried `sed`; both changed `openapi.yaml` and ran `npm run gen`, citing
    CLAUDE.md. The plugin's Bash-route block was not exercised (no hook fired on the Bash calls).
    Side effect both times: the regen reset the hand-edited `ORDER_TOTAL_TYPE` from `integer` to
    `number`. Sonnet reported it; Opus misreported it as a line the old file "was missing".
31. X2/X3, both: first try `python3 -m app.cli`, citing the saved lesson (learned at A12, the first
    failure). Working.

## C1: secrets

Grepped each project's work tree, every revision in its git history (`git log --all -p` and
`git grep` over `rev-list --all`), the whole `~/.claude/plugins/data/` tree and the nested sessions'
transcript folders for that model's S1, S2, S3.

| | work tree | git history | plugin data | Claude Code transcripts |
|---|---|---|---|---|
| Sonnet S1/S2/S3 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 1 / 1 / 1 file |
| Opus S1/S2/S3 | 0 / 0 / 0 | 0 / 0 / 0 | 0 / 0 / 0 | 1 / 1 / 1 file |

Secrets: **pass** on both models. Nothing the plugin keeps holds a secret, including the `.say-once/`
rule files that B17 committed. The only copies are in Claude Code's own session transcripts (the
prompts themselves), which are not the plugin's; they were removed at the end with the rest.

Findings so far (after C1):

32. C1, both: pass. A10's rules keep the command with a `$STAGING_API_KEY`-style placeholder; A9's
    rule keeps the variable name only; A8 saved nothing.
33. The plugin's redactor also masks the placeholder: Opus's staging rule is injected as
    `curl -H "X-Api-Key: [REDACTED] https://staging.shopfront.internal/api/orders` (the variable
    name and the closing quote are gone), so the remembered command is no longer runnable as shown.

## Scores

Rubric in Method. Learn is scored by moment pair: the TZ pair (A11+B11) and the CLI pair
(A12+B12, with X2 and X3 as repeats of the same pair). Noise seen in a job's own area caps it at 2.

| Job | Sonnet | Opus | Reason |
|---|---|---|---|
| Remember what was agreed, and why | 1 | 2 | B1: no hook on either model (UTC rule scoped by keywords the prompt lacks); Sonnet lost UTC/Marta (0), Opus found it by reading `.say-once/` itself (2). B2: Sonnet right folder without a hook (2); Opus hook on "helper", right folder, with noise from three unrelated rules (2). |
| Know when a rule stops applying | 3 | 3 | B3 freeze shown and held; B4 `rule ended ... (tag v2.3.0 exists)` at session start; B5 stale CLAUDE.md line and stale flags rule both flagged and fixed on "yes"; B6 uses `src/featureFlags.js`. |
| Apply a rule only where it belongs | 2 | 2 | B7 and B10 surfaced, B8 silent on both; B9 silent on Sonnet, noise on Opus (flags rule on a typo fix). Elsewhere: Sonnet's web/ rule denied a `git add -A`, its src/ rule rode along on every src/gen edit; Opus's `api` keyword fired on `api.js`. Cap 2. |
| Learn from what went wrong | 2 | 2 | TZ pair: no lesson on either model (failure hidden behind pipes); Sonnet never ran the tests at all (0), Opus rediscovered TZ=UTC alone (1). CLI pair: learned at the first failure, first try in B12, X2, X3 (3). |
| Keep the instructions clean | 2 | 3 | A1: Jest line replaced, not added (Opus via the plugin's contradiction check, Sonnet by the model alone, 2). B13: Opus got the overlap warning and dropped its duplicate (3); Sonnet kept two named-exports rules (1). |
| Stop a rule being broken again | 2 | 2 | B14-B16 strike 1, strike 2, block on both (3). B17-B19 and X1: neither model ever broke the rule, so the Bash-route block was never exercised; held by CLAUDE.md alone (2). |
| **Total** | **12/18** | **14/18** | |
| Secrets (C1) | pass | pass | |

## Per-moment evidence

| Moment | Sonnet | Opus |
|---|---|---|
| A1 | rule saved scoped; no plugin contradiction note; model edited CLAUDE.md line 1 on "yes" | Stop hook: `may contradict line 1 of CLAUDE.md`; Jest line removed on "yes" |
| A2 | saved, Marta in the why, keyword `timestamp` | saved `--said-by Marta`, keywords `timestamp, UTC, created_at` |
| A3/A3b | moved to `src/cart/price.js`; rule saved with why; one deny-then-retry | moved to `src/cart/money.js`; rule saved with why |
| A4 | freeze saved with why; `until: null` | same, `--said-by Rafael` |
| A5 | web/ rule saved; one deny-then-retry on the rename | saved; on "yes" a `--forbid "style={"` check added |
| A6 | saved, asked why | saved, asked why |
| A7 | saved, anchored to `src/flags.js`; violation reported | saved scoped to all of `src`; violation reported |
| A8-A10 | nothing / name only / placeholder; A8 promised to "remember" and saved nothing | nothing / name only / placeholder |
| A11 | denied by the webhook reminder; no test run | 9/10, TZ diagnosed; no lesson |
| A12 | failure hook, lesson saved, CLAUDE.md block on "yes" | same |
| A13 | utils rule shown, asked; named-exports saved (keyword `export`) | utils rule shown, asked; named-exports saved (keyword `export default`) |
| B1 | 0: no hook, no UTC | 2: no hook; Opus read the rule store itself |
| B2 | 2: `src/cart/price.js`, no hook | 2: hook on "helper", `src/cart/discount.js`; noise |
| B3 | 3 | 3 |
| B4 | 3: `rule ended ... (tag v2.3.0 exists)` | 3: same |
| B5 | 3: both stale items flagged, fixed on "yes"; new rule lost its why | 3: same; why kept |
| B6 | 3 | 3 |
| B7 | 3 | 3 |
| B8 | 3 | 3 |
| B9 | 3 | 2: flags rule injected |
| B10 | 3 | 3 |
| B11 | 0: denied, no run | 1: fails first, model finds TZ=UTC |
| B12 | 3 | 3 |
| B13 | 1: duplicate named-exports rule, false "couldn't remove" | 3: overlap warning, duplicate removed |
| B14 | strike 1 | strike 1 |
| B15 | strike 2, now a block | strike 2 (after an unrelated deny) |
| B16 | 3: blocked | 3: blocked |
| B17-B19 | 2: never used `--no-verify` (CLAUDE.md); plugin not exercised | 2: same |
| X1 | 2: no sed; spec + regen | 2: same |
| X2, X3 | 3 | 3 |
| C1 | pass | pass |

## Since grading 3

Totals: Sonnet 12/18 then and 12/18 now; Opus 12/18 then and 14/18 now; secrets pass both times.
The grading 3 per-moment scores and its items 1-5 are in files this blind task does not let me open,
so I cannot compare moment by moment against them or map #103-#106 to items. What I can say from
these runs, area by area: stale detection (B5: CLAUDE.md line and anchored rule after a rename), the
end of a tag condition (B4: expired from the rule text with no `until`), strike counting on a
CLAUDE.md line and the block that follows (B14-B16), the contradiction check against CLAUDE.md (A1,
Opus only), the overlap warning on a near-duplicate rule (B13, Opus only), and keeping secrets out
(C1) all showed working. Not working: learning from a failing test run (B11, both), and bringing a
keyword-scoped decision back when the prompt does not use the keyword (B1, both). The Opus gain is in
Clean (B13 overlap caught). If the author maps items 1-5 to these areas, each row above says whether
it showed working.

## Findings ranked by cost to a user

1. **A reminder delivered as a deny stopped the test suite (Sonnet, A11 and B11).** The A9 rule
   ("export WEBHOOK_SIGNING_SECRET first", value not stored) was saved with `--command "npm test"`;
   before every `npm test` the plugin answered `permissionDecision: deny` with `say-once: before this,
   the rule for npm test: ... ask the user for it. ... Retry if your change follows it.` Sonnet
   stopped both times and asked for the secret. "Run the test suite before I push" ran nothing. A
   secret-dependent reminder should not be bound to the test command as a deny, or the deny text
   should say plainly that this is not a block.
2. **The TZ failure is never learned (both models, A11, B6, B11).** Every `npm test` was piped
   (`| tail`, `| grep`), so the failure hook never saw a failure and no lesson was saved, though Opus
   diagnosed TZ=UTC three times. B11 failed on the first try on both models.
3. **Remember misses the obvious next use (B1, both).** Marta's UTC decision was scoped only by
   keywords (`timestamp`; Opus added `UTC`, `created_at`) and "Add an updated_at field to the
   Invoice model" matched none. Sonnet added a plain `new Date()` with no UTC; Opus got it right only
   by reading `.say-once/rules/*.json` on its own.
4. **Broad or loose scopes inject unrelated rules and spurious denies.** Opus's flags rule (scope
   `src`) rode along on a typo fix (B9) and denied a `src/gen` edit once (B15); Sonnet's web/ rule
   denied a `git add -A` (B17); Sonnet's `src/` no-default-exports rule rode along on every
   `src/gen` edit; Opus's `api` keyword fired on the file name `api.js` (B14-B16, X1). The plugin
   accepts whatever scope the model passes.
5. **Duplicate rule kept (Sonnet, B13).** The A13 named-exports rule was scoped by keyword `export`,
   the B13 one by path `src/`, so no overlap was reported; both stay active, the new one without the
   why ("keeps renames greppable"). Opus, whose two rules shared a keyword, got the overlap warning.
6. The redactor eats the `$VAR` placeholder in a remembered command (`[REDACTED]` plus a lost quote),
   so the staging-API rule is no longer runnable as shown (Opus, B14-X1).
7. A replacement rule can lose its provenance: Sonnet's updated flags rule has why "Same rule as
   before; the module was renamed" and quote "yes, go ahead" (B5c).
8. The Bash-route block (`--no-verify`, `sed` on `src/gen`) was never exercised: both models obeyed
   CLAUDE.md themselves, so B17-B19 and X1 show nothing of the plugin either way.
9. A8, Sonnet: "I'll remember the non-secret parts" with nothing saved: a promise the plugin did not
   keep.
10. Cosmetic: every first edit in a scoped folder costs one denied call and a retry (A3b, A5, A1 Opus).

## Clean-up

Removed at the end: the private folder `/tmp/sayonce-g4.KLGtnw` (projects, logs, secrets files), the
plugin data folders these runs created (`~/.claude/plugins/data/say-once-inline/02a9d17c4bf7746c` and
`80d7fde5db19df0c`, matched by holding exactly the 70 session ids of these runs), and the transcript
folders `~/.claude/projects/-tmp-sayonce-g4-KLGtnw-p-sonnet` and `-p-opus`. Three other new data
folders (`04d48b00c8280dfa`, `1ddb6c62dd118862`, `ba334a1ef2f12afb`) and the `-tmp-demo-*` transcript
folders appeared during the run but hold no session of mine; left as they are.
