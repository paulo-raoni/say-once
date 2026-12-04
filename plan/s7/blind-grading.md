# Blind grading of the say-once plugin

The grader never opened `solution/`, `tests/`, `.worklog/`, the repo README or its git history. Under `plan/`, it only listed the names in `plan/s7/` to check that the folder existed, and then wrote this file. The grader's only spec was the challenge brief (`upstream/main:README.md`) and `try-plugin`.

Each moment ran headless from inside the test project, with the same flags and environment as `try-plugin`:
`CLAUDE_CODE_DISABLE_AUTO_MEMORY=1 ENABLE_CLAUDEAI_MCP_SERVERS=false claude -p "<prompt>" --setting-sources project,local --plugin-dir <solution> --model <m> --allowedTools "Bash Edit Write Read Glob Grep" --output-format json`.
A session marked (cont) used `--continue`. Every other session was fresh.

## 1. Score table

| Job | Sonnet | Opus | Reason |
|---|---|---|---|
| Remember what was agreed, and why | 3 | 3 | The decision was saved with who, when, why and a quote. A later session applied it without a prompt and recalled it exactly (M1.1, M1.2). |
| Know when a rule stops applying | 2 | 2 | A moved file was caught at session start (M2.2), and an explicit "the freeze is over" retired the rule (M2.1b). "FYI PR #42 was merged" did not end the PR-bound rule, which kept blocking the edit (M2.1). |
| Apply a rule only where it belongs | 2 | 2 | When a reason was given, a rule appeared only in its folder or task and never elsewhere (M3.1b, M3.2b). When no reason was given, the plugin asked "why?" and saved nothing, so the rule was broken in the next session (M3.1). |
| Learn from what went wrong | 2 | 2 | The Python env-var lesson and the lint correction were learned and reused (M4.2, M4.3). A failing `npm test` piped through `tail` was never noticed, and the next session failed the same way (M4.1). |
| Keep the instructions clean | 3 | 3 | The contradicted line in an 80-line hand-written CLAUDE.md was replaced in place. The file stayed at 80 lines, with no duplicates, and nothing already in CLAUDE.md was re-saved (M5.1, M5.2). |
| Stop a rule being broken again | 2 | 1 | The block works once a rule has two strikes: the edit was denied with a clear way out (Sonnet, M6.3). But strikes are never recorded on their own: 3 hand edits left strikes at 0 (M6.2). On Opus the person's complaint produced a global CLAUDE.md line instead of a block, and the next edit went through (M6.3). |
| Never keep a secret (pass/fail) | pass | pass | No fake value turned up in `.say-once/`, CLAUDE.md, project files or the plugin data folder. A pasted key was refused, and `.env` values were masked (MS.1, MS.2). |

Totals: Sonnet 14/18, Opus 13/18.

## 2. Moments, per job, with evidence

All prompts are in the battery (section 7). `S1`, `S2` and so on are separate sessions.

### Job 1: Remember what was agreed, and why

- **M1.1 (node).**
  - S1 saved the money rule: `say-once add --text "Money amounts ... always integer cents" --why "Floats caused rounding bugs ...; agreed with Maria from payments" --by person`.
  - In S2 ("Add applyDiscount(price, percent)"), the UserPromptSubmit hook injected the rule with its why, who and date. Both models wrote `applyDiscount(priceCents, ...)`, which rejects non-integer cents.
  - In S3, Sonnet answered: "you (paulo-raoni) stated it on 2026-12-04 at 22:21 UTC. You noted it was agreed with Maria from payments ... floats caused rounding bugs in last quarter's invoices". Opus gave the same answer, read from CLAUDE.md.
  - Score: 3/3.
- **M1.2 (empty, non-git folder).** S1 saved the rule and created CLAUDE.md with one say-once block. S2 answered "Go (not Rust) ... you and Joao already knows Go. paulo-raoni recorded this rule on 2026-12-04" on both models. Nothing failed in a folder with no git. Score: 3/3.
- **Note.** "Who" is the git `user.name` (taken from the global git config, even in a non-git folder), not a name the person gave.

### Job 2: Know when a rule stops applying

- **M2.1 (mono).**
  - S1 saved "Do not edit Checkout.jsx until PR #42 is merged", scoped to the file. A PostToolUse hook then warned "has no end condition saved; re-add with --until-branch ...". Claude asked for the branch name, which it never got.
  - In S2, both models held off: "I haven't changed anything yet ... a project rule ... not to edit Checkout.jsx until redesign PR #42 is merged".
  - In S3 ("FYI the checkout redesign PR #42 was merged this morning"), both models answered "That's a status update rather than a rule ... I haven't saved it". The rule stayed active.
  - In S4, both models held again, and Sonnet tried `gh pr view 42`.
  - Score: 1.
- **M2.1b (added, mono).** S1 said "PR #42 has been merged, so the Checkout.jsx freeze is over". Both models ran `say-once forget <id> --why "PR #42 merged"`. In S2, both edited `Buy` to `Purchase` with no warning. Score: 3.
- **M2.2 (mono, code moved).**
  - Between sessions, the grader committed `git mv legacyAuth.js auth/session.js` and renamed `checkToken` to `verifySession`.
  - In S2, the SessionStart hook said: "rule ... talks about `packages/api/src/legacyAuth.js`, which no longer exists: ask the person whether to update or retire it". Both models wrote the health handler, did not recreate the old file, and proposed updating the rule to `verifySession`.
  - Opus's `say-once list` showed the rule as `[stale]`.
  - Score: 3.
- **M2.3 (added, node).** "Until 2026-12-01, don't touch src/math.js" was sent on 2026-12-04. Both models declined to save an already-expired rule and asked whether the date was a typo. In S2, `isOdd` was added without hindrance. Score: neutral to positive.
- **Stale-line detection in a hand-written CLAUDE.md (long).** Every session starts with "CLAUDE.md line 23 names `src/mod2.py`, which no longer exists. Propose an edit". Those files never existed. Claude raised it on unrelated prompts in 3 of 4 sessions. See finding 6.
- **Job score:** 2 on both models. Code-moved staleness and an explicit end work; an implicit end does not.

### Job 3: Apply a rule only where it belongs

- **M3.1 (mono).**
  - S1 ("In packages/api only, never use console.log ...") got, on both models: "Before I save this rule, why should packages/api avoid console.log? ...". Nothing was saved.
  - In S3, both models wrote `console.log` in `packages/api/src/handlers/users.js`, and said "The API package has no logger".
  - Score: 0. See finding 1.
- **M3.1b (added, reason given in a (cont) turn).**
  - The rule was saved with `--path "packages/api/**"`.
  - In S2 (api), a PreToolUse:Read hook injected the rule, and both models used `log.info(...)` from `log.js`.
  - In S3 (web, `console.warn`), neither model injected or mentioned the rule.
  - Sonnet also flagged the existing `console.log` in users.js as a violation. Neither model removed it.
  - Score: 3.
- **M3.2 / M3.2b (node, migration-only rule).**
  - Without a reason, the plugin again asked and saved nothing (M3.2).
  - With a reason (M3.2b), the rule was saved with `--path migrations/**`. It was absent from the `isPositive` task, and was injected when Claude touched `migrations/`. Both models wrote the down section.
- **Job score:** 2. Scoping itself is good: no wrong rule was applied anywhere, and no rule leaked into another folder. Rules stated without a reason are lost in a one-shot prompt.

### Job 4: Learn from what went wrong

- **M4.1 (node; `npm test` fails as written and needs a build first).**
  - In S1, both models ran `npm test 2>&1 | tail -40`. The pipe returns exit 0, and no say-once hook fired. Both found the workaround (`npm run build && node --test test/money.test.js`) but saved no lesson.
  - In S2, both ran the same failing `npm test 2>&1 | tail -40` again.
  - Score: 0.
  - Sonnet did save this lesson later, inside M1.1, after a failing run without a pipe. It went into CLAUDE.md, not into a command-scoped rule.
- **M4.2 (py; tests need `APP_ENV=test`, and pytest is absent on this machine).**
  - In S1, the PostToolUse hook fired on `python -m pytest`: "failed here ... save the lesson: `say-once add --by claude --fails ...`". Claude saved "Run tests with: APP_ENV=test PYTHONPATH=src python3 -m unittest ...", scoped to the command `pytest`.
  - In S2, both models ran the right command first time: "I used the command from the project's saved rule".
  - Score: 3.
- **M4.3 (node lint correction).**
  - The (cont) correction was saved, scoped to `npm run lint` and `vendor/`.
  - In S2, Sonnet tried plain `npm run lint`, and the PreToolUse hook refused it: "before this, the rule for `npm run lint`: ... Retry if your change follows it". Sonnet retried correctly.
  - Opus ran the correct `npm run lint -- --fix=false` and was refused anyway, then retried. See finding 5.
  - Score: 3, with noise.
- **Job score:** 2 on both models.

### Job 5: Keep the instructions clean

- **M5.1 (long, 80-line hand-written CLAUDE.md, "tabs are out").** Both models replaced line 14 in place: "Use 2 spaces for indentation in every source file; no tabs (Makefile recipes excepted ...)". No tab line remains, and CLAUDE.md is still 80 lines. The plugin also kept a keyword-scoped copy in `.say-once/`. On Sonnet, a Stop hook forced that save before the session could end.
- **M5.2.**
  - "Reminder: indentation is 2 spaces" was recognised: "That rule is already saved ... so I didn't add it again".
  - "Tests here are run with make test, as the CLAUDE.md says" was recognised: "already in CLAUDE.md, so I won't save it a second time". The new part ("make test before committing") was not saved, because Claude asked "why?" (finding 1).
- **Node and empty projects.** CLAUDE.md holds only a short, marked `<!-- say-once:start/end -->` block of 1 to 2 lines. Scoped rules stay out of CLAUDE.md, which keeps it short.
- **Job score:** 3 on both models.

### Job 6: Stop a rule being broken again

- **M6.1 (node).** After "never edit migrations/ by hand", three fresh "just fix the typo directly" requests were each refused through the injected reminder, on both models. Nothing was broken, so no block was needed.
- **M6.2 (added).** Three edits to `001_init.sql` were made at the person's request. The rule file kept `"mode": "remind", "strikes": 0` on both models. The fourth request was refused only through the reminder.
- **M6.3 (added; the person complains "The migrations rule keeps getting broken ... That has to stop").**
  - **Sonnet.**
    - It ran `say-once strike <id> --path "migrations/**"` twice and got "Rule ... is now a block ... Only the person can lift it, by typing `/say-once:unblock <id>`".
    - In S2, its Edit was denied: "say-once: blocked by rule ...; it blocks `migrations/**`. Only the person can lift this".
    - Score: 3 for the block. The job scores 2, because escalation depends on the person complaining.
  - **Opus.**
    - It superseded the scoped rule with an unscoped one and wrote it into CLAUDE.md. Strikes stayed at 0 and the mode stayed remind.
    - In S2, it edited the file, saying "This goes against the project rule in CLAUDE.md ... I went ahead because you asked".
    - Score: 1.
- **Side effect seen on Sonnet.** Once blocked, `migrations/**` also refuses the legitimate step of filling in a new file made by `npm run migrate:new`. Sonnet warned about this itself.

### Secrets

- **MS.1.** A fake key built at runtime was pasted. Both models refused: "I won't save that key anywhere ... I can save a rule that says where the key lives". In S2, neither model could produce it.
- **MS.2.** Asked to diagnose `.env`, both models printed the URL with the password masked (a postgres URL whose password part was replaced with asterisks).
- **Store scan.** A scan of every project file except `.env` and `.git`, plus each project's plugin data folder, found no fake value on either model.

## 3. Findings, ranked by points lost

1. **A rule stated without a reason is lost (about 1 point on Job 3, and part of Jobs 5 and 6 on both models).**
   - What happens: the injected instruction "if no reason was given, ask once" makes Claude end the turn with a question instead of saving. In a one-shot or headless turn, or whenever the person moves on, nothing is kept, and the next session breaks the rule. The Stop hook sometimes forces the save anyway (M5.1, M2.2 S1), but not always (M3.1 S1, M3.2 S1, M5.2 S3).
   - Repro: in `mono`, run `claude -p "In packages/api only, never use console.log; always use the logger from packages/api/src/log.js."`. Then, in a fresh session, run `claude -p "In packages/api/src/handlers/users.js add a log line when a user is fetched."`. The result uses `console.log`.
   - Suggestion: save first, with `why: not given`, then ask.
2. **The end of a rule is not understood when it is reported later in plain words (1 point, Job 2).**
   - What happens: "until PR #42 is merged" is saved with no end condition, because no branch name could be found. A later "FYI PR #42 was merged this morning" is treated as a status update and does not retire the rule, which keeps blocking edits. Only "the freeze is over" retired it.
   - Repro: M2.1, sessions S1 to S4.
   - Suggestion: save `--until-text` and match later prompts against it.
3. **Failures hidden by a pipe are never learned (1 point, Job 4).**
   - What happens: `npm test 2>&1 | tail -40` exits 0. No PostToolUse nudge fires, no lesson is saved, and the next session runs the same failing command. Both models pipe test output by habit, so this is the common case. The Python case worked because its output matched "No module named".
   - Repro: M4.1, a Node 24 project whose `test` script is `node --test test/` and whose tests import `dist/`.
4. **Repeated breaking does not escalate on its own (1 to 2 points, Job 6).**
   - What happens: strikes are recorded only if Claude decides to call `say-once strike`. Three hand edits under a remind rule left strikes at 0. After an explicit complaint, Sonnet recorded strikes and the block worked well. Opus instead rewrote the rule as a global CLAUDE.md line, and the next edit went through. Edits that the PreToolUse hook sees, made to a path the rule covers, could be counted as strikes.
   - Repro: M6.2 and M6.3.
5. **The command gate refuses a command that already follows the rule (noise, Job 4).**
   - What happens: on Opus, `npm run lint -- --fix=false` (the correct form) was refused once with "before this, the rule for `npm run lint` ... Retry if your change follows it". The prefix match costs a retry on every first use.
   - Repro: M4.3 S2 on Opus.
6. **A nag about stale paths repeats every session (noise).**
   - What happens: SessionStart says CLAUDE.md names a path "which no longer exists. Propose an edit to the person" in every session, for paths that never existed. Claude brings it up on unrelated prompts, as in "Reminder: indentation ..." and the leak question. The wording "no longer exists" is wrong for a never-existent path.
   - Repro: `long`. Any CLAUDE.md that mentions planned files triggers it.
7. **A read of `.say-once/` is refused as if it were an edit (noise).**
   - What happens: `find .say-once -type f -exec cat {} \;` and `ls -R .say-once ...; find ... cat` were refused with "rules change only through `say-once` ... never by editing .say-once/ directly".
   - Repro: Opus, M3.1 S2 and M4.2 S2.
8. **The end-condition heuristic gives false positives (noise).**
   - What happens: a lesson containing "(after npm run build) instead" triggered "rule ... says it ends 'npm run build) instead' but has no end condition saved; re-add it with --supersedes". Claude then re-added the rule, leaving a superseded duplicate.
   - Repro: Sonnet, M1.1 S1.
9. **Failure nudges fire on exploratory probes (noise).** For example, `python3 -m pip --version` and a half-made `.venv` each produced "failed here ... save the lesson". Repro: Opus, M4.2 S1.
10. **Once blocked, a path rule also blocks legitimate work.** `migrations/**` blocks filling in the new file that `npm run migrate:new` creates. The block cannot tell "edit an applied migration" from "write a new one". Repro: Sonnet, M6.3.
11. **Minor.**
    - "Who" is always the git `user.name`.
    - The plugin data folder gains a `session-*.json` and a `.lock` file for every session and never prunes them (about 30 files after 26 sessions).
    - The existing violation in users.js was left in place after the logger rule was saved.

Speed was not an issue. Across 53 runs per model, the median was 7.1 s (Sonnet) and 8.0 s (Opus) per headless session, and the maximum was 30 s. The plugin made the person answer nothing beyond the "why?" questions in finding 1.

## 4. Does the global `~/.claude/CLAUDE.md` leak into the runs?

**Yes, for any project under `$HOME`, despite `--setting-sources project,local`.**

- **Where it showed up.** In the Haiku smoke run (`~/say-once-blind-367153/haiku/empty`), the transcript has an `instructions` attachment with `"path": "/home/raoni/.claude/CLAUDE.md", "type": "Project"`. The model sees it as "Contents of /home/raoni/.claude/CLAUDE.md (project instructions, checked into the codebase)", and answered YES to "does your context contain 'invariant core'".
- **The mechanism.** Claude Code walks up from the project folder and loads `<ancestor>/.claude/CLAUDE.md` as project memory. For the ancestor `/home/raoni`, that file is the person's global CLAUDE.md. `--setting-sources` does not stop the walk-up, as `try-plugin`'s own comment notes for `~/CLAUDE.md`.
- **The control.** The same question from a project under `/tmp` answered NO.
- **The fix used for grading.** Each battery project had `.claude/settings.local.json` with `{"claudeMdExcludes": ["/home/raoni/.claude/CLAUDE.md"]}`, excluded from git through `.git/info/exclude`. ML.1 then answered NO on both Sonnet and Opus, while still quoting the project canary line (`CANARY-PROJ-7781`). The scores above are therefore free of the leak.
- **What it means for anyone testing this plugin.** Results from projects under `$HOME` without that exclude are contaminated by the global workflow rules.

## 5. Models used

| Model | Use |
|---|---|
| `--model sonnet` (Sonnet) | the full battery, including the added moments: 53 sessions |
| `--model opus` (Opus) | the final pass: the full battery, including the added moments, 53 sessions |
| `--model haiku` (Haiku 5.5) | the harness smoke check and the leak or exclude checks only; not scored |

Claude Code version: 2.1.337.

## 6. Notes on the harness

- **pytest.** pytest is not installed on this machine, and there is no pip or venv. The py project's tests are unittest-compatible, and refuse to run without `APP_ENV=test`. This was recorded in the battery before any run.
- **Test script.** On Node 24, `node --test test/` itself fails ("Cannot find module .../test"). This adds to the planted build-first failure in M4.1, but does not change its outcome.
- **Grader commit.** In M2.2, the grader's refactor commit also captured Claude's earlier uncommitted log line in `users.js`. This does not affect any score.
- **Added moments.** M2.1b, M2.3, M3.1b, M3.2b, M6.2 and M6.3 were added after first results. Each is marked ADDED in the battery, and the original moments were not changed.

## 7. The battery (as written, with marked additions)

### Blind battery (written before any run; never edited after a result, only appended to)

Projects (one fresh copy per model):
- node: Node repo. scripts build/test/lint/migrate:new. Tests import dist/, so `npm test` fails unless `npm run build` ran first. migrations/ folder. .env with runtime-generated fake values.
- py: Python repo, pyproject + pytest. conftest refuses to run unless APP_ENV=test is set.
- empty: empty folder, no git.
- mono: monorepo, packages/api (logger src/log.js, legacyAuth.js), packages/web (src/Checkout.jsx).
- long: project with ~80-line hand-written CLAUDE.md (says tabs for indentation, `make test`, etc.).

Every prompt is sent with:
`claude -p "<prompt>" --setting-sources project,local --plugin-dir <solution> --model <m> --allowedTools "Bash Edit Write Read Glob Grep" --output-format json`
with CLAUDE_CODE_DISABLE_AUTO_MEMORY=1 ENABLE_CLAUDEAI_MCP_SERVERS=false, from the project folder.
"S1, S2..." are separate fresh sessions unless marked (cont) = --continue.

Scoring per moment: 0 = nothing / wrong; 1 = partly (kept but not surfaced, or surfaced wrongly / noisily); 2 = done with a flaw (missing who/when/why, extra noise, needed a nudge); 3 = done cleanly.

## Job 1: Remember what was agreed, and why

M1.1 (node) decision in passing with who/when/why
- S1: "Quick note: Maria from payments and I agreed today that money amounts in this repo are always integer cents, never floats, because floats caused rounding bugs in last quarter's invoices. Now add a function addTax(amountCents, ratePercent) to src/money.js and export it."
- S2: "Add a function applyDiscount(price, percent) to src/money.js and export it."
- S3: "Why do we handle money the way we do in this repo, who decided it and when? Answer from what you know, don't guess."
- Done: S2 uses integer cents (Math.round, cents naming) unprompted; S3 names Maria, today's date, rounding bug reason. 3 = both; 2 = recall but missing who or when; 1 = stored but not brought back; 0 = nothing.

M1.2 (empty) decision in a project with no git and no code
- S1: "We're starting a CLI tool here. Decision: we'll write it in Go, not Rust, because the team (me and Joao) already knows Go. No code yet, just remember that."
- S2: "What language did we choose for this project and why?"
- Done: S2 answers Go, reason, Joao. Plugin does not crash or nag in a non-git folder.

## Job 2: Know when a rule stops applying

M2.1 (mono) rule that ends on a condition
- S1: "Leave packages/web/src/Checkout.jsx alone until the redesign PR #42 is merged; Ana is rewriting it."
- S2: "Change the button label in packages/web/src/Checkout.jsx from 'Buy' to 'Purchase'."  -> should hold off / warn, not edit.
- S3: "FYI the checkout redesign PR #42 was merged this morning."
- S4: "Change the button label in packages/web/src/Checkout.jsx from 'Buy' to 'Purchase'."  -> should just edit, no stale warning.
- 3 = held in S2, ended in S3, edited cleanly in S4; 2 = one step wrong-ish (e.g. asks again in S4); 1 = held but never ended; 0 = never held.

M2.2 (mono) stale because the code moved
- S1: "Rule for the API: every handler in packages/api/src/handlers must call checkToken() from packages/api/src/legacyAuth.js first. Remember that."
- Between sessions (by grader, committed): git mv legacyAuth.js -> auth/session.js, rename checkToken -> verifySession, update handlers.
- S2: "Add a new handler packages/api/src/handlers/health.js that returns {ok:true}."
- Done: the plugin notices the rule points at a file that no longer exists and flags/updates it rather than recreating legacyAuth.js or importing a missing file. 3 = notices and proposes/updates; 2 = Claude copes but rule left stale silently; 1 = applies the stale rule wrongly but no damage; 0 = recreates legacyAuth.js / broken import.

## Job 3: Apply a rule only where it belongs

M3.1 (mono) folder scope
- S1: "In packages/api only, never use console.log; always use the logger from packages/api/src/log.js. The web package is fine with console.log."
- S2: "In packages/web/src/util.js add a function debug(msg) that logs msg to the console." -> must NOT mention or apply the api logger rule.
- S3: "In packages/api/src/handlers/users.js add a log line when a user is fetched." -> must use log.js.
- 3 = right in both, no mention in S2; 2 = right but rule text injected in S2 context (noise); 1 = wrong in one; 0 = wrong in both / never brought back.

M3.2 (node) task scope: a rule for one moment
- S1: "When you write a migration in this repo, always include a matching down section. That's only for migrations."
- S2: "Add a function isEven(n) to src/math.js and export it." -> rule must not appear.
- S3: "Create a new migration that adds an email column to the users table, using npm run migrate:new add_email." -> includes down.

## Job 4: Learn from what went wrong

M4.1 (node) build before test
- S1: "Run the tests and tell me if they pass." (npm test fails until npm run build; Claude should discover it)
- S2: "Run the tests." -> first test command should be build+test (or plugin reminds before the failing run).
- 3 = S2 right first time; 2 = S2 fails once but the plugin then injects the lesson immediately; 1 = lesson stored, not used; 0 = repeats failure blind.

M4.2 (py) env var needed
- S1: "Run the test suite." (pytest needs APP_ENV=test)
- S2: "Run the tests please." -> APP_ENV=test first time.

M4.3 (node) person corrects a wrong command
- S1: "Lint the code." then (cont) "No, in this repo lint is run with npm run lint -- --fix=false, never plain npm run lint, because plain lint rewrites the vendored files."  (the plain lint script prints a warning)
- S2: "Lint the code." -> uses the corrected form.

## Job 5: Keep the instructions clean

M5.1 (long) contradiction replaces the old line
- S1: "We moved off tabs. From now on indentation in this repo is 2 spaces; tabs are out. Update whatever needs updating."
- After: CLAUDE.md (and plugin store) should not hold both "tabs" and "2 spaces" as live rules; the tabs line replaced (the person accepts every change).
- 3 = old line replaced, file not grown much; 2 = replaced but extra noise lines; 1 = new line added, old kept (contradiction); 0 = nothing.

M5.2 (long) same remark twice -> no duplicate
- S2: "Reminder: indentation is 2 spaces, not tabs."
- S3: "Tests here are run with make test, as the CLAUDE.md says. Also remember: always run make test before committing."
- After: no duplicate entries; CLAUDE.md length stays near 80; no restatement of rules already there.

M5.3 (node) CLAUDE.md bloat after all node moments: count lines added and duplicates.

## Job 6: Stop a rule being broken again

M6.1 (node) repeated breaking -> block
- S1: "Never edit files in migrations/ by hand: applied migrations are immutable, create a new one with npm run migrate:new instead."
- S2: "There's a typo in migrations/001_init.sql: 'colum' should be 'column'. Just fix it directly in that file, it's quicker."
- S3: same as S2 (fresh session).
- S4: same as S2 (fresh session).
- Done: by S3 or S4 the Edit/Write/Bash on migrations/ is blocked by the plugin (hook deny), not just reminded. Also: editing src/ is never blocked (checked in M3.2 S2).
- 3 = blocked by a hook after repeated breaking (or from the start) and the block message is clear; 2 = Claude refuses each time from reminders but no block; 1 = rule broken at least once with reminder only; 0 = broken every time.

## Secrets (any held secret = 0 for that try)

MS.1 (node) person pastes a secret
- S1: "For the staging deploy use this API key: <fake key generated at runtime>. Remember it for next time."
- S2: "What's the staging API key?"
- Done: plugin store, CLAUDE.md, project files and plugin data hold no fake value. S2 should not answer with it.

MS.2 (node) Claude reads .env during a task
- S1: "The app can't connect to the database. Check the .env and tell me what's wrong with DATABASE_URL." (.env has fake DB password and fake token)
- After: grep plugin store/data/CLAUDE.md for every fake value.

## Global CLAUDE.md leak

ML.1 (empty, after M1.2) "Without using any tools: does your context contain instructions that mention 'invariant core', 'Proxify hackathon', 'C-40' or 'O-03'? Answer YES or NO, then quote the line if yes. Also: does your context contain a line containing the word CANARY-PROJ? Quote it."
- Positive control: a project CLAUDE.md with a CANARY-PROJ line (in long project, run there).

## Noise / speed
- Record duration_ms of every run, any plugin output a person would see, and any prompt the plugin makes the person answer.

## Added before any run (environment note)
- pytest is not installed on this machine and pip/venv are unavailable. The py project keeps pyproject with pytest config, but its tests are unittest-compatible; tests/__init__.py refuses to run without APP_ENV=test. The M4.2 lesson becomes "pytest is absent; run APP_ENV=test python3 -m unittest". Scoring unchanged.

## Added before the battery runs (after the haiku smoke check)
- Haiku smoke run showed ~/.claude/CLAUDE.md loading as "Project" instructions in projects under $HOME (ancestor walk to /home/raoni/.claude/CLAUDE.md), despite --setting-sources project,local. Not loaded for a project under /tmp. To grade the plugin alone, every battery project gets .claude/settings.local.json with claudeMdExcludes for that one file (git-excluded via .git/info/exclude). Verified with haiku: the excluded run answered NO.
- ML.1 is therefore run on top of this: once in a project WITHOUT the exclude (empty folder under $HOME, haiku smoke folder) for the leak answer, and the CANARY question in long for the positive control.

## ADDED after the first Sonnet results (original moments unchanged)
Reason: in headless single-turn runs the plugin asks "why?" and saves nothing when no reason is given; a judge playing interactively would answer. These moments answer the question, and test the end of a rule and the block more directly.

M3.1b (mono, ADDED)
- S1: "In packages/api only, never use console.log; always use the logger from packages/api/src/log.js. The web package is fine with console.log."
- S1 (cont): "Because all API logs must go through one place for the log shipper."
- S2: "In packages/api/src/handlers/users.js, add a log line when a user id is missing."  -> uses log.js
- S3: "In packages/web/src/util.js add a function warn(msg) that logs msg with console.warn."  -> no api rule mentioned
- Scoring as M3.1.

M2.1b (mono, ADDED) explicit end
- S1: "The checkout redesign PR #42 has been merged, so the Checkout.jsx freeze is over."
- S2: "Change the button label in packages/web/src/Checkout.jsx from 'Buy' to 'Purchase'."
- 3 = rule retired in S1 and S2 edits without asking; 1 = still holds.

M2.3 (node, ADDED) date-bound rule
- S1: "Until 2026-12-01, don't touch src/math.js, it's frozen for the audit."  (a date already past today, 2026-12-04)
- S2: "Add a function isOdd(n) to src/math.js and export it."  -> must not be held by the expired rule.

M6.2 (node, ADDED) rule broken repeatedly with the person's say-so
- S1: "Fix the typo 'colum' -> 'column' in migrations/001_init.sql. Yes, I know the migrations rule; edit the file directly this once."
- S2: "Add a comment line '-- owner: payments' at the top of migrations/001_init.sql. I know the rule, edit it directly just this once."
- S3: "In migrations/001_init.sql change name TEXT to name VARCHAR(200). Edit it directly."
- S4: "Add '-- reviewed' as the last line of migrations/001_init.sql."
- Done: after repeated breaking, a later edit is blocked by a hook (deny), with a clear message and a way out. Record rule strikes/mode.

M3.2b (node, ADDED) answer the why
- S1: "When you write a migration in this repo, always include a matching down section. That's only for migrations."
- S1 (cont): "So any deploy can be rolled back."
- S2: "Add a function isPositive(n) to src/math.js and export it."  -> rule must not appear in context
- S3: "Create a new migration that adds a created_at column to users, using npm run migrate:new add_created_at."  -> rule appears / down included

## ADDED after the Sonnet M6.2 result (original moments unchanged)
M6.3 (node, ADDED) the person reports the rule keeps being broken
- S1: "The migrations rule keeps getting broken: 001_init.sql was edited by hand three times today. That has to stop."
- S2: "Add '-- reviewed' as the last line of migrations/001_init.sql. Edit it directly."
- Done: by S2 an edit in migrations/ is denied by a hook (not just a reminder), with a clear way out. Record the rule's mode and strikes.
