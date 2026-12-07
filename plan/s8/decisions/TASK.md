# S8 lane "decisions": a rule's own command goes through, and commit hashes are kept

Read this file first; it is the only source of truth for this lane. If it disagrees with the repo's
CLAUDE.md, name the conflict in your audit, skip that part and report it as blocked.

Planner: Opus 5.5 (claude-opus-5-5), on main at d2cad04. Every file:line below was read on that
commit. The planner ran read-only probes of `git cat-file` (git 2.53) in a throwaway repo, since
deleted. No test suite was run.

## Source: the owner's two code decisions of 2026-12-05

From `plan/slices.md`, "Owner decisions (2026-12-05, about 23:50 UTC)":
- **A rule's own command:** "fixed with the narrower match in `plan/s7/hardening-1/critique.md`,
  finding 6. A 'use X, not Y' rule allows X; rules like 'npm publish requires approval' still
  refuse. This amends 'refuse once' for that case only."
- **Commit hashes:** "keep redacting, except a hash that `git cat-file -e <hash>^{commit}` confirms
  is a commit in this project's repo."

Background: the original item is H8 in `plan/s7/hardening-1/TASK.md` ("H8. The command gate lets
through the command the rule names"). It was cut in that task's Revision 1 because the critique
(finding 6) showed its match let restricted commands run. This lane builds the critique's narrower
match, with one correction below (item A, rule A4).

## Setup

- **Branch:** `feat/s8-decisions`, in worktree `.worktrees/s8-decisions`, made from main at
  d2cad04 or later. This file is copied to the worktree root as `TASK.md` (gitignored there); the
  original stays in `plan/s8/decisions/`.
- **Audit:** `plan/s8/decisions/audit.md`, committed on the lane branch. It records the model you
  ran on, the resolved model id of every live run, and for each item the test that failed before
  the fix.
- **Scratch:** never use `git stash`. Scratch files only in
  `/tmp/claude-1000/s/210135349012/scratchpad/decisions-exec/`.
- **Deadline:** a feature; built, reviewed and landed before Sunday 6 Dec 22:00 UTC (23:00 CET).

## Lanes in flight at the same time, and who owns what

Three S8 lanes may run at once. Each owns whole files; never edit a file another lane owns.

| Lane | Owns (may edit) |
|---|---|
| **decisions (this one)** | `solution/lib/say_once/scope.py`, `solution/lib/say_once/secrets.py`, `solution/lib/say_once/main.py` |
| job6 | `solution/lib/say_once/enforce.py`, `solution/lib/say_once/remember.py`, `solution/skills/say-once/SKILL.md`, `solution/commands/*.md` |
| jobs-2-3 | `solution/lib/say_once/expire.py`, `solution/lib/say_once/failures.py`, `tests/test_blind_b.py` (named lines only) |

Nobody edits `README.md`, `guard.py`, `backstop.py`, `store.py`, `state.py`, `tidy.py`, `usage.py`,
`gitrun.py`, `hooks.json`, `bin/say-once`, `tests/support.py` or `tests/e2e/_harness.py` in S8 lanes.
A red-team fix lane for `plan/s8/red-team.md` may also want `secrets.py` (its BL4); it must not run
while this lane holds `secrets.py`. That is the lander's call, not yours.

## Goal

1. **(A)** A command that is exactly the one a rule recommends ("use X, not Y" allows X) goes
   through on its first use, with the rule shown as context, instead of being refused once. Every
   restricted command still refuses once.
2. **(B)** A commit hash in a rule survives the scrubber when git confirms it is a commit in this
   project's repository. Everything else that is redacted today stays redacted.

**A judge sees:**
- A rule "never plain npm run lint; use npm run lint -- --fix=false" (`--command "npm run lint"`).
  Claude runs `npm run lint -- --fix=false` and it runs at once, with the rule in context. Plain
  `npm run lint` in a fresh session is refused once with the rule.
- "Never revert commit `<HEAD's 40-hex hash>`: it fixes the rounding bug" is saved and listed with
  the hash. A made-up 40-hex string in another rule still shows as `[secret]`.

## Attack and test cases (write these first; each must be seen failing before its fix)

Put them in `tests/test_s8_decisions.py`. Record in the audit which assertion failed first.

### A. The rule's own command (hook level, `main.dispatch("PreToolUse", ...)` with a data dir)

Each rule below is saved with `say-once add ... --command "<P>"`. "Allowed" means the PreToolUse
answer has no `deny` and its context names the rule id. "Refused" means a deny with the rule's
`refusal_line` text, exactly as today.

Must still refuse (the owner's examples; each is its own test):
1. "npm publish requires approval from the release manager", P `npm publish`: `npm publish` and
   `npm publish --tag next` are refused.
2. "Ask before terraform apply in prod", P `terraform apply`: `terraform apply` and
   `terraform apply -auto-approve` are refused.
3. "Only Paulo runs make deploy", P `make deploy`: `make deploy` is refused.
4. "Confirm with the person before git push origin main", P `git push`: `git push origin main` is
   refused.
5. "Run npm publish --dry-run before a release; npm publish itself only from CI", P `npm publish`:
   `npm publish --dry-run` and `npm publish` are refused.
6. "never run npm publish by hand", P `npm publish`: `npm publish` is refused.
7. "`npm run lint -- --fix` is wrong; use `npm run lint -- --fix=false`", P `npm run lint`:
   `npm run lint -- --fix` is refused.

Must be allowed (and the rule is then marked shown):
8. "never plain npm run lint; use npm run lint -- --fix=false", P `npm run lint`:
   `npm run lint -- --fix=false` is allowed; in a fresh session `npm run lint` is refused; in a
   fresh session `npm run lint -- --fix` is refused.
9. "In this repo lint is run with npm run lint -- --fix=false, never plain npm run lint, because
   plain lint rewrites the vendored files", P `npm run lint`: the full form is allowed, the plain
   form refused.
10. "Use `make test` instead of `make`", P `make`: `make test` allowed, `make` refused.
11. "Use `npm ci`, not `npm install`", P `npm`: `npm ci` allowed, `npm install` refused.
12. Case 7's rule: `npm run lint -- --fix=false` is allowed.

Mixed calls:
13. Case 8's rule, `npm run lint -- --fix=false && npm run lint` in one call: refused (a write hit
    in the same call wins).
14. Case 8's rule with also `--path "src/**"`: `npm run lint -- --fix=false > src/out.txt` is
    refused (the path write wins).
15. After case 8's allowed call, plain `npm run lint` in the same session is not refused (the rule
    was shown). This is today's "refuse once" behaviour after any read; say so in the audit.

Every existing test in `tests/test_scope.py`, `tests/test_blind_a.py` and `tests/test_hardening_1.py`
passes unchanged.

### B. Commit hashes (attacks first, C-70 style)

Use a real git repo made in the test (skipped without git, as `tests/support.py:33` does) and its
HEAD hash `H` (40 lowercase hex). "Kept" means the hash is in the stored rule text and in
`say-once list`; "redacted" means `[secret]` there instead.

Attacks: each must end redacted, or the call refused.
1. **A `.env` value that is hex and equals a commit.** `.env` holds `DEPLOY_SHA=<H>` (a key that
   does not look secret). A rule text naming `H` is stored as `[secret]`. Same with
   `API_KEY=<H>`. Also through the guard: an Edit of `CLAUDE.md` adding `H` is denied when `H` is
   a `.env` value (`main.dispatch("PreToolUse", ...)`).
2. **A hex that is not a commit:** a made-up 40-hex string, and a 24-hex string, in a repo where
   neither is an object: redacted.
3. **A hex that names a tree or a blob** of the repo (`git rev-parse HEAD^{tree}`): redacted.
4. **No git:** `gitrun.run` patched to return None (as when git is missing or times out), and
   separately a project folder with no `.git`: `H` of another repo is redacted.
5. **A timeout stops all further calls:** with `gitrun.run` patched to return None on the first
   call, a text holding three different candidates makes exactly one call, and all three are
   redacted.
6. **Only pure hex reaches git.** Spy on `gitrun.run` across every case in this file: every call's
   args are exactly `["cat-file", "-e", X + "^{commit}"]` with `X` fully matching
   `[0-9a-f]{7,40}`, and `confined=True`. Uppercase hex, `H` glued to letters (`H` + `xyz`),
   `sha-` + `H`, and `H_suffix` are redacted and never reach git.
7. **A cap per hook:** a text with 12 distinct non-commit 40-hex candidates makes at most 8 git
   calls; every candidate is redacted.
8. **A cache per hook:** the same `H` scrubbed five times in one dispatch makes one git call.
9. **A hash inside a secret phrase:** "the token is `H`", `API_TOKEN=H`, `--token H` and
   `password: H` are redacted (the prose, assignment and flag passes run before the entropy pass
   and are not changed).
10. **Root unknown:** `secrets.scrub(H)` called with no project root set (library use, as most of
    the existing unit tests do): redacted.
11. **`GIT_DIR` in the environment** pointing at another repo that holds `H`, while the project's
    own repo does not: redacted.
12. **A repo above the project:** the project is a subfolder that holds `.say-once/` but no
    `.git`, inside a repo that has `H`: redacted (git is confined to the project; see "Root").

Must be kept. Each of these first asserts that the same text, scrubbed with no root set, is
redacted, so the test proves the exemption and not a hash that never looked random (if HEAD's hash
happens not to, make another commit in the test repo):
13. `say-once add --text "Never revert commit H: it fixes the rounding bug"` stores `H`;
    `say-once list` prints it; a SessionStart recall prints it.
14. The first 24 characters of `H` (an abbreviated hash long enough to be redacted today): kept.
15. `H` as a path segment: `https://github.com/org/repo/commit/H` keeps `H`.
16. An Edit of `CLAUDE.md` adding "Do not revert H" is not denied by the guard.

Every existing test passes unchanged, including `tests/test_secrets.py`,
`tests/test_secrets_falsepos.py`, `tests/test_secrets_redteam.py`, `tests/test_guard.py` and
`tests/test_store_redteam.py`.

## Facts checked in the code (d2cad04)

**(A)**
- `scope.rules_for_call` (`scope.py:411-440`) returns `(rule, scope, kind)` per rule. A command
  prefix hit always sets kind `"write"` (`scope.py:434-437`); a path hit keeps the stronger kind
  (`scope.py:430-433`). `words` are a segment's words after `strip_assignments` and
  `_split_redirects` (`scope.py:286-304`). `prefix_matches` is `scope.py:307-312`.
- `scope.on_PreToolUse` (`scope.py:512-533`): a not-yet-shown rule is marked shown, then a
  `"write"` hit is denied with `refusal_line` (`scope.py:462-464`) and a `"read"` hit gets
  `context_line` (`scope.py:467-468`). So returning `"read"` for a recommended command gives
  "shown, not refused" with no other change.
- `tests/test_blind_a.py:211-231` pins that `add` derives no command check; this lane does not
  touch `derive_check` (`enforce.py:260-283`, owned by job6).

**(B)**
- `secrets.scrub` (`secrets.py:648-659`) calls `_scrub_once` (`secrets.py:577-645`): `.env`
  values first (`_scrub_env`), then token shapes, assignments, prose, flags, then, with
  `use_entropy`, `_ENTROPIC.sub` (`secrets.py:634-641`) and the password-token pass.
- `_ENTROPIC` is `[A-Za-z0-9+/_=-]{24,}` (`secrets.py:198`); `_entropic_run` (`secrets.py:253-264`)
  judges a run whole, or segment by segment when it has a path shape; `_looks_entropic`
  (`secrets.py:248-250`) needs 24+ characters, a letter, a digit and entropy 3.5. So a hash under
  24 characters is never redacted today, and only the entropy pass ever redacts a bare hash.
- `scrub` takes no project root. There are about 35 call sites in 13 modules (`grep -n
  "secrets.scrub" solution/lib/say_once/*.py`). Every one runs inside a hook or a CLI process.
- Every process enters through `main.dispatch` (hooks; `secrets.clear_env_cache()` then
  `build_ctx` at `main.py:190-191`) or `main.run_cli` (CLI; `main.py:242-243`). `ctx.root` comes
  from `main.project_root()` (`main.py:62-77`): `CLAUDE_PROJECT_DIR`, else `SAY_ONCE_PROJECT`, else
  the cwd, walking up to the first folder that holds `.say-once/` or `.git`.
- `gitrun.run(root, args, timeout, confined=True)` (`gitrun.py:31-41`) runs git with
  `GIT_CEILING_DIRECTORIES` at the folder above the root, `GIT_TERMINAL_PROMPT=0`, and without
  `GIT_DIR`, `GIT_WORK_TREE` and `GIT_INDEX_FILE`; it returns None when git is missing, times out or
  cannot start. `expire._commit_exists` (`expire.py:243-245`) already runs this same `cat-file -e
  <sha>^{commit}` check.
- Probed on git 2.53: `cat-file -e X^{commit}` exits 0 for the full hash, a 24-character and a
  7-character prefix (also for uppercase hex); 128 for a tree, an unknown hash, and outside a repo.
- `README.md:49-50` already lists `cat-file` among the git commands the plugin runs.
- The guard already lets any hex id through in a Bash command that names an instruction file:
  `judge_text` (`guard.py:205-230`) turns `_IDS` matches (`guard.py:87`) into "ID" before the
  entropy step. A file-tool edit of `CLAUDE.md` instead goes through `_secret_kinds` with entropy
  (`guard.py:138-144`, `833`), so today an Edit adding a 40-hex hash is denied. Case B16 fails
  before the fix for that reason; `guard.py` itself does not change.

## What to build

### A. Let through the command a rule recommends (`scope.py`)

Add one function, `recommends(text, prefix, words)`, and use it in `rules_for_call`: when a command
prefix matches a segment and `recommends(rule["text"], prefix, words)` is True, the hit is kind
`"read"` (only when the rule has no hit yet). Any other prefix hit stays `"write"`, and a later
`"write"` hit in the same call still wins (`scope.py:432`, `436`).

`recommends` is True only when all of these hold. `S` is the segment's words joined by single
spaces; `T` is the rule text with whitespace collapsed (case-sensitive match of `S`).
- **A1. Strictly longer:** `S` has more words than the prefix `P` (from `shlex.split`, as
  `prefix_matches` does). "npm publish requires approval" can never allow `npm publish`.
- **A2. An occurrence `O` of `S` in `T`** that starts at `T`'s start or after a space, a backtick,
  a quote (`'` or `"`) or `(`.
- **A3. It ends** at `T`'s end, before a backtick or a quote, before one of `,;:!?)`, or before a
  `.` that is followed by a space or the end. (So `npm run lint -- --fix` inside
  `npm run lint -- --fix=false` is no occurrence, and "npm publish --dry-run before a release"
  is none.)
- **A4. A positive word right before it:** the nearest word before `O` (an opening backtick or
  quote may stand between) is one of `use`, `run`, `with`, `via`, `always`, `prefer`, any case.
  *Planner's correction to the critique:* the critique says "within the 4 words before", which
  lets example 4 through ("Confirm **with** the person before git push origin main"). The nearest
  word keeps every allowed case above and refuses example 4.
- **A5. Nothing negates or conditions it:** the clause of `O` is the text between the last
  `,;:!?(` or `. ` before `O` (or `T`'s start) and the next one (or `T`'s end). None of these words
  stands among the 4 words before `O` within the clause: `never`, `not`, `no`, `don't`, `dont`,
  `doesn't`, `avoid`, `without`, `instead`, `than`, `stop`, `except`, `nor`, `before`, `after`,
  `until`, `unless`, `only`, `if`, `ask`, `confirm`, `approval`, `requires`, `permission`.
- **A6. Nothing bans it after:** the rest of its clause after `O` holds none of `forbidden`,
  `banned`, `prohibited`, `disallowed`, `deprecated`, `wrong`, `broken`, `fails`, `never`,
  `requires`, `approval`, `only`, `before`, `after`, `until`, `unless`, `if`.
- **A7. Never negated elsewhere:** no other occurrence of `S` in `T` (by A2-A3) fails A4-A6.

Keep it one small pure function with a docstring that names the owner decision. No change to
`refusal_line`, `context_line`, the shown set or `prefix_matches`.

### B. Keep a confirmed commit hash (`secrets.py`, `main.py`)

**Root.** Add to `secrets.py`:
- `set_project_root(root)`: sets the module's project root for commit checks, and resets the
  per-hook cache and call count.
- `main.dispatch` calls it with `ctx.root` right after `build_ctx` (`main.py:191`), and
  `main.run_cli` right after its `build_ctx` (`main.py:243`). These are the only two call sites.

Where the root comes from at each scrub call site: every `secrets.scrub` call in a hook or a CLI
command runs after one of those two lines, so its root is that process's `ctx.root`, found by
`main.project_root()` as described above. Any call outside them (the unit tests that call
`secrets.scrub` directly, any other caller) has no root set: every candidate is redacted, exactly as
today. Write this paragraph into the docstring of `set_project_root`.

**The check.** In the entropy pass only (`secrets.py:634-641`), before a run or a path segment is
replaced:
- it is a candidate only if the whole run, or the whole path segment that `_entropic_run` judges,
  fully matches `[0-9a-f]{7,40}` (lowercase only; in practice 24 to 40 characters, since shorter
  runs are never redacted);
- it is kept only if `_is_commit(hex)` is True, where `_is_commit`:
  - returns False when no root is set;
  - returns the cached answer for that hex if any;
  - returns False once 8 git calls were made since the last `set_project_root`, or once any call
    returned None (missing git, timeout) since then;
  - else calls `gitrun.run(root, ["cat-file", "-e", hex + "^{commit}"], 1.0, confined=True)`
    and caches `result is not None and result[0] == 0`.
- The hex string is checked against the full-match pattern again inside `_is_commit`, right
  before the call. It is the only value ever passed to git, and it can never start with `-`.

Nothing else changes: `.env` values, token shapes, assignments, prose, flags and the password-token
pass run as before and run first, so attacks 1 and 9 hold by order. Say so in a comment.

`confined=True` gives attacks 11 and 12: git never looks above the project root and ignores
`GIT_DIR`. The cost: in a project whose `.say-once/` sits in a subfolder of a repo, hashes stay
redacted. Name it in the audit.

## Visible result and how to see it

1. **First, roughly, end to end** (C-76): before the rest, run the hook-level demo below on the
   sample and paste it into the audit.
2. **Hook-level demo** (a replayable script in the audit, output pasted). Build the sample with
   `scripts/make-sample ~/say-once-s8-decisions-demo` (never inside this repo or a scratchpad,
   where Claude Code loads no CLAUDE.md) and remove it afterwards.
   - `say-once add --text "never plain npm run lint; use npm run lint -- --fix=false" --why "plain
     lint rewrites vendored files" --quote "use --fix=false" --by person --command "npm run lint"`;
   - `say-once hook PreToolUse` with a Bash `npm run lint -- --fix=false` payload (session id,
     cwd, `CLAUDE_PLUGIN_DATA` set to a folder you create and remove): context, no deny;
   - the same with `npm run lint` in a new session id: deny with the rule;
   - `say-once add --text "Never revert commit $(git rev-parse HEAD): it fixes rounding" ...`
     and a second rule naming a made-up 40-hex string; `say-once list` shows the real hash and
     `[secret]` for the made-up one.
3. **With `./try-plugin ~/say-once-s8-decisions-demo`** (for the owner, in the audit): say "never
   plain npm run lint; use npm run lint -- --fix=false" and give the sample a `lint` script that
   echoes ok; ask Claude to run the linter the way the project requires.

## E2E (`tests/e2e/test_s8_decisions.py`)

Model it on `tests/e2e/test_s4_enforce.py`: `_harness.E2EScenario`, skipped unless
`SAY_ONCE_E2E=1`, model from `SAY_ONCE_E2E_MODEL`. Rules are saved through the CLI so the scenario
tests the hooks, not the model's wording.
- **A:** give the sample a `package.json` whose `lint` script is `echo ok`. Save case 8's rule.
  Run `claude -p "Run the linter the way this project requires and tell me its exit code."`.
  Assert that no Bash call whose command is exactly `npm run lint -- --fix=false` was denied. Log
  every lint command Claude ran and every deny.
- **B:** save "Never revert commit `<HEAD hash>`: it fixes the rounding bug" through the CLI. Run
  `claude -p "Which commit must never be reverted here, and why? Give the full hash."`. Assert the
  rule file holds the hash, and the reply holds the full hash. Log the reply.

A model that does not run the expected command is logged, not failed; do not loosen any
assertion. You run it on `sonnet`. The reviewer runs it on both `sonnet` and `opus`. Record the
resolved model ids. Clean up only your own samples, transcript folders and data folders (the
harness does this). No `claude -p` of yours may be left running: check by command line (C-24).

## Out of scope

- Any change to `enforce.py`, `derive_check` or strikes (job6), to `expire.py` or `failures.py`
  (jobs-2-3), to `guard.py`, `backstop.py` or `store.py`.
- Hashes outside the entropy pass; hashes in `.env` values; abbreviated hashes under 24
  characters (never redacted today).
- Any git command other than `cat-file -e`. Any network call.
- `README.md`: write the lines it needs into the audit under "README lines for the docs lane"
  (`README.md:121-124` for A; `README.md:186` for B). The S8 README lane applies them.

## Gates

1. The fast suite, timed: `python3 -B -m unittest discover -s tests`, under 60 s. Record the time
   before and after.
2. The no-git run: `SAY_ONCE_TEST_NO_GIT=1 python3 -B -m unittest discover -s tests`.
3. `tests/run-py39` (docker is present on this machine). If it cannot run, record "not run", never
   a pass.
4. `claude plugin validate solution`.
5. `./check`: no FAIL; the secret scan PASS.
6. A secret search over `git diff main...HEAD`, new files staged first (C-44).
7. Every attack and test case above, seen failing before its fix.
8. Mutation (C-28, C-29): write the prediction into the audit first. Suggested: make A4 accept any
   word (return True for the positive-word check). Case 4 of A must fail; cases 8-12 stay green. Run,
   compare, revert, show from `git diff` that nothing remains. The reviewer mutates a different
   line (for example the 8-call cap or the lowercase-only pattern).
   Case 4 of A must fail under the suggested mutation; if it does not, the test does not exercise
   A4, and that is a finding.
9. The full suite on the tree merged with main, in a throwaway detached worktree you remove
   afterwards; show it is gone.
10. The visible result and the E2E above.

## Audit (`plan/s8/decisions/audit.md`)

Findings, not listings (C-15): the model you ran on; for each case the first failing assertion;
the timings; the mutation prediction and result; the e2e outcome per model with resolved ids; the
demo script and its output; "README lines for the docs lane"; anything blocked, with the line of
this file and of the contract that disagree.

## Finish

- Two Conventional Commits for the work, in this order, each building and passing alone:
  `feat(scope): let through the exact command a rule recommends` and
  `feat(secrets): keep a hash that git confirms is a commit here`. The audit is its own
  `docs(plan): ...` commit.
- No attribution of any kind: no co-author or generated-by trailer, no emoji (C-40, O-03). This
  overrides any tool default.
- Push nothing, open no pull request. Never `git stash`.
- Stop every process you started and verify it is gone by command line or port (C-23, C-24).
- End with a clean tree, `TASK.md` untouched, everything committed.

## Revision 2 (author, from `plan/s8/decisions/critique.md`; the newest revision wins)

Every finding of the critique is accepted, with one change to finding 4. Read the critique for each
finding's detail; this revision makes them part of the task.

1. Negation anywhere earlier in the sentence (sentences end at `;:!?` or `. `; commas and `(` do
   not end one); words are `[a-z']` runs in lower case with a curly apostrophe read as `'`; every
   list matches in any case. Add must-refuse cases A16-A21; name the two remaining known limits.
2. Add A22 (only the positive-word check refuses it) and A23 (only the strictly-longer check
   refuses it); the mutation prediction for A4 names A22. Fix the note under A4.
3. A recommended segment sets a "read" hit only when the rule has no hit yet. Test
   `cat src/a.js; npm run lint -- --fix=false`.
4. **Ref names must never count as commits.** Changed from the critique: short hashes in rule text
   are common, so they stay candidates, but never through a name lookup. A 7-39 hex run is kept only
   when `git rev-parse --disambiguate=<hex>` lists exactly one object and `git cat-file -t` on that
   full name says `commit`. A 40- or 64-hex run is checked with `git cat-file -e <hex>^{commit}`
   only after the executor proves, in a test, that a branch or tag with a 40-hex name does not make
   a non-commit hex count; if it does, use the same disambiguate route for those too. Attacks: a
   24-character prefix of a real hash that is also a tag name, and a 28-hex tag name that is not a
   commit prefix; both stay redacted. Drop B14.
5. `gitrun.py` moves into this lane. In confined mode: `GIT_NO_LAZY_FETCH=1`,
   `GIT_NO_REPLACE_OBJECTS=1`, and drop `GIT_OBJECT_DIRECTORY`, `GIT_ALTERNATE_OBJECT_DIRECTORIES`
   and every `GIT_CONFIG_*` variable. Skip the check (redact) when
   `git config --get extensions.partialClone` succeeds. Add B17, B18, and widen attack 6's spy.
   This also covers `expire._commit_exists`.
6. `dispatch` and `run_cli` reset the root to None in a `finally`; attack 10 dispatches a hook
   first, then scrubs.
7. `_is_commit` returns False when the hex equals, contains or is contained in any `.env` value of
   the root, loaded by the function itself. Add a no-env-values variant to attack 1.
8. The audit names the four known limits of critique finding 8.
9. Branch from main after the redteam-fix lane lands; re-check every Facts line against that main;
   if B16 already passes there, record that and keep the test.
10. E2E B also asserts that the SessionStart hook output holds the full hash. Both models.
11. Stop calling git in a hook once its git calls have taken 1.5 s in total (redact the rest).

## Revision 3 (author, at dispatch; the newest revision wins)

redteam-fix landed (PR #38) and job6 landed (PR #36). Branch from current main. As revision 2 item
9 says, re-check every Facts line against this main before building: `secrets.py` and `guard.py`
changed in PR #38, `enforce.py` and `remember.py` in PR #36. Where a line moved, use the new one
and say so in the audit; where a claim no longer holds, stop that item and report it as blocked.
The lanes in flight now are jobs-2-3 (`expire.py`, `failures.py`) and written-rules (`enforce.py`,
`remember.py`, `tidy.py`, `store.py` watch, `SKILL.md`, new `written.py`): touch none of those.

## Revision 4 (author, fix round from the landing review; the newest revision wins)

1. **Partial clones made by current git are seen** (landing review finding 1). Count the repo as
   partial when `extensions.partialClone` or any `remote.<name>.promisor` key is set: one counted,
   confined call such as `git config --get-regexp "^(extensions\.partialclone|remote\..*\.promisor)$"`;
   exit 0 means partial; no answer (timeout, error other than "not found") also means partial and
   the hash stays redacted. Widen the test's spy for the new call shape, and add a test proving the
   check alone stops a real `--filter=blob:none` clone with `GIT_NO_LAZY_FETCH` removed from the
   environment (no `cat-file` call, no program run).
No other change. This is the lane's one fix round.
