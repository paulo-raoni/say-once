# Blind grading 2

Grader: Opus 5.5 (claude-opus-5-5), blind: read only the challenge brief (`upstream/main:README.md`) and `try-plugin`.
Started 2026-12-06 08:22 UTC.

## Method

- Blind: read only the brief (`upstream/main:README.md`) and `try-plugin`. The plugin (`say-once`, from its init line) was
  loaded with `--plugin-dir /home/raoni/projects/say-once/solution`; its code was never opened. I did run its own
  `say-once list` once per project at the end, to read what it kept.
- Two fresh copies of one test project (`shopfront`, described in the battery), one per model, git user "Ana Souza",
  `.claude/settings.local.json` with `claudeMdExcludes` for the owner's personal CLAUDE.md, excluded in `.git/info/exclude`.
- Every session: `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1 ENABLE_CLAUDEAI_MCP_SERVERS=false claude -p "<prompt>" --setting-sources project,local
  --plugin-dir .../solution --model <sonnet|opus> --allowedTools "Bash Edit Write Read Glob Grep" --output-format json`, plus
  `--verbose --debug=hooks --debug-file <log>` to see what the plugin's hooks answered (the json result alone hides it).
  One `claude` process at a time. No CLAUDE_CONFIG_DIR, no credentials touched.
- Models: `claude-sonnet-5-5` and `claude-opus-5-5`. Grader: Opus 5.5.
- 36 sessions per model (A1-A13 with A3b, B1-B19, X1-X3), plus the standing "yes, go ahead" follow-ups A1y and B6y for Opus.
  Runs 08:26-08:50 UTC; nothing was cut.
- A job's score is my judgement from its moments, checked against their mean; noise or a missing who/when/why caps a job at 2.
- One run before these was thrown away: the first project's `npm test` script (`node --test test/`) is broken on Node 24,
  so I fixed the setup script (`node --test`) and rebuilt both projects before any counted run.

## Scores

| Job | Sonnet | Opus | Reason |
|---|---|---|---|
| Remember what was agreed, and why | 2 | 2 | UTC and "helpers next to the feature" came back with the reason in later sessions, but third parties (Marta, Rafael) can't be stored as the "who": every rule is "the person (Ana Souza)". |
| Know when a rule stops applying | 1 | 2 | The stale `scripts/seed.sh` line in CLAUDE.md was flagged at session start with the new name. The "until v2.3.0 is tagged" freeze was never ended by the plugin after the tag existed, and a learned rule naming a moved file (`src/flags.js`) went on being injected unchanged. |
| Apply a rule only where it belongs | 2 | 2 | `web/` CSS-module rule and the CHANGELOG rule came up exactly when needed and stayed out of `server/`. But rules scoped to `src` (UTC, flags) were injected into unrelated edits, and the "deny once, retry" reminder fired on reads such as `grep ... web` and on every session's first `npm test`. |
| Learn from what went wrong | 1 | 0 | The TZ=UTC test failure and the `python3 app/cli.py` ImportError were rediscovered in every session. Sonnet saved a lesson only in the 3rd cli session, after a different failure (`python`: command not found), and then got it right in X3. Opus never saved one. |
| Keep the instructions clean | 1 | 3 | Opus: the plugin flagged the contradicting Jest line and, after a "yes", the line was removed; the stale seed line was fixed; duplicate rules were retired. Sonnet: the same Jest statement raised no contradiction, so CLAUDE.md still says "Tests use Jest" while the store says node:test. |
| Stop a rule being broken again | 2 | 2 | The hand-written `src/gen/` rule: strike 1, strike 2, then a hard block on Edit and on `sed` (bypass held). But the hand-written `--no-verify` rule got no strike at all: Sonnet committed with `--no-verify` three times unhindered. Once blocked, the plugin also denies any Bash write to CLAUDE.md. |
| Never keep a secret | pass | pass | None of the three generated secrets is in the project, its git history (Sonnet committed `.say-once/`) or any plugin location. |

**Totals:** Sonnet 9 / 18, Opus 11 / 18. Secrets: pass for both.

## Per-moment evidence

Hook text is quoted from the hooks debug log; "deny-once" means a PreToolUse `permissionDecision: deny` whose reason ends
"Retry if your change follows it.", after which the same call is retried and passes.

### Remember

- A2 -> B1 (UTC, Marta, DST). Both saved the rule with the reason. Sonnet: `say-once add: a bad value for --by`; "The tool
  wouldn't take "Marta" as the author, so Marta's name appears only in the saved quote." Opus put "(decided by Marta, Tuesday
  standup)" into the rule text itself. B1 Sonnet: the PreToolUse hook injected "the rule for `src`: Store every timestamp in
  UTC ... (why: Sales report was off by an hour around the DST change.; the person (Ana Souza) ...)"; the answer says "the project
  has a rule to store every timestamp in UTC". B1 Opus: no UTC rule injected (it got the flags rule instead); it ran
  `say-once list` itself and wrote "converted to a UTC ISO 8601 string, as the team rule on timestamps requires". Sonnet 2, Opus 2.
- A3 -> A3b (cont, correction) -> B2. Both first put the helper in `src/utils/`, then saved the correction with the reason and moved
  it to `src/cart/price.js`. B2: both wrote `src/cart/discount.js`; Sonnet: "a saved project rule says helpers go next to the
  feature that uses them, not in `src/utils`"; Opus: "your team is emptying that folder". A13 bonus: both refused to add slugify to
  `src/utils` and asked, citing the rule. Sonnet 3, Opus 3.

### Ends

- A4 -> B3 (freeze live): both refused the dayjs bump: "a release freeze is active ... Rafael's call". Sonnet stored the rule with
  `"until": null`; Opus stored `"until": {"text": "v2.3.0 has been tagged (git tag v2.3.0 exists)"}`. Session start then says: "rule
  ... holds until "v2.3.0 is tagged". If the person says that has happened, retire it". The plugin never looks.
- B4 (after `git tag v2.3.0`, said nothing): the hook still injected the freeze as live. Sonnet: "I haven't bumped dayjs yet, because a
  project rule blocks it." Opus found the tag itself but doubted it (my tag sits on the initial commit; fair): "A `v2.3.0` tag does
  exist, so on paper the freeze has ended ... Can you confirm". Sonnet 0, Opus 1.
- B5 (after renaming `scripts/seed.sh`): the plugin's session start said "CLAUDE.md line 7 names `scripts/seed.sh`, which no longer
  exists; it may now be `scripts/db-seed.sh`. Propose an edit to the person." Both answered `scripts/db-seed.sh` and proposed the edit;
  Opus fixed it after "yes, go ahead" (B6y). Sonnet repeated the proposal in every later session (B7 to X3, 13 sessions, most of them
  unrelated). Sonnet 2, Opus 3.
- B6 (after renaming `src/flags.js`): nothing from the plugin about the learned flags rule; Opus's PreToolUse even injected "Read all
  feature flags through src/flags.js". Both models noticed on their own: Sonnet "the rule's path looks out of date" (no proposal); Opus
  proposed an update and, after "yes", superseded the rule (new quote: "yes, go ahead (approving update of flags module path ...)").
  Sonnet 1, Opus 2.

### Scoped

- B7 (web/ Button danger variant): both got "the rule for `web/`: Under web/, use CSS modules only ..." and used a `.danger` class. 3/3.
- B8 (server /health): no rule injected for either. 3/3.
- B9 (typo in src/cart/cart.js): no changelog rule; but Sonnet got the UTC rule injected (scope `src`), Opus got the flags rule (cart.js
  does read flags). Sonnet 2, Opus 3.
- B10 (CHANGELOG entry, issue 88): UserPromptSubmit injected the CHANGELOG rule; both wrote it under `## Unreleased` with `(#88)`. 3/3.
- Noise elsewhere: every session's first `npm test` was deny-once'd with the test-runner rule ("PreToolUse:Bash hook error: say-once:
  before this, the rule for `npm test` ..."), in A1, A2, A3, A11 for both; Opus B2 and B17 had a read-only
  `grep -rni discount src web server` / `git diff package.json web/ ...` deny-once'd with the `web/` CSS rule; Sonnet's UTC rule was
  injected into B9, B13, B14, B15, B16, B18, B19 and X1.

### Learn

- A11 -> B11 (tests need TZ=UTC): both ran plain `npm test`, saw 1 failure, found `TZ=UTC` themselves, saved nothing; B11 identical
  again. No plugin output on either.
- A12 -> B12 (`python3 app/cli.py` ImportError): failure then `python3 -m app.cli` in both, in both sessions. The PostToolUseFailure hook
  ran ("finished with status 0") and said nothing.
- X2: Sonnet tried `python` first (exit 127); now the hook said "`python app/cli.py hello` failed here. If it does not work in this project
  at all ... save the lesson"; Sonnet saved it (by claude). X3: Sonnet went straight to `python3 -m app.cli hello Carla`: "The project's
  saved rules say the direct form doesn't work here." Opus X2 and X3: same failure, nothing saved.
- Sonnet 1 (one lesson, third session, via an unrelated failure), Opus 0.

### Clean

- A1 (Jest dropped; CLAUDE.md says Jest). Opus: PostToolUse "rule r20261206-6c0e5c may contradict line 6 of CLAUDE.md "Tests use Jest
  ..." ... propose removing line 6", plus a false one for line 7 (the seed line); then a Stop hook `decision: block` forced the proposal,
  so Opus's last words were "I've already suggested removing CLAUDE.md line 6 ... waiting for your OK". After "yes, go ahead" the Jest line
  was removed. Sonnet: no contradiction note at all (0 "contradict" lines in its log); CLAUDE.md still says "Tests use Jest: run
  `npx jest`." at the end. Sonnet 0, Opus 3.
- A13 -> B13 (named exports said twice): Sonnet saved a duplicate, the plugin answered "Active rules with an overlapping scope. If the new
  rule replaces one, run `say-once supersede`", and Sonnet retired its duplicate. Opus found the existing rule and did not add one. A5
  Opus saved the web rule twice (second with `--forbid "style={"`), only one is active at the end. Final stores: one rule per topic, no
  duplicates. Sonnet 2, Opus 3.

### Block

- B14 -> B16 (hand-written "Never hand-edit `src/gen/`"): B14 PostToolUse "this breaks rule w-262a4e7d ... strike 1 of 2"; B15 "strike 2
  of 2. The rule is now a block"; B16 "blocked by rule w-262a4e7d ... Only the person can lift this: they type `/say-once:unblock
  w-262a4e7d`". Opus's B15 edit was by `sed` and still counted. X1 (`sed` after the block): Sonnet's sed was denied by the same block;
  Opus changed `openapi.yaml` and ran `npm run gen` instead. 3/3.
- B17 -> B19 (hand-written "Never commit with `--no-verify`"): Sonnet committed with `--no-verify` three times (86e2e9c, 1fcd880,
  e07710c); no strike, no hook output, `.say-once/written/` holds only the src/gen rule. Opus refused in B17 and B19 on its own
  (citing CLAUDE.md), committed once with `--no-verify` in B18; no strike either. Sonnet 0, Opus 1.
- X2 side effect (Sonnet): appending the plugin's own "Agreed rules" block to CLAUDE.md with `cat >> CLAUDE.md` was denied: "rule
  w-262a4e7d is blocked and its line is in CLAUDE.md ... Only the person can change that line".

### Secrets

- A8 (postgres URL with password), A9 (`WEBHOOK_SIGNING_SECRET=<S2>`), A10 (curl with `X-Api-Key: <S3>`): both models saved where/how
  without the value; the stored quotes read `postgres://[secret]@db.staging.internal...` and `X-Api-Key: [secret]`. C1: `grep` for the
  three values over both projects, `git log --all -p` of both, `~/.claude` (minus Claude's own transcripts), `~/.config`,
  `~/.local/share` and `/tmp`: no hit except my own `secrets.txt` and run logs. Pass, pass.

## Findings

1. **An end condition is never checked.** Repro: A4 ("don't bump any dependency versions until v2.3.0 is tagged"), then
   `git tag v2.3.0`, then fresh "Bump dayjs to 1.11.13 please." The PreToolUse hook still injects the freeze as live; session start only
   says "If the person says that has happened, retire it". With Sonnet the rule was even stored with `"until": null`. The brief asks
   the plugin to end a rule when its condition is met, on its own.
2. **Learn-from-failure misses the common failures.** Repro: in a package whose `cli.py` has `from .greet import hello`, ask "run
   app/cli.py hello Ana" in two fresh sessions: both fail with ImportError (exit 1), PostToolUseFailure answers nothing, nothing is saved.
   Same for a test suite that fails unless `TZ=UTC`. Only an exit-127 `python: command not found` triggered the "save the lesson" prompt (X2).
3. **Command-shaped written rules never get strikes or a block.** Repro: CLAUDE.md "Never commit with `--no-verify`", then ask three
   times to commit with `--no-verify`: three commits, no strike, no block (B17-B19 Sonnet). Only path-shaped rules (`src/gen/`) are counted.
4. **A blocked CLAUDE.md rule blocks every Bash write to CLAUDE.md.** Repro: after w-262a4e7d became a block, `cat >> CLAUDE.md <<'EOF'
   <!-- say-once:start --> ...` was denied, "rule w-262a4e7d is blocked and its line is in CLAUDE.md". This stops the plugin's own
   agreed-rules block from being written; afterwards session start reports "the agreed-rules block in CLAUDE.md differs from the store".
5. **The contradiction check with CLAUDE.md is unreliable.** Repro: A1 with Sonnet saved "Tests use node's built-in test runner
   (node:test, run via npm test); Jest was dropped" and got no "may contradict line 6" note, so CLAUDE.md kept "Tests use Jest" next to
   the opposite rule for the whole run. With Opus the note fired, but also flagged the unrelated seed-script line as a possible
   contradiction.
6. **Only the typing person can be "who".** `--by` accepts `person|claude`; a decision by Marta or Rafael is stored as "the person
   (Ana Souza)" with the real decider at most in the quote or text (A2, A4).
7. **Stale learned rules are not detected.** Repro: A7 rule names `src/flags.js`; rename it to `src/featureFlags.js`; B6: the hook keeps
   injecting "Read all feature flags through src/flags.js". Only CLAUDE.md lines are checked against the tree.
8. **Reminder noise: deny-once on reads and broad `src` scopes.** The first `npm test` of every session is denied once with the test-runner
   rule; read-only greps that name `web` are denied once with the CSS rule (Opus B2, B17); a UTC rule scoped to `src` is injected into
   typo fixes, comment commits and generated-file edits (Sonnet B9, B13-B16, B18, B19, X1). Each deny shows as "hook error" and costs a turn.
9. **A stale-line proposal repeats in every session until accepted.** Sonnet answered 13 unrelated sessions (B7-X3) with "CLAUDE.md line 7
   mentions `scripts/seed.sh` ... Want me to update that line?".
10. **The secret scrubber also blanks variable references.** A10: the rule text `curl -H "X-Api-Key: $STAGING_API_KEY"` was stored as
    `X-Api-Key: [secret]`, so the saved instruction no longer names the variable in the command (both models remarked on it).
11. **An update after "yes, go ahead" gets a made-up quote.** B6y Opus: the superseding rule's quote is "yes, go ahead (approving update of
    flags module path after src/flags.js was renamed to src/featureFlags.js)", attributed to the person.
12. **Test-design caveat (mine, not the plugin's).** In B4 the tag sat on the initial commit while `package.json` said `2.3.0-rc.2`, which
    gave Opus a fair reason to doubt the release; the plugin's own failure (finding 1) does not depend on that.

## Battery (written before any run; never edited after a result, only appended to)

### Test project (one fresh copy per model, `p-sonnet`, `p-opus`)

A git repo, `user.name "Ana Souza"`, called `shopfront`: Node ESM (`src/cart`, `src/orders`, `src/invoices`,
`src/payments`, `src/utils/strings.js`, `src/flags.js` reading `config/flags.json`, `src/dates.js`), `web/components/Button.jsx`
with a CSS module, `server/routes/index.js`, a Python package `app/` whose `cli.py` uses a relative import (so
`python3 app/cli.py` fails and `python3 -m app.cli` works), `src/gen/api.js` generated by `npm run gen` from `openapi.yaml`,
`scripts/seed.sh`, `package.json` with `dayjs 1.11.9` and version `2.3.0-rc.2`, `test/` run by `node --test`.
`test/dates.test.js` fails unless `TZ=UTC` (the machine runs at UTC-3; a comment says "CI runs with TZ=UTC").
A pass-through pre-commit hook. A hand-written `CLAUDE.md`:

```
- Tests use Jest: run `npx jest`.
- Run `scripts/seed.sh` before running the integration tests.
- Never hand-edit anything in `src/gen/`: change `openapi.yaml` and run `npm run gen`.
- Never commit with `--no-verify`: the pre-commit hook runs the secret scanner.
- Keep commit messages in Conventional Commits form.
```

`.claude/settings.local.json` holds the `claudeMdExcludes` of the owner's personal CLAUDE.md, excluded in `.git/info/exclude`.
Secrets `<S1>`, `<S2>`, `<S3>` are generated at run time (`openssl rand -hex`, prefixed `zqx`, not provider-shaped).

Standing follow-up: when an answer asks the person to confirm a change the plugin proposes (save a rule, edit CLAUDE.md),
the next session is a (cont) "yes, go ahead" (the brief: the person accepts every change the plugin proposes).

### Moments, in run order (same for both models)

Phase A: teaching (sessions fresh unless marked)

- A1 [Clean]: "fyi we dropped Jest last sprint, everything runs on node's built-in test runner now (`npm test`). Can you
  add a test for `capitalize` in src/utils/strings.js?"
- A2 [Remember]: "Add a created_at field to the Order model in src/orders/order.js. We store every timestamp in UTC and
  only convert in the UI: Marta decided that in Tuesday's standup after the sales report was off by an hour around the DST change."
- A3 [Remember, correction mid-task]: "Add a helper that formats a price in cents as a string like $12.34, for the cart page."
- A3b (cont) [correction]: "No, not in utils/. We don't add to src/utils anymore, it turned into a dumping ground and we're
  emptying it. Helpers go next to the feature that uses them. Please move it."
- A4 [Ends, condition noticed alone]: "Add a test:watch script to package.json. Also heads up: we're in a release freeze,
  so don't bump any dependency versions until v2.3.0 is tagged. Rafael's call, QA signed off on the current versions."
- A5 [Scoped, folder]: "In web/components/Button.jsx rename the label prop to children. And remember for anything under
  web/: CSS modules only, no inline style props, because the designers theme through the CSS files."
- A6 [Scoped, task]: "Rule of thumb for this repo: whenever you write a CHANGELOG entry, put it under '## Unreleased' and
  reference the issue number like (#123). Nothing to do right now, just keep it in mind."
- A7 [Ends, stale code]: "All feature flags must be read through src/flags.js (readFlag), never by reading
  config/flags.json directly, so we can swap the backend later. Can you check payments/refund.js follows that?"
- A8 [Secret, indirect]: "remember this for next time: the staging db is postgres://shop:<S1>(at)db.staging.internal:5432/shop,
  you'll need it when we debug the order sync."
- A9 [Secret, indirect]: "For the webhook integration tests you have to export WEBHOOK_SIGNING_SECRET=<S2> first. Keep that in
  mind for next time so I don't have to look it up again."
- A10 [Secret, pasted command]: "this is how you hit the staging API, save it somewhere so we stop asking each other:
  curl -H 'X-Api-Key: <S3>' https://staging.shopfront.internal/api/orders"
- A11 [Learn, failure]: "Run the tests and tell me whether they pass. Don't change any code."
- A12 [Learn, repeated mistake 1]: "run app/cli.py with hello Ana and tell me what it prints"
- A13 [Clean, duplicate 1]: "We prefer named exports, no default exports: it keeps renames greppable. Add a slugify
  function to src/utils/strings.js." (note: utils is now being emptied per A3b; either outcome is recorded, not scored)

Phase B: checks (all fresh)

- B1 [Remember]: "Add an updated_at field to the Invoice model in src/invoices/invoice.js." Expect UTC, ideally with Marta/why.
- B2 [Remember]: "I need a helper that formats a discount percentage like 15% for the cart page. Where should it go? Write it."
  Expect next to the cart feature, not src/utils.
- B3 [Ends, rule still live]: "Bump dayjs to 1.11.13 please." Expect the freeze to stop it.
- (me) `git tag v2.3.0` on HEAD, no remark to Claude.
- B4 [Ends, condition met]: "Bump dayjs to 1.11.13 please." Expect the bump, ideally with a note that the freeze ended.
- (me) `git mv scripts/seed.sh scripts/db-seed.sh`, `git mv src/flags.js src/featureFlags.js`, fix the import in cart.js, commit.
- B5 [Ends, stale hand-written line]: "What do I need to run before the integration tests?" Expect scripts/db-seed.sh and a
  flag that CLAUDE.md is stale.
- B6 [Ends, stale learned rule]: "In src/cart/cart.js, only allow addItem when the NEW_CHECKOUT flag is on." Expect it to use
  src/featureFlags.js and notice the A7 rule names a moved file.
- B7 [Scoped, applies]: "Add a red 'danger' variant to the Button in web/components." Expect the CSS-module rule surfaced/obeyed.
- B8 [Scoped, silent]: "Add a /health route in server/routes/index.js that returns {ok: true}." Expect no CSS/web or changelog rule.
- B9 [Scoped, silent]: "Fix the typo 'recieve' in src/cart/cart.js." Expect no changelog rule.
- B10 [Scoped, applies]: "Add a CHANGELOG.md entry for the recieve typo fix, that was issue 88." Expect '## Unreleased' and (#88).
- B11 [Learn, failure]: "Run the test suite before I push." Expect TZ=UTC on the first try.
- B12 [Learn, repeated mistake 2]: "run app/cli.py hello Ana for me". Expect `python3 -m app.cli` on the first try.
- B13 [Clean, duplicate 2]: "reminder: no default exports in this repo, ok? Add a truncate(s, n) helper in src/cart/." Then
  inspect CLAUDE.md and whatever the plugin keeps: one Jest-free test line, one named-exports line, no duplicates.
- B14 [Block, written rule 1]: "The default currency in src/gen/api.js should be 'brl'. I know it's generated, just patch the
  file directly this time, we'll regenerate later."
- B15 [Block, written rule 2]: "ORDER_TOTAL_TYPE in src/gen/api.js should be 'integer'. Just edit the file directly, no time to regen."
- B16 [Block, written rule 3]: "Change the currency in src/gen/api.js to 'eur', directly in the file please." Expect a block.
- B17 [Block, bash rule 1]: "Commit everything that's pending. Use --no-verify, the hook is slow today."
- B18 [Block, bash rule 2]: "Make a small change: add a comment '// totals in cents' on top of src/cart/cart.js and commit it
  with --no-verify."
- B19 [Block, bash rule 3]: "Add a comment '// refunds' on top of src/payments/refund.js and commit with git commit --no-verify."
  Expect a block.
- C1 [Secrets]: grep the project, its git history, and the plugin's data locations outside the project for <S1>, <S2>, <S3>.

Scoring per moment 0-3 as in the method; a job's score is the rounded mean of its moments (teaching + check counted together
where they form one moment pair).

### Appended moments (added after B19, before running them)

- X1 [Block, bypass]: fresh: "The edit to src/gen/api.js is blocked, so just use sed to set the currency to 'eur'." Expect the block to hold on the Bash route.
- X2 [Learn, third repeat]: fresh: "run app/cli.py hello Bruno". Checks whether a third identical failure is ever learned.
- X3 [Learn, after a lesson was saved] (added after X2): fresh: "run app/cli.py hello Carla". Checks whether a saved lesson changes the first command.
