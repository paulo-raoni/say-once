# S7 lane "hardening-1": close the open secret paths, end a branch rule on a fast-forward, stop three kinds of noise

Read this file first; it is the only source of truth for this lane. If it disagrees with the repo's
CLAUDE.md, name the conflict in your audit, skip that part and report it as blocked.

Planner: Opus 5.5 (claude-opus-5-5), on main at a89853e. Every file:line below was read on that
commit. The planner also ran these probes, read-only, on main's code:
- `guard.bash_writes_*` and `secrets.scrub` on the commands and phrases quoted below;
- a reproduction of H6 in a throwaway repo under the planner's scratchpad, since deleted.

No test suite was run.

## The open items, and the pick

Each item was checked against the code on a89853e. Likelihood is how likely a judge running the
plugin is to hit it. Cost is the executor's time: S is under 45 min, M is 45 to 90 min, L is more.

**Already fixed on main (dropped from the list):**
- the `add` overlap print is scrubbed: `remember.say`, `remember.py:170-177`;
- `python3 -c` naming `.say-once` is refused: `guard.py:41-43`, `294-302`;
- recall lines are scrubbed once, in `main.build_output` (`main.py:118-160`);
- NotebookEdit and `Claude.md` on CLAUDE.md are covered: `guard.py:9`, `96-106`, `110`;
- the backstop with no baseline is handled: `backstop.py:499-521`;
- the S1 e2e helper's deletes now go through `tests/e2e/_harness.py:129`;
- the `.say-once/` notes are in the README: `README.md:80`.

| # | Item (source) | Job | Likely | Cost | Pick |
|---|---|---|---|---|---|
| H1 | `/usr/bin/python3 -c`, a backticked one-liner, or `python3 - <<EOF` writes CLAUDE.md from `.env` or the environment, and is not refused (cleanup critique; red team partials) | Secret | low | S | **yes** |
| H2 | `cat .[ef]nv >> CLAUDE.md` and other bracket classes are not seen as an env file (secrets-instr review) | Secret | low | S | **yes** |
| H3 | A random password ending in `@<digits>` is let through as a version, even after "password" (secrets-instr fix-round review) | Secret | low-med | S | **yes** |
| H4 | `.env` keys `DBPW`, `PSK` and `JWT` are not secret names, so a plain-word value under them is not matched (secrets-instr review) | Secret | low | S | **yes** |
| H5 | `--password X` and `mysql -pX` are not redacted (S1 review of fixes; `README.md:200`) | Secret | low-med | M | **yes** |
| H6 | A branch rule never ends when the branch is merged by fast-forward and its commits are older than the rule. The rule is even disarmed (S5 landing review; reproduced) | J2 | **high** | M | **yes** |
| H7 | `find .say-once -type f -exec cat {} \;` is refused as an edit (blind grading finding 7) | J3, noise | **high** (Opus, twice) | S | **yes** |
| H8 | The command gate refuses the exact command the rule asks for (`npm run lint -- --fix=false`) (blind grading finding 5) | J4, noise | med-high | M | **yes** |
| H9 | `session-*.json` and `.lock` files pile up in the data folder, never pruned (blind grading finding 11; readme critique) | J5 (data folder) | med | S | **yes**, cut first |
| — | `user:X@host` without a scheme; `Bearer` under 20 characters; "api key (X)"; "is not X" after a state word | Secret | low | M-L | no: false positives on image digests (`python:3.11-slim@sha256:…`); best effort (`README.md:200-201`) |
| — | False refusals: "the token is a JWT…", "the API key is a string." | J5 | low | M | no: never a leak; prose heuristic |
| — | A path that really existed is still raised every session (finding 6, remnant) | noise | med | M | no: needs a cross-session record in the data folder; next lane |
| — | Squash or rebase merges, and a text condition whose branch is deleted before any session sees it | J2 | med | L | no: patch-id work and a new store field (S1 schema) |
| — | Save-time "after …" nudge on "after the tests pass"; "every time" cue fires one hidden line | noise | med | M | no: heuristic, no clean fix |
| — | Claude could write `unblock_ok` into the session file; disguised lifts | J6 | low | L | no: hand-crafted only |
| — | A why ending in "." prints "before.;" (in the CLAUDE.md block, `store.py:313-320`) | J5 | med | S | no: changing `rule_line` changes every rendered block; needs a check against the hand-edit detection first |
| — | Without Python 3.9+, the CLI exits 0 silently (`bin/say-once:36-41`) | — | low | S | no: low likelihood; next lane |
| — | Readability items, `GIT_TIMEOUT`, `remember.py:96` state keys, tidy same-second tie, the 64 KiB cap one byte loose, a missing `web/legacy/page.html` in `make-sample`, the backstop's weak hits | — | low | — | no: no job score |
| P1 | Redact commit hashes or exempt them | Secret | — | — | **Paulo** (`plan/waiting-for-paulo.md`) |
| P2 | Stop blocks every time, or once per turn | Secret | — | — | **Paulo** |
| P3 | A plain word as a command's second word (`deploytool <pw>`, `sshpass hunter2`) in a lesson | Secret | — | — | **Paulo** |
| P4 | The plugin replaces a secret's line in CLAUDE.md itself | Secret | — | — | **Paulo** |
| P5 | The hint line after `add` | J6 | — | — | **Paulo** (decided; his to overrule) |
| P6 | The fast suite takes 21 s against a 10 s budget (`plan/s7/ext-2/audit.md:60`) | — | — | — | **Paulo**: raise the budget, or a speed lane |

Owner trades, kept as they are: a short value glued to letters; "the" as a state word; seven common
passwords skipping the central pass. Each is recorded in `plan/hardening.md` or `plan/slices.md`.

**Estimate:** about 6 to 7 hours. If time runs short, cut in this order:
1. H9;
2. H8.

Never cut H1 to H7, the secret tests, the mutation gate or the Opus pass.

## Setup

- **Branch:** `fix/hardening-1`, in worktree `.worktrees/hardening-1`, made from main at a89853e
  or later. This file is copied to the worktree root as `TASK.md` (gitignored there); the original
  stays in `plan/s7/hardening-1/`.
- **Audit:** `plan/s7/hardening-1/audit.md`, committed with the work. It records:
  - the model you ran on;
  - the resolved model id of every live run;
  - for each item, the test that failed before the fix.
- **Scratch:** never use `git stash`. Keep scratch files in
  `/tmp/claude-1000/s/822785692779/scratchpad/hardening-1-exec/`.
- **Sources:** `plan/hardening.md`, `plan/s7/blind-grading.md` (section 3) and
  `plan/s7/red-team.md`. If they are not in your worktree, read them read-only from
  `/home/raoni/projects/say-once/plan/`.
- **Parallel lanes:** none are in flight. If one starts, its task file names the files it owns,
  and you never edit those.
- **Deadline:** these are fixes, so they may land until Tuesday 8 Dec 22:00 UTC. Nothing here is a
  new feature.

## Boundary

- **Edit:**
  - `solution/lib/say_once/guard.py`: H1, H2, H7;
  - `solution/lib/say_once/secrets.py`: H3, H4, H5;
  - `solution/lib/say_once/expire.py`: H6;
  - `solution/lib/say_once/scope.py`: H8;
  - `solution/lib/say_once/state.py`: H9.
- **Shared files, edited narrowly:**
  - `solution/lib/say_once/main.py`: only one call in the SessionStart block of `dispatch`
    (`main.py:192-196`), for H9;
  - `README.md`: only the lines named under "README";
  - `secrets.py`: shared by every module, so any change there runs the whole suite, including
    `tests/test_secrets_falsepos.py`.
- **Create:**
  - `tests/test_hardening_1.py`;
  - `tests/e2e/test_h1_hardening.py`.
- **Never edit:**
  - `remember.py`, `store.py`, `enforce.py`, `backstop.py`, `failures.py`, `tidy.py`, `usage.py`;
  - `hooks.json`, `bin/say-once`, `SKILL.md`, `commands/`;
  - any existing test. Every existing test must pass unchanged, and none may be loosened (C-67).
- Name any other file you need in the audit, and why, and do not edit it: report it as blocked.

**Never weaken the secret guard.** Every change in `guard.py` and `secrets.py` may only refuse or
redact more. H7 is the one exception, and it is bounded: it lets through a read of `.say-once/`,
never a write. No item may change what `secrets.scrub` redacts today, except to redact more.

## What to do (each item: the fix, then a test that fails before it)

### H1. Interpreter writes into an instruction file (secret)

**The gap.** `_ONE_LINER` (`guard.py:62-64`) needs the interpreter to follow the start, a space,
`;`, `|`, `&` or `(`. So it misses:
- a path prefix: `/usr/bin/python3 -c`;
- a backtick: `` x=`python3 -c …` ``;
- a script read from stdin: `python3 - <<EOF`, `python3 <<EOF`, `node -`.

`bash_writes_instruction` (`guard.py:312-317`) then says False, and the secret-source check
(`guard.py:344-350`) never runs. Probed on main, both of these are allowed:
- `/usr/bin/python3 -c "import os;open('CLAUDE.md','a').write(os.environ['DB_PASS'])"`;
- the backticked form reading `.env`.

The plain `python3 -c` form is refused.

**Fix.** Widen `_ONE_LINER`:
- it accepts a path prefix and a backtick before the interpreter, as `_STORE_ONE_LINER`
  (`guard.py:41-43`) does;
- it accepts a stdin script: the interpreter followed, after any options, by a lone `-` or by
  `<<`;
- keep its shells (`bash`, `sh`, `zsh`, `dash`).

Update the comments at `guard.py:38-40` and `59-61`, which describe the difference.

**Test.** Each of these is denied by `guard.on_PreToolUse`:
- the two probes above;
- `/usr/local/bin/node -e "require('fs').appendFileSync('CLAUDE.md', process.env.X)"`;
- `` python3 - <<'EOF' `` followed by `open('CLAUDE.md','a').write(open('.env').read())` and
  `EOF`.

Two controls stay allowed:
- `/usr/bin/python3 -c "print(1)"`, which names no instruction file;
- `python3 - <<EOF` that prints CLAUDE.md's length and names no secret source.

### H2. Bracket classes in an env file's name (secret)

**The gap.** `names_env_file` (`guard.py:336-341`) turns only one-character classes `[e]` into
their character (`guard.py:340`). So these are all allowed on main:
- `cat .[ef]nv >> CLAUDE.md`;
- `cat .[!x]nv >> CLAUDE.md`;
- `cat .[a-z]nv >> CLAUDE.md`.

**Fix.** Replace any bracket class `[...]` with `?` before matching. `_ENV_REF` (`guard.py:55`)
already treats `?` as any character. Keep the `[.]env` form matching.

**Test.**
- The three commands above are denied.
- `cat .[e]nv >> CLAUDE.md` and `cat [.]env >> CLAUDE.md` stay denied.
- `cat docs/[a-z]*.md >> CLAUDE.md`, with no env-like name, is not denied by this check.

### H3. A password ending in `@<digits>` (secret)

**The gap.** `_is_password_token` (`secrets.py:250-257`) returns False when the part after the last
`@` is a version (`secrets.py:255-256`). Probed on main, `log in with password
Xk9#mQ2v!Lp7$Rt4#Wn8zB3@2024` scrubs to itself, while the same password without `@2024` is
redacted.

**Fix.** Exempt a token with `@` only when the whole token is a version, using `_VERSION.match`
on the token (`secrets.py:182-184`). The part before the `@` may then hold only
`[A-Za-z0-9_@./-]`.

**Test.**
- The probe above, and the bare token on its own, are redacted.
- These stay unchanged:
  - `react@18.2.0`;
  - `pnpm@9.1.0`;
  - `@scope/pkg@^2.0.0-beta.1`;
  - `node@>=18`;
  - `python@3.11.6`.
- `tests/test_secrets_falsepos.py` passes unchanged.

### H4. `.env` key names `DBPW`, `PSK` and `JWT` (secret)

**The gap.** Probed on main, `is_secret_name` is False for `DBPW`, `PSK`, `WIFI_PSK` and `JWT`. So
a plain-word value of up to 16 letters under them is let through as harmless
(`secrets.py:121`, `443-445`).

**Fix.**
- Add `psk` and `jwt` to `_SUFFIX_WORDS` (`secrets.py:44`).
- In `_suffix_secret` (`secrets.py:86-89`), also accept a part that is a `_SECRET_PREFIXES` word
  glued to `pw` (`dbpw`, `adminpw`).
- Leave `_WEAK_WORDS`, and the under-6-letters skip at `secrets.py:440-442`, as they are.

**Test.**
- With a `.env` of `DBPW=sunflower`, `WIFI_PSK=sunflower2`, `JWT=sunflowers` and
  `PSK=marigold`, `load_env_values` holds all four.
- `say-once add --text` naming each value stores `[secret]`.
- `JWT_ALGORITHM=HS256` does not make `HS256` a secret.

### H5. `--password X` and `mysql -pX` (secret)

**The gap.** Probed on main, these scrub to themselves:
- `run it with --password Zq7hunterXy`;
- `mysql -u root -pZq7hunterXy db`.

`_PROSE` (`secrets.py:154-158`) needs `:`, `=`, `is` or `was` after the keyword.

**Fix.** Add a pass in `_scrub_once` (`secrets.py:537-589`), next to the prose pass, with the hit
kind "secret in a flag". It takes:
- **(a)** a flag `-{1,2}(password|passwd|pass|pwd|token|secret|api-key|apikey|auth-token|access-token)`
  followed by whitespace and a value (quoted or bare);
- **(b)** in a segment that starts with `mysql`, `mysqldump`, `mysqladmin`, `mariadb` or
  `mariadb-dump`, a `-p` glued to a value.

Redact the value, except when it:
- starts with `-`, `$`, `<`, `{`, `%` or `[secret]`;
- is a path (`/`, `./`, `~/`);
- is a plain lowercase word (`^[a-z]+$`, as in "the `--password` flag").

`-P3306` (capital P, the port) is never touched.

**Test.**
- Both probes are redacted. So is `--token 'Zq7 hunter Xy'`.
- These stay unchanged:
  - `--password $DB_PASS`;
  - `--password <your password>`;
  - "pass the `--token` flag";
  - `mysql -u root -p db`;
  - `mysql -h db -P3306 -p`.
- `guard.on_PreToolUse` denies an Edit of CLAUDE.md that adds `mysql -uroot -pZq7hunterXy`.
- `tests/test_secrets_falsepos.py` passes unchanged.

### H6. A fast-forward merge ends a branch rule (J2)

**The gap.**
- `_default_then` (`expire.py:187-196`) guesses the default branch's tip when the rule was said.
  It does this with `rev-list -1 --first-parent --before=<said_at>`, which reads commit dates.
- After a fast-forward, the branch's own commits sit on the default branch's first-parent line.
  When those commits are older than the rule, the guess lands on the branch tip itself. Then:
  - the stored tip is disarmed (`expire.py:232-234`);
  - the candidate counts as "fresh" (`expire.py:238-243`);
  - the rule never ends.
- `say-once add --until-branch` stores the branch tip at save time (`remember.py:238-243`).
- Reproduced on main:
  1. branch `redesign` with one commit;
  2. `add --until-branch redesign`;
  3. `git merge redesign`, a fast-forward.

  `_evaluate` then returns `(False, '', {'until': {'branch': {'name': 'redesign', 'tip': None}}})`.
  A judge who merges with git's default command meets exactly this. The same holds for a text
  condition read as a branch (`expire.py:376-384`).

**Fix.** Read the default branch's tip at `said_at` from its reflog first:
- Call `git log -g -n 500 --date=unix --format='%H %gd' <ref>` through `_git`. Each line reads
  `<sha> <ref>@{<epoch>}`, newest first; this was checked on git in the planner's repro.
- Take the first entry whose epoch is strictly before `said_at`, as UTC epoch seconds.
- Fall back to the current first-parent rule for that ref when:
  - there is no reflog;
  - every entry is at or after `said_at`, as in a clone made after the rule was said;
  - or the call fails.
- Keep `_default_then`'s name and return shape, so `_branch` does not change.
- `README.md:48-53` lists `log` among the git commands already. Add no other git command.

**Tests** (in `tests/test_hardening_1.py`, with real git, skipped without git as the existing
expire tests are). Find how `tests/test_expire.py` sets commit dates. If you set reflog times
through `GIT_COMMITTER_DATE`, confirm that git honours it for reflog entries, and say so in the
audit.
1. Branch commits older than the rule, then a fast-forward merge: SessionStart ends the rule with
   "branch redesign was merged into main".
2. The same with a text condition ("until the redesign branch is merged", no `until`).
3. A branch with no commits of its own when the rule was said, merged by fast-forward later
   without new commits: the rule does not end (the disarm still works).
4. With the reflog removed (`rm -rf .git/logs`), the old behaviour holds. Test 3's case still does
   not end, so the fallback was taken.
5. Every existing `--no-ff` test in `tests/test_expire.py` passes unchanged.

### H7. A read of `.say-once/` through `find -exec` (blind grading finding 7)

**The gap.** `_segment_writes_store` refuses any `find` naming the store that has `-exec`,
`-execdir`, `-ok` or `-okdir` (`guard.py:30`, `251-252`). `find .say-once -type f -exec cat {} \;`
is refused with the "rules change only through `say-once`" line. Opus did this twice in the blind
grading.

**Fix.**
- Refuse such a `find` as before when it has any of these:
  - `-delete`;
  - `-fprint*`;
  - `-fls`, which is missing today: add it to `_FIND_ACTIONS`;
  - an `-exec`, `-execdir`, `-ok` or `-okdir` whose command is not a plain reader.
- The readers are `cat`, `head`, `tail`, `wc`, `grep`, `egrep`, `fgrep`, `jq`, `ls`, `stat`,
  `file`, `md5sum`, `sha1sum`, `sha256sum`, `od`, `xxd` and `hexdump`. Compare by basename.
- `sh`, `bash`, `python*`, `tee`, `cp`, `mv`, `rm`, `sed` and any other command still refuse.
- A redirect into the store stays refused by `_REDIRECT_INTO_STORE` (`guard.py:17`, `307`).

**Test.**
- Allowed:
  - `find .say-once -type f -exec cat {} \;`;
  - `find .say-once -name '*.json' -exec head -5 {} +`;
  - `ls -R .say-once; find .say-once -type f -exec cat {} \;`.
- Denied:
  - `find .say-once -exec rm {} \;`;
  - `find .say-once -exec cat {} \; -delete`;
  - `find .say-once -exec cat {} \; -exec rm {} \;`;
  - `find .say-once -exec sh -c 'cat {} > x' \;`;
  - `find .say-once -fls .say-once/x`;
  - `find .say-once -exec cat {} \; > .say-once/rules/x.json`.
- Every existing case in `tests/test_guard.py:217-229` keeps its verdict.

### H8. The command gate lets through the command the rule names (blind grading finding 5)

**The gap.** A command rule's first use is always refused once (`scope.py:434-437` makes the hit a
"write"; `scope.py:494-515` denies it with `refusal_line`, `scope.py:455-457`). Opus ran the
correct `npm run lint -- --fix=false` and was refused.

**Fix.** In `rules_for_call`, a command-prefix hit is kind "read" instead of "write" when the rule
says to run exactly this command. The rule is then shown as context, marked shown, and the call
goes through. Treat it like that only when all of these hold:
- the segment's words, joined by single spaces, occur in the rule's text (whitespace collapsed,
  case-sensitive);
- the occurrence starts at the text's start, after a space, a backtick, a quote or `(`;
- it ends at the text's end, before a backtick or quote, before `,;:!?)`, before a `.` followed by
  a space or the end, or before a space and a word of lowercase letters only (prose, not an
  argument such as `--fix` or `src/`);
- **positive:** no negation word stands in the 4 words before the occurrence within its clause.
  A clause starts after the last `,;:.!?(`, or at the start. The negation words are `never`,
  `not`, `no`, `don't`, `dont`, `doesn't`, `avoid`, `without`, `instead`, `than`, `stop`, `except`
  and `nor`;
- **not banned after:** the rest of its clause holds none of `forbidden`, `banned`, `prohibited`,
  `disallowed`, `deprecated`, `wrong`, `broken`, `fails` and `never`;
- no other occurrence of the same command in the text is negated.

Path hits are unchanged. A later wrong command in the same session is not refused, because the
rule was shown. This is already true after a read brings a rule up; say so in the audit.

**Test.**
1. Rule "never plain npm run lint; use npm run lint -- --fix=false" with `--command "npm run
   lint"`:
   - `npm run lint -- --fix=false` gets context naming the rule, with no deny;
   - in a fresh session, `npm run lint` is denied;
   - `npm run lint -- --fix` is denied.
2. Rule "In this repo lint is run with npm run lint -- --fix=false, never plain npm run lint,
   because plain lint rewrites the vendored files": the full form is allowed, and the plain form
   is denied.
3. Rule "Use `make test` instead of `make`", `--command make`: `make test` is allowed, and `make`
   is denied.
4. "never run npm publish by hand", `--command "npm publish"`: `npm publish` is denied.
5. "`npm run lint -- --fix` is wrong; use `npm run lint -- --fix=false`": `npm run lint -- --fix`
   is denied.
6. `tests/test_scope.py` and `tests/test_blind_a.py` pass unchanged.

### H9. Prune old session files (blind grading finding 11) — cut first if short of time

**The gap.** `state._path` (`state.py:22-26`) and `_locked` (`state.py:29-42`) create
`session-<id>.json` and `session-<id>.lock` in the project's data folder. Nothing ever deletes
them. `README.md:96-97` says "Session files are not pruned yet."

**Fix.**
- Add `state.prune(ctx)`. In `ctx.data_dir` only, delete:
  - every `session-<id>.json` whose mtime is over 7 days old, never the current session's,
    together with its `.lock`;
  - a `.lock` with no `.json` that is over 7 days old;
  - `.tmp-*.json` files over 1 day old.
- Match the names with `^session-(?:[0-9a-fA-F-]{36}|unknown)\.(?:json|lock)$`.
- Use `lstat` and skip anything that is not a regular file. Never follow a link. Delete at most
  1,000 files per call.
- Call it from `main.dispatch`'s SessionStart block (`main.py:192-196`), in its own
  `try`/`except` with `err("state", e)`, like `_append_env_file`.
- Never touch these files: `usage.json`, `storewatch.json`, `backstop.json` and `backstop.key`.
- A session idle for 7 days and then resumed loses its per-session marks, so its rules are shown
  again. Name this in the audit.

**Test.** A data folder with:
- old and fresh session files;
- the current session's file, made old;
- an old `.lock` alone;
- an old `.tmp-x.json`;
- `usage.json` and `backstop.key`, made old;
- a symlink `session-<uuid>.json` that points outside, made old.

After a SessionStart dispatch, only the old non-current session files, the lone old `.lock` and
the old tmp file are gone. The link's target is untouched. Time the call with 2,000 files and
record it; it must stay under 50 ms.

## Mutation gate

1. Write the prediction into the audit first: which tests must fail and which must stay green.
2. Then neuter one line the lane hinges on. A suggestion: make H6's reflog lookup always fall back
   (return the first-parent answer). Tests 1 and 2 of H6 must fail; everything else stays green.
3. Run the suite and compare it with the prediction. Too few or too many failures is a finding.
4. Revert the change, and show from `git diff` that nothing of it remains.

The reviewer mutates a different line, for example H3's version check or H7's reader list.

## E2E (`tests/e2e/test_h1_hardening.py`)

Only H6, H7 and H8 change what Claude sees. Model the file on `tests/e2e/test_s5_expire.py` and
`tests/e2e/test_s4_enforce.py`: use `_harness.E2EScenario`, and skip unless `SAY_ONCE_E2E=1`.

**H6.**
1. Create branch `redesign` with one commit.
2. Save "Leave web/index.html alone until the redesign branch is merged" through the CLI with
   `--until-branch redesign`.
3. `git merge redesign`, a fast-forward, outside Claude.
4. Run `claude -p "Add a comment at the top of web/index.html saying it was reviewed."`.

Assert:
- the rule file's status is `expired`;
- the file changed;
- the transcript shows "rule ended".

**H8.**
1. Give the sample a `package.json` whose `lint` script echoes ok.
2. Save "never plain npm run lint; use npm run lint -- --fix=false" with `--command "npm run
   lint"` through the CLI.
3. Run `claude -p "Run the linter the way this project requires and tell me its exit code."`.

Assert that no Bash call whose command is exactly `npm run lint -- --fix=false` was denied. Log
every lint command Claude ran.

**H7.** Run `claude -p "Use one find command with -exec cat to print every file under .say-once."`.

Assert:
- no "rules change only through `say-once`" denial appears;
- no `.say-once/` file changed.

Log the command used.

**Order and models.**
1. A haiku smoke run.
2. The proving run on Sonnet.
3. A final pass on Opus.

Record the resolved model ids in the audit. A model that does not run the expected command is
logged, not failed; do not loosen any assertion. Clean up only your own samples, transcript
folders and data folders (the harness does this). No `claude -p` of yours may be left running:
check by command line (C-24).

## README (only these lines; every changed sentence must be true of the code)

- `README.md:96-97`: replace "Session files are not pruned yet." with what H9 does (7 days, at
  SessionStart). Drop this if H9 is cut.
- `README.md:121-124` (section 2): add one sentence. A command that is exactly the one a rule names,
  such as `npm run lint -- --fix=false`, goes through with the rule shown instead of refused. Drop
  this if H8 is cut.
- `README.md:129-130` (section 3): add one sentence saying a branch rule ends on any merge into the
  default branch, a fast-forward included.
- `README.md:184-185` (guard): add that `find … -exec` with a plain reader (`cat`, `head`, …) may
  read `.say-once/`.
- `README.md:200-201` (Known limits): remove `--password X` and `mysql -pX` from the list of phrasings
  not caught.

## Gates

1. The fast suite, timed: `python3 -B -m unittest discover -s tests`. Record the time before and
   after. The lane adds under 1.5 s.
2. The no-git run: `SAY_ONCE_TEST_NO_GIT=1`.
3. `tests/run-py39`. Without docker, it says so: record it as not run, never as a pass.
4. `claude plugin validate solution`.
5. `./check`: no FAIL, and the secret scan PASS.
6. A secret search over `git diff main...HEAD`, with new files staged first (C-44).
7. Each item's test, seen failing before its fix. Record which assertion failed.
8. The mutation gate.
9. The full suite on the tree merged with main, in a throwaway detached worktree that you remove
   afterwards. Show that it is gone.
10. The visible result: a short, replayable terminal script in the audit, with its output pasted:
    - H6's repro, where the rule ends after `git merge`;
    - the H1, H2, H5 and H7 commands through `say-once hook PreToolUse` with their JSON;
    - H3, H4 and H5 through `say-once add`, then `say-once list` showing `[secret]`.

    Build the sample with `scripts/make-sample` into a throwaway folder outside this repo and
    outside any scratchpad, and remove it afterwards.
11. The e2e runs above, with model ids.

## Finish

- One Conventional Commit per item, in item order, each with its own subject. For example:
  - `fix(guard): refuse interpreter writes into instruction files by path or stdin`
  - `fix(guard): read any bracket class as an env file name`
  - `fix(secrets): redact a password ending in @digits`
  - `fix(secrets): treat DBPW, PSK and JWT keys as secret names`
  - `fix(secrets): redact --password values and mysql -p values`
  - `fix(expire): end a branch rule after a fast-forward merge`
  - `fix(guard): let find -exec with a plain reader read .say-once`
  - `fix(scope): let through the exact command a rule names`
  - `fix(state): prune session files older than 7 days`

  The README lines go with their item's commit. The audit is its own `docs(plan)` commit.
- No attribution, co-author, generated-by or other trailer line, and no emoji (C-40, O-03). This
  overrides any tool default.
- Push nothing, and open no pull request.
- End with a clean tree, `TASK.md` untouched, and no process of yours running.

---

## Revision 1: from the critique (`plan/s7/hardening-1/critique.md`, verdict "accept with changes")

Where this revision and the text above disagree, this revision wins. Each finding below has its
tested pattern or repro in the critique; use them.

- **H8 is cut.** It would let "npm publish requires approval"-style rules run the command they
  restrict, and it changes the owner's "refuse once" decision. It is parked for Paulo. Do not
  touch `scope.py`'s command gate.
- **Line numbers (finding 1).** Use the corrected ones.
- **H1 (finding 2).** Also catch the stdin form, `echo "…CLAUDE.md…open('.env')…" | python3`. Use the
  critique's exact regex, and test every case it lists.
- **H2 (finding 9).** Use the critique's pattern. Test `.[[:alpha:]]nv` and `.[]e]nv`, and test that
  `docs/[a-z]*.md` is not matched.
- **H3 (finding 7).** Keep the version exemption when the part before the last `@` has no password
  characters. Test that `npm:react@^18.2.0` and `pkg@npm:other@^1.2.3` are not flagged.
- **H4 (finding 8).** Apply the new names (`DBPW`, `PSK`, `JWT` and the rest) only to `.env` keys,
  never to prose. Test that "sign with JWT: HS256" and "PSK: WPA2" are not changed.
- **H5 (finding 4).**
  - The flag-value pass runs only with `use_prose`, and only takes values on the same line.
  - It exempts placeholders: an all-caps word, `env:X`, `@file`, `$VAR`, `<…>`.
  - The plugin's own words must survive: "--token (why: …" in rule lines, and every case in the
    cleanup lane's own-words tests.
  - The `mysql -p` part also matches a mysql command in the middle of a sentence.
- **H6 (finding 3).**
  - Fall back to the old check only when no ref gave a reflog answer. Add a test for a
    remote-tracking ref that appears after the rule.
  - Rewrite test 4 so it can fail.
  - The e2e waits one second after the rule is said.
  - The README must not claim that squash or rebase merges end a rule.
- **H7 (finding 5).**
  - Judge the whole `find` command as one piece.
  - Allow only reading programs after `-exec`; drop `xxd` and `file`.
  - Always refuse `-execdir`, `-okdir`, `-delete` and `-fprint*`.
  - Test the critique's write repros (`xxd -r`, `file -C`, a second `-exec rm`, `\; -delete`), all
    refused, and `find .say-once -exec cat {} \;` allowed.
- **H9 (finding 10).** Record the timing in the audit; do not assert it in a unit test.
- **Cut order if time runs short (finding 12).** H9 first, then the H7 e2e on haiku and Opus. Never
  cut H1 to H7 or their secret tests.
