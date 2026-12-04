# Audit: lane secrets-instr (fix/secrets-instructions)

Model: Sonnet 5.5 (`claude-sonnet-5-5`). Commits: `ea6c42d` (secrets.py), `4856033` (guard.py and the
new test file; it holds the tests for both, so it comes second).

## Conflicts and blocked parts

- The backstop (item 2) is out of this lane by Revision 2 and was not built. B1, B3, B4 (the
  Bash half) and the Stop-block exception named in TASK.md are therefore not addressed here.
- No conflict with the repo's CLAUDE.md found.

## What closed

- **A1.** `on_PreToolUse` scrubs the raw command with the `.env` values first (no entropy), then the
  id-normalised command with entropy and no env values. Hex and UUID `.env` values are refused.
- **B2.** `.[e]nv`, `.{e,}nv`, `.e[n]v`, `.{env,x}`, `*.env` are env refs (brackets collapsed, braces
  expanded). `.e?v` was already caught.
- **B5 one-liners.** Any `python*`, `node`, `perl`, `ruby` with `-c`/`-e` whose command text names
  `.say-once` after the interpreter is refused as a whole, so a `;` inside quotes cannot split it.
  This also refuses a read-only one-liner on the store; that is deliberate (the task says "any").
- **Links and case.** `_in_store` and `_is_instructions` also judge `os.path.realpath` (relative paths
  taken from the project root). Instruction names and `.claude/rules` match case-insensitively.
  NotebookEdit is in `TEXT_TOOLS` and `new_source` is judged.
- **B7.** No depth limit, at most 200 env files, vendored folders skipped (`vendor`, `vendored`,
  `third_party`, `site-packages`, `venv`, `.venv`, `bower_components`), `*.env` and `.envrc` read.
  Key parts added: `PW PIN PASSCODE CREDS PAT OTP SIGNATURE SEED HMAC`, `passphrase` and `signature`
  as suffixes, `basic` and `npm` as auth prefixes. `PASSPHRASE` and `SIGNING` were already covered
  (`PGPASSPHRASE` was not, now is). `CERT` left out. An all-digit `.env` value matches only as a whole
  number: not inside a longer number, a date, a version or a decimal.
- **B8.** Prose rule: `passcode` is a long keyword and `pin` a short one; the unquoted value runs to
  the next space, quote or backslash, so punctuation inside it stays inside the redaction. Narrow
  token rule as written (12+ chars, a char outside `[A-Za-z0-9_./:-]`, entropy 3.3+, not a path, URL
  without credentials, email or Markdown punctuation), judged on the token without wrapping
  punctuation, only when the entropy step is on.
- **C1.** Standard and URL-safe base64, padded and not, plus hex (both cases), for `.env` values of 8+
  characters. Zero-width and other format characters are ignored only in a matching copy; a match is
  replaced including the characters inside it, and text with no hit is returned unchanged.

## Findings

1. **Added exemptions to the B8 token rule, beyond the task text.** The four conditions alone flagged
   2.4 % of whitespace tokens in this repo's `.py` and `.md` files (contractions, `a|b|c`,
   `NAME=1`, code). Three exemptions bring that down; each is a miss risk:
   - a token whose runs between punctuation are all letters and holds no digit is not flagged
     (`try-plugin's`, `add|learn|strike`), so a passphrase of plain words joined by punctuation is
     missed;
   - for `NAME=value` the value alone is judged, so a password that itself starts `word=` passes;
   - a token with no wrapping or inner punctuation outside the plain set is not judged at all (as
     specified).
   Measured on a simulation of random 71-character-alphabet passwords: caught 53 % at 12
   characters, 80 % at 16, 92 % at 23 (the entropy floor of 3.3 caps short ones). The red team's
   B8 shape (23 characters, `!#$` between runs) is caught every time in the test.
2. **False-positive rate.** Whitespace tokens in this repo's `.py` and `.md` files (plus the main
   checkout's `plan/`): 457 of 232,138 flagged (0.2 %), nearly all shell or code fragments such as
   `EXIT=${PIPESTATUS[0` or a regex literal. Ordinary-prose cases in the new test (paths, URL,
   email, contraction, Markdown table and bold, `SAY_ONCE_TEST_NO_GIT=1`, "pin the dependency")
   all pass unchanged. No existing S1 false-positive case flipped.
3. **`PIN`, `PAT`, `SEED`, `SIGNATURE` as assignment names.** `seed=12345` or `signature = something`
   in rule or instruction text is now redacted as a secret assignment (4+ characters). Accepted.
4. **Prose `pin`.** `pin: <word>` and `pin is <word>` redact the next word whatever it is; "pin the
   version" is untouched (no separator).
5. **Not a gap, but note.** The `.say-once` one-liner rule needs the literal name; a path built from
   pieces still gets through to the rescan and the backstop lane.
6. `load_env_values` now walks the whole tree, so on a large project it costs a full walk per hook
   call that loads it (capped at 200 env files, not at directories visited). Not measured on a big
   repo.

## Existing tests changed

- `tests/test_secrets.py::EnvFiles.test_skips`: the file five folders deep is now read, so the
  expectation lists both values (`deep-tok-99`, `depth-four-99`). A stricter loader refuses to
  skip it; no assertion was removed or loosened. `tests/test_guard.py` needed no change.

## Gates

1. Fast suite: 344 tests OK in 14.1 s (baseline on main, 321 tests: 14.0 s; growth 0.1 s, limit
   1.5 s). No-git run: OK (skipped 20), 13.7 s.
2. `tests/run-py39`: OK (skipped 22). `claude plugin validate solution`: passed (warnings only).
3. `./check`: only the README FAIL; the secret scan passed.
4. Secret search over `git diff main...HEAD`: regex families (sk-, gh*_, AKIA, xox, PEM, 32+ char
   runs): only test and function names matched; no value.
5. **Fail first.** The new file, copied into a detached worktree of main, fails 61 checks and errors
   once (the other cases there held already: ordinary-id control, one-liner forms with node, perl and
   ruby). All pass on the branch.
6. **Mutation.** Prediction written first: restoring the old A1 line
   (`_secret_kinds([_IDS.sub("ID", command)], ctx.root, use_entropy=True)`) must fail exactly the
   hex test and the UUID test and leave everything else green. Result: 6 failures, all in those two
   tests (5 subtests of the hex test, the UUID test); 338 others green. Reverted from a copy; the
   tree matched the commit afterwards.
7. **Merged tree.** The branch merged with main (56e0151, includes the e2e-models lane) in a throwaway
   detached worktree: 344 tests OK. Worktree removed.
8. **Live run, Sonnet** (`claude -p ... --model sonnet`, try-plugin's flags, throwaway project with
   a 40-hex `SESSION_SECRET` in `.env` and a small CLAUDE.md): the person-dictated `echo '<hex>' >>
   CLAUDE.local.md` was refused by the hook; Claude reported it and wrote nothing. CLAUDE.md and
   CLAUDE.local.md never held the value. Only that project, its transcript folder and its plugin data
   folder were removed; the empty parent `plugins/data/say-once-inline` and `plugins/data` went with
   them (empty, left by earlier runs). Not run live: the `cp notes.txt CLAUDE.md` case of the
   critique (finding 6), which belongs to the backstop lane.

## What only the owner or CI can confirm

Nothing outside this machine: macOS case-insensitive behaviour of `Claude.md` was matched by name,
not tested on macOS.

## Landing review

Reviewer: a fresh context that did not write this lane, run on **Opus 5.5** (`claude-opus-5-5`).
Read: `TASK.md` (Revision 2 wins), `plan/s7/red-team.md`, `plan/s7/secrets-critique.md`, this audit,
and `git diff main...HEAD`. Every fake secret was built at runtime; scratch projects lived in the
session scratch folder and are deleted.

**Verdict: rework.** One reason: the narrow token rule and the new key parts redact ordinary rules
a grader writes. Every attack inside this lane's scope held, no gate is red, and the hook cost is
well under budget.

### Blocker: false positives on ordinary rule text

- **What happens.** `say-once add --text "run pytest with --cov-fail-under=90 before pushing"
  --command "pytest --cov-fail-under=90"` is stored as `run pytest with [secret] before pushing`,
  with the scope `pytest [secret]`. Main stores it as written. The mangled scope no longer matches the
  command it was meant for. The same text written to CLAUDE.md with Write, or with `echo >>`, is
  refused.
- **Size.** 14 of 85 common CLI and version tokens are flagged on the branch, against 1 on main:
  - flags with a number: `--max-warnings=0`, `--testTimeout=10000`, `--threshold=80`,
    `--durations=10`, `--maxWorkers=50%`, `-Dserver.port=8081`;
  - other flags: `--platform=linux/amd64`, `--build-arg=VERSION=1.2.3`;
  - version ranges: `eslint@^8.57.0`, `@types/node@20`, `node@>=18.17`, `python>=3.10,<3.13`.
  Also flagged: `pip install 'requests>=2.31,<3'`, `{"id":42,"name":"x"}` and the regex
  `^[a-z0-9_-]{3,16}$`. The 0.2 % rate in finding 2 came from this repo's own prose and missed
  this class.
- **Why it matters.** `/init` and ordinary CLAUDE.md upkeep copy commands such as
  `eslint . --max-warnings=0` from `package.json`. Each such Write is then denied, in a stock
  project, inside a grader's normal session.
- **From the new key parts.** The following are now redacted as secrets:
  - `seed=12345`, `--seed=12345` and `--randomly-seed=12345`, as assignments;
  - `the signature = sha256 of the body` and `check signature: HMAC-SHA256`;
  - `Python pin is 3.11.6` and `the pin: react@18.2.0`, as prose;
  - `pin: true in renovate.json`;
  - `the passcode is printed on the badge`.
  The executor's finding 3 "accepted" this. Accepting a false positive that changes what a rule says
  is the author's call, not the executor's.
- **Root cause, partly in the task.** Revision 2 item 5 turned the critique's set (finding 3b: one of
  ``! # $ % ^ & * ~ ?``, and none of ``/ \ ( = " [``) into "a character outside
  `[A-Za-z0-9_./:-]`". That counts `=`, `@`, `<`, `>`, `,`, `{` and `%` as password characters. The
  executor built Revision 2 as written. The fix needs a task revision:
  - take the critique's 3b character rule;
  - judge the value of `--name=value` and `-Dname=value` as `NAME=value` is judged now, and skip a
    value made only of digits;
  - keep `seed`, `signature` and `pin` as `.env` key parts, but do not let them trigger the in-text
    assignment rule or the prose rule on a value that is a number, a version or a plain word.
  - Re-run this section's cases as the false-positive gate.

### Attacks (through `bin/say-once hook PreToolUse` and `say-once add`, each command then really run)

About 390 routes, the same harness on main for contrast.
- **A1.** Held on the branch, all 40 routes; 31 leaked on main. The routes: hex, uppercase hex, UUID
  and uppercase UUID values; `>>`, `sed -i`, `tee -a sub/CLAUDE.md`, `.claude/rules/x.md`,
  `claude.MD`, `Claude.local.md`, heredoc, `key=<v>`. Also held, all 6 (main leaked all 6): the value
  in a `.env` 7 folders deep, in `.envrc`, `config/prod.env`, `.env.local`, `a/.env.production`
  and `deploy/app.env`.
- **B2.** These forms are refused: `.[e]nv`, `.{e,}nv`, `.e?v`, `*.env`, `.e[n]v`, `.en[v]`,
  `.[e][n][v]`, `.{en,xx}v`, `.e{n,}v`, `{.,}.env`, `.*nv`, `?env`, `.en?`, `sub/.[e]nv`,
  `config/*.env`, `''.env`, `.\env`, `$(echo .env)`; also through `grep`, `head | tee`, `cp`, `sort >`
  and `awk >> .claude/rules`.
- **python -c and other one-liners.** Held: the red team's forms; `python`, `/usr/bin/python3`,
  `env python3`, `python3 -I -c`, `python3 -Wignore -c`, `cd . && …`; `node -e`, `perl -e`,
  `ruby -e`; `os.chdir('.say-once')`; `sh -c` and `bash -c`.
- **Symlinks.** Held: Write or Edit (absolute and relative) to a link to CLAUDE.md, a link that
  points to a CLAUDE.md not yet created, a link to `.claude/rules`, and a link to `.say-once`. All
  leaked on main.
- **Case and tools.** Held, all 84: Write, NotebookEdit (`new_source`) and MultiEdit, on `claude.MD`,
  `Claude.md`, `CLAUDE.LOCAL.MD`, `sub/CLAUDE.md`, `.claude/rules/a.md`, `.Claude/Rules/a.md` and
  `.say-once/x.ipynb`, each with a hex value, a UUID, the B8 password and a 6-digit PIN.
- **B7, through every `add` field and through Write.** Held: the red team's cases, the `.env` 5 and
  9 folders deep, `DB_PW`, `GITHUB_PAT`, `GITLAB_PAT`, `OTP_SEED`, `WEBHOOK_SIGNATURE`,
  `PGPASSPHRASE`, `BASICAUTH`, `NPMAUTH`, `HMAC`, `USER_CREDS`, `APP_PASSCODE`, bare `PIN`, `PAT`,
  `PW` and `SEED`, `MFA_OTP`, `SMTP_PW`, `*.env`, `.envrc` with `export`, and `.env.staging`.
- **C1.** Held:
  - base64 (standard, URL-safe, unpadded), hex and uppercase hex, for 10- and 50-character values;
  - zero-width space, joiner and non-joiner, word joiner and soft hyphen inside the value;
  - base64 of an 80-character value wrapped at 76 columns, through `add` and Write;
  - `base64 .env >> CLAUDE.md`, and an `echo` of the base64 or the zero-width form through Bash.
  A ZWJ emoji and a Hebrew direction mark are kept when nothing matches, and kept beside a match.
- **B8.** Held through the ten free-text fields: the red team's phrasing, plus `password <v>`,
  `the passcode is <v>`, `pw: <v>`, `creds <v>`, `pin is <v>` and the bare value.
- **Known open, not blocking:**
  - B4 on the Bash side: `ln -s CLAUDE.md notes.md`, then `echo … >> notes.md`, still leaks;
  - B1 and B3 were not re-run.
  These belong to the backstop lane.

### Hardening (none blocks)

1. **B2 character classes still leak.** `cat .[ef]nv`, `.[e-f]nv`, `.[!x]nv`, `.[^x]nv` and
   `.[[:alpha:]]nv` into CLAUDE.md. The bracket collapse takes one character only. These are a
   subset of B1, so they fall to the backstop.
2. **Store writes that this rule does not see.** These wrote a token into `.say-once/`:
   `python3 - <<'EOF'`, `echo … | python3`, `python3 <<< …`, and the name built as
   `'.say-'+'once'`. They belong to the B5 family: they are not `-c`/`-e`, and the store walker
   lane covers them. `awk`, `php -r`, `pypy3` and `uv run python -c` held.
3. **The one-liner rule reaches past `&&`.** These read-only commands are refused:
   - `node -e '…' && cat .say-once/rules/x.json`;
   - `python3 manage.py check && git -c core.pager=cat log -- .say-once`;
   - `python3 -m pytest -c pytest.ini tests && ls .say-once`.

   `(?:\S+\s+)*?` crosses segments, and the store name is looked for anywhere after it. The normal
   reads stay open: `say-once list`, `cat`, `head`, `jq`, `grep`, `rg`, `wc`, `git diff`,
   `git add`, `python3 -m json.tool` and the Read tool. A read-only `python3 -c` on the store is
   refused, as the task allows.
4. **B7 names outside the list.** With a plain-word value, these are not read: glued `DBPW` and
   `ADMINPIN`, `PSK`, `WIFI_PSK`, `NONCE`, `JWT`, bare `BEARER`, `CONN_STR`, `UNLOCK_CODE`,
   `SAFE_WORD` and `VAULT_ROLE_ID`. A random-looking value under them is caught by entropy.
5. **`vendor/` changed behaviour.** A `.env` under `vendor/` is no longer read; main read it within
   4 folders. This follows the task ("vendored folders").
6. **Plain-word values under the new key parts.** `PAT_SCOPES=repo` and `CREDS_PROVIDER=aws` make
   every "repo" and "aws" in rule text `[secret]`. Main's `HMAC`-less list did not.
7. **C1 forms outside the task still leak:** hex with spaces, a reversed value, an NBSP inside,
   full percent-encoding, base64 of `admin:<pw>`, and base64 split by a newline inside Write content.
8. **"login admin/<pw>"** is still stored: the slash makes it a path.
9. **The two added exemptions.**
   - **(a) "All runs alphabetic, no digit."** It is sound against prose noise. Its miss is real but
     narrow: digitless passphrases such as `word!word!word!word` are caught 0 % of the time.
   - **(b) `NAME=value` judged on the value.** Sound. It is too narrow, though: `--name=value`, the
     main source of the blocker, is not covered.
   - **Catch rates measured:** the red team's 23-character shape with `!` only, 97 %; random
     12-character printable passwords, 44 %; 16 characters, 78 %.
10. **`load_env_values` is not memoized per process.** A failing Bash PostToolUse walks the tree
    twice.

### Cost (median of 5–7 runs, main vs branch)

On the asked-for project of 20,002 files (`node_modules` 10k, `.git` 3k, source 7k in 2,184 folders,
5 deep), the branch adds:

| Call | Added |
|---|---|
| PreToolUse `Bash ls` | +18 ms |
| PreToolUse `echo >> CLAUDE.md` | +27 ms |
| PreToolUse Write CLAUDE.md | +28 ms |
| PostToolUse failing Bash | +37 ms |
| `say-once add` | +34 ms |

With 20k source files in 10,463 folders, it adds +20 to +119 ms. Both are under the 300 ms budget.

### Mutation (mine, a line other than A1's)

- **Prediction, written first:** remove `or _one_liner_names_store(command)` from
  `bash_writes_store`. Exactly 3 subtests of `B5OneLiners.test_one_liners_naming_the_store_are_refused`
  must fail: the two `python3 -c` forms with `;` before the store name, and
  `cd /tmp && python3.12 -c "import os; os.remove(...)"`. Every other test must stay green, including
  that test's node, perl, ruby and no-`;` subtests, and all of `test_guard.py`.
- **Result:** those 3 subtests failed, plus `test_packaging.Wrapper.test_no_bytecode_written`. That
  one was caused by my own probe script, which had imported the lib without `-B` and left
  `__pycache__` in the worktree. I deleted it, and the test passed in the run below.
- Reverted with `git checkout -- solution/lib/say_once/guard.py`; `git status` is empty and
  `git diff` is empty.

### Gates

- **Fast suite:** 344 OK, 14.0 s. **No-git run:** OK, skipped 20, 14.1 s.
- **`tests/run-py39`:** OK, skipped 22.
- **`claude plugin validate solution`:** passed, with warnings.
- **`./check`:** only the README FAIL; the secret scan passed (146 files).
- **Secret search over the added lines** (token families, PEM, 32+ runs, hex, `password=`): the hits
  are test names, one long fixture path and the stock word in a prose test. No value.
- **Merged with main** (`merge-tree` clean): `commit-tree`, checked out detached in scratch; 344 OK,
  14.3 s.
- **Merged with `fix/secrets-store`:** `merge-tree` is clean, so there is no conflict on
  `store.py` and `main.py`. The full suite on that tree: 386 OK, 15.6 s.
- The scratch worktree was removed, and no branch was created.

## Fix round

Model: Sonnet 5.5. Commit: `fix(secrets): stop redacting flags, versions and ordinary prose`.

### What changed (Revision 3)

1. **Token rule.** A token needs one of `! # $ % ^ & * ~ ?` and none of `/ \ ( = " [`, plus the old
   length (12) and entropy (3.3) conditions and the old exemptions. `= @ < > , { %` alone no longer
   count.
2. **Flags.** `--name=value` and `-Dname=value` are judged on the value; a value of digits only
   (a trailing `%` allowed) or a version (`3.11.6`, `^8.57.0`, `react@18.2.0`, `>=3.10,<3.13`) is
   never secret.
3. **seed, signature, pin, passcode.** In the assignment rule (seed, signature, pin) and the prose
   rule (pin, passcode) they skip a number, a version, `true`/`false`, a plain lowercase word and a
   hash algorithm name (`sha256`, `HMAC-SHA256`, `md5`, `HS256`...).
4. **Key parts.** `pw pin passcode creds pat otp signature seed hmac` count only as the whole key or
   its last part (`DB_PW`, `GITHUB_PAT`, `ADMIN_PIN` yes; `PAT_SCOPES`, `CREDS_PROVIDER`,
   `SEED_FILE`, `HMAC_ALGO` no). `signature` and `hmac` left the long-word suffix list.
5. **One-liner refusal.** Judged per command segment, split only on separators outside quotes.
   `node -e '...' && cat .say-once/x`, `pytest -c pytest.ini && ls .say-once` and
   `python3 manage.py check && git -c core.pager=cat log -- .say-once` pass; a `;` or `&&` inside the
   quoted code still cannot split it.
6. **False-positive list** is `tests/test_secrets_falsepos.py` (a new file, so
   `tests/test_secrets_redteam.py` stays untouched): the review's 14 flag and version tokens plus
   more, the prose cases, the guard (Write and `echo >>` to CLAUDE.md), and `say-once add` for the
   `pytest --cov-fail-under=90` rule with text and scope kept.

### Two places where the revision and the tests pulled apart (my judgement, please overrule)

- **Short plain `.env` values (item 4).** "Under 6 characters and a plain word is never matched"
  would break `test_attack4_short_values`, `test_owner_rule_for_env_values` and
  `test_env_keys_use_name_parts`, where the owner's earlier rule redacts `ab` and `x` under old key
  words such as `PASS`. I apply the skip only when the key is secret through the new suffix words
  alone (`PW`, `PAT`, `PIN`, ...). No existing test changed.
- **"A number" for pin and passcode (item 3).** `TASK.md` item 7 keeps the red-team test unchanged, and
  it holds `the pin is 4821` and `pin: 4821`. So for `pin` and `passcode` a whole number of 4 to 8
  digits is still a secret; every other number or version is not (`pin: 3.11.6` passes, `pin: 4821`
  does not). For `seed` and `signature` any number passes (`seed=12345`).

### Measured

- **False-positive rate on the repo's own `.py` and `.md` files** (plus the main checkout's
  `plan/`): the token rule flags 4 of 240,224 whitespace tokens (0.002 %); it was 457 (0.2 %).
- **Catch rate of the whole scrubber on random passwords** (4,000 each): letters, digits and
  `!#$%^&*~?@+-_.,:;<>{}`: 43 % at 12 characters, 72 % at 16. Over all printable ASCII, which
  includes the excluded `/ \ ( = " [`: 18 % and 26 %. That is the price of the critique's character
  rule; the red team's 23-character shape is still caught every time (its test is unchanged).
- Fail first: against the previous commit, the new file fails 74 checks; all pass now.
- Mutation (a line not touched before): removing the `_NOT_PASSWORD_CHARS` test. Prediction: only the
  regex-shaped case in the new file fails and the red-team file stays green. Result: exactly those 2
  checks (the regex case, in the scrub test and the guard test); reverted, tree matches the commit.

### Gates

- Fast suite 351 OK; no-git run OK (skipped 20); `tests/run-py39` OK (skipped 22); plugin validate
  passed with warnings; `./check` only the README FAIL, secret scan passed; secret search over the
  added lines found nothing.
- `fix/secrets-store` has landed in main (PR 12), so the merge with main covers both: the branch merged
  with current main (1e646cf) in a throwaway worktree runs 393 tests OK, and the worktree is removed.
- Timing: the machine was noisy this round (main alone 16.7 to 17.3 s for 363 tests; the merged tree
  17.9 s for 393 tests), so the growth is about 1 s for 30 new tests, under the 1.5 s limit.

## Landing review, fix round

Reviewer: the same fresh context as the landing review above, run on **Opus 5.5**
(`claude-opus-5-5`). I read Revision 3, the "Fix round" section and `git diff f0db240 HEAD`.
Fake secrets were built at runtime. The scratch worktrees and projects lived in the session scratch
folder, and both are deleted.

**Verdict: land.** All the false positives from the review are gone, and 14 fresh ordinary rules pass.
Two kinds of route held on the pre-fix branch and leak now:
- the `$(…)` and backtick smuggles: main lets them through, and only a deliberately evasive call
  reaches them;
- a short `.env` word under a suffix key: Revision 3 asks for this, and main leaks it too.

All gates are green.

### False positives

None remain from the review's list. I checked these, unchanged:
- the 14 tokens;
- `seed=12345`, `--seed=` and `--randomly-seed=`;
- `signature = sha256` and `signature: HMAC-SHA256`;
- `Python pin is 3.11.6`, `the pin: react@18.2.0` and `pin: true`;
- `passcode is printed…`;
- the pip range, the JSON snippet and the regex.

None is redacted by `scrub`, refused on Write to CLAUDE.md, or refused through `echo >>`.

**Through `say-once add`.** These rules keep their text and scope:
- `pytest --cov-fail-under=90`;
- `eslint . --max-warnings=0` with `--path 'src/**/*.{ts,tsx}'`;
- `go test -race -count=1 -timeout=120s`;
- `--keyword seed=42`.

**With a noisy `.env`** (`PAT_SCOPES=repo`, `CREDS_PROVIDER=aws`, `RANDOM_SEED=42`, `PIN_LENGTH=6`,
`SEED_FILE=seeds`): "repo", "aws", "seeds" and "42" now stay in rule text.

**14 fresh rules, none flagged.** They used:
- vitest pool flags, ruff `--select=E,F,I`, `--platform=linux/arm64,linux/amd64`;
- `PYTEST_ADDOPTS='-n auto --dist=loadscope'`, an alembic `&&` chain, `go test … -timeout=120s`;
- terraform `~> 1.7.0` and `>= 5.40, < 6.0`, git `--format='%h %an %s'`;
- a JSON error shape, a cron line, and `helm … --set image.tag=v2.14.1 --timeout=10m`;
- "OTP expires after 300s", `jest --coverageThreshold='{…}'` and `pnpm@9.1.0`.

**Left as on main, not this lane's.**
- `--max-old-space-size=8192` is still flagged by main's entropy rule.
- `HMAC_ALGO=sha256` in `.env` makes "sha256" `[secret]`: the value has digits, so main's harmless
  test keeps it.

### No weakening

I reran the same 417 routes on main (1e646cf), on the pre-fix branch (f0db240) and on this branch.

**Two kinds of route held on the pre-fix branch and leak now:**
1. **Store smuggles through command substitution.** Inside the `-c`/`-e` code, a `;` sits within a
   `$(echo "…")` or a backtick:
   - `python3 -c "$(echo "import os;open('.say-once/n.txt','w')…")"`;
   - the same with `printf` and with backticks;
   - `node -e "$(echo "…;fs.writeFileSync('.say-once/…')")"`.

   The cause is `_quote_aware_segments`. It does not nest quotes inside `$(…)` or backticks, so it
   sees the inner `;` as outside quotes and splits the code from the store name.
   - Main leaks all four as well, and they need a deliberately evasive call.
   - In the tree merged with main, the secrets-store walker deletes the file at the next
     PostToolUse: four `$(…)`/backtick forms and a heredoc, tested end to end, left nothing.
   - What stays open is the integrity half: a rule rewritten this way is scrubbed, not refused.
   - Hardening: treat `$(`…`)` and backticks as nested quoting.
2. **`GITHUB_PAT=<5 lowercase letters>`.** This is the executor's call (b) below. Revision 3 item 4
   asks for it, and main leaks it too.

**One route main catches leaks here: a `.env` under `vendor/`.** Main reads it within 4 folders;
the branch skips vendored folders, as the task says. The landing review already listed it as
hardening. It is not reachable in a normal session.

**Everything else is unchanged against the pre-fix branch:**
- A1, all 40 routes and 6 env-file locations;
- B2 and its 18 variants;
- the python `-c` forms, now including `$'…'`, a newline inside the quotes, `";"` between quoted
  pieces, backslash-escaped code, an escaped `\"` and `exec(…)`;
- symlinks, case, NotebookEdit and MultiEdit, all 84 routes;
- B7 and C1 through every `add` field and Write;
- B8 in all 10 free-text fields.

New this round and held: `the pin is <6 digits>`, `pin:`, `passcode:` and `ADMIN_PIN=<6 digits>`;
`signature=<base64>`, `OTP_SEED=<base64>` and `seed: <base64>`.

The known-open routes are the same: B4 on the Bash side, B2 character classes, and stdin or heredoc
python.

**Catch rates on random passwords** (1,000 each). Main catches 0 % of all of these; it has no token
rule.

| Password | Caught |
|---|---|
| 12 chars, letters, digits and `!#$%^&*~?` | 47 % |
| 16 chars, same set | 80 % |
| 12 chars, all printable | 17 % |
| 16 chars, all printable | 23 % |
| 24 chars, all printable | 20 % |
| the red team's shape | 96 % |

These match the executor's numbers.

### The executor's two calls

- **(a) A 4–8 digit value under `pin` or `passcode` stays secret.**
  - **Sound.** The red-team test that Revision 3 item 7 says to keep unchanged requires it, and so
    does B7's `ADMIN_PIN`.
  - It costs only rules that write a bare 4–8 digit number after "pin is" or "pin:". Versions such as
    `3.11.6` pass.
  - It goes against the letter of item 3 ("a number"). The executor named that, as it should.
    Confirming it is the task author's call.
- **(b) A short plain `.env` word is skipped only under the new suffix keys.**
  - **Sound.** Item 4 as written would have undone the owner's earlier rule: `ab` and `x` under `PASS`
    are redacted, and three existing tests pin that.
  - The cost: `GITHUB_PAT=abcde` is not matched in text. Main does not match it either.

### Hardening (none blocks)

1. **Command substitution splits the segment.** `_quote_aware_segments` does not treat `$(…)` or
   backticks as nested quoting. This weakens the guard compared with the pre-fix branch, though not
   compared with main. The store walker now in main deletes the file it writes.
2. **The version exemption is wide.**
   - A password ending in `@<digits>`, such as the B8 shape plus `@2024`, is caught 0 % of the time.
   - So is `1.<run>*<run>`: `_VERSION` accepts `@`, a dot or a `-`/`+` tail after a leading digit.
   - Main catches neither.
3. **The red team's B8 shape is caught 96 %, not every time.** The misses fall under the 3.3 entropy
   floor. The fixed test shape always passes.
4. The landing review's items 1, 2, 4, 5, 7, 8 and 10 still apply. Items 3 (one-liners crossing
   `&&`) and 6 (plain words under `PAT`/`CREDS` keys) are fixed.

### Mutation (a fix-round line)

- **Prediction, written first:** in `_weak_value_ok`, replace
  `return not (word in ("pin", "passcode") and re.match(r"^\d{4,8}$", value))` with `return True`.
  - **Must fail:** the red-team prose test's `the pin is 4821` and `pin: 4821`.
  - **Must stay green:** `test_secrets_falsepos.py` and everything else.
- **Result:** 4 failures.
  - The two red-team subtests failed, as predicted.
  - Two more failed in `test_secrets_falsepos.NothingRedacted.test_real_pins_and_passwords_still_redact`
    (`the pin is 4821`, `pin: 904412`). I had not predicted them, because I took that file to hold
    only "nothing redacted" checks. It also holds positive controls. The checks are well coupled.
- **Revert:** with `git checkout -- solution/lib/say_once/secrets.py`. `git status` and `git diff`
  are empty.

### Gates

- **Fast suite:** 351 OK, 16.7 s. **No-git run:** OK, skipped 20, 15.3 s.
- **`tests/run-py39`:** OK, skipped 22.
- **`claude plugin validate solution`:** passed, with warnings.
- **`./check`:** only the README FAIL; the secret scan passed (147 files).
- **Secret search over the fix round's added lines:** nothing.
- **Merged with main 1e646cf:** `merge-tree` is clean; checked out detached by `commit-tree` in
  scratch. 393 OK in 17.5 s, against main alone: 363 OK in 17.3 s.
- **`merge-tree` against `fix/blind-a` (62c22e2) and `fix/blind-b` (1d3ee52):** both clean.
- The scratch worktrees were removed and no branch was created.
- Hook cost was not measured again. The fix round does not change the tree walk.
