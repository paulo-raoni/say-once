# Audit: fix-secret-vars (finding 10, Part A and Part B)

Executor: Sonnet 5.5 (claude-sonnet-5-5). Branch `fix/s8-secret-var-refs`, two commits on fedb1d2.
Owns: `solution/lib/say_once/secrets.py`, `tests/test_s8_fix_secret_vars.py`.

## Built
- Part A (commit 1): `_VAR_REF` / `_is_var_ref` exempt `$NAME` and `${NAME}` (capitals, digits, underscore;
  braces both or neither; one closing `.`, `,`, `;`, `:` or `)`; quotes allowed) in `assign` and `prose`.
  `_ASSIGN` got one alternative so a plain `${NAME}` is not cut at `}`; it also takes the glued tail, so
  `TOKEN=${TOKEN}<value>` is now scrubbed whole (main left `[secret]}<value>`). Other brace forms (`:-`, `%`, `#`, `/`)
  keep main's cut and stay scrubbed. `%NAME%` dropped as ordered.
- Part B (commit 2): a second bearer pattern scrubs 8 to 19 characters after `Bearer` whatever the entropy;
  `Authorization: Bearer <tok>` keeps the word `Bearer` (assign skips it before `[secret]` or a `$NAME` reference).
  Only `Bearer` shares this code path; `Basic` and `Token` are not handled by it and are unchanged.

## Gates (final tree)
- unit suite: 991 tests OK (about 41 s); with SAY_ONCE_TEST_NO_GIT=1 OK; tests/run-py39 OK (991);
  `claude plugin validate solution` passed (warnings only); `./check` all PASS (first run failed "no secrets" on
  a URL-with-password literal in my test; fixed by splitting the literal).
- Suites test_guard, test_secrets_redteam, test_s8_redteam, test_secrets_falsepos unchanged and green.
- Secrets search over the diff: `./check` secrets scan PASS; all fake values are built at run time.

## Tests first
Part A tests failed on main (10 of 21 failures before the fix); Part B tests failed on main (4 failures).

## Mutations
- A: `_VAR_REF` widened to any value starting with `$`. Prediction: the `$Tr0ub4dor`-shaped attacks, the
  low-entropy default attack, odd braces, glued reference and the command cases fail; everything else green.
  First run only 3 failed (commands, dollar values, odd braces): the glued and default attacks were backed up
  by the password-token pass, so those tests were too weak. I added short cases no later pass catches
  (`PW=${A:-hun42}`, `TOKEN=${T}ab12x`). Rerun: 5 failed as predicted, all red-team suites green. Reverted;
  the tree diff shows no trace of it.
- B: `{8,19}` changed to `{80,190}`. Prediction: short-values, low-entropy and word-stays tests fail, the rest
  green. Result: exactly those 3. Reverted; `git status` clean afterwards.

## Visible result (scratch project)
`say-once add` with the grader's text, then `say-once list`:
- `Hit staging with curl -H "X-Api-Key: $STAGING_API_KEY" https://staging.example.internal/api` stored intact.
- `Staging login: password: $<random Tr0...> and Authorization: Bearer ab12cd34ef56` listed as
  `Staging login: password: [secret] and Authorization: Bearer [secret]`; the value was not found in `.say-once`.

## Known limits
- An all-capitals value such as `$PA55W0RD` is kept (reads as a variable name).
- Bearer: a token of 8 to 19 letters in one case with no digit, or letters in Capitalized words, is read as prose
  and kept ("Bearer authentication"). 20 or more characters are always scrubbed as before.
- Entropy and password-token passes still run after the exemption; a long reference name holding digits could
  still be cut by them (not seen).

## Conflicts / blocked
None. TASK.md says the audit is committed; it is in plan/s8/fix-secret-vars/audit.md.

## Landing review

Reviewer: Opus 5.5 (claude-opus-5-5), a fresh context that did not write the lane. Read the diff
fedb1d2..62de728; differential runs of `secrets.scrub` on main's and the branch's `solution/lib`,
extracted with `git archive` into scratch (deleted afterwards).

### What I ran
- Diff scope: only `secrets.py`, the new test file and this audit change; `git diff fedb1d2 -- tests/`
  shows only `tests/test_s8_fix_secret_vars.py`. `test_guard`, `test_secrets_redteam`, `test_s8_redteam`
  and `test_secrets_falsepos` are unchanged and green.
- Part A attacks of my own, 101 cases (all-caps `$` values, a reference then punctuation then a value,
  glued values, nested braces, multiline, `.env` values shaped `$NAME`, repeated references, JSON and
  YAML, quoted forms, flags, URLs), main against branch.
- Part B attacks, 81 cases: Bearer tokens of 8 to 19 characters (lower case with digits, mixed case,
  base64url with `-` `_`, trailing `=`, quoted, curl `-H`, `Authorization:Bearer` with no space, tab,
  newline) and prose probes.
- A realistic corpus of 101 rule texts (commands, URLs, env names, CI snippets, prose): 14 outputs
  differ, every one an intended kind (a `$NAME`/`${NAME}` reference kept, or the word `Bearer` kept
  before a scrubbed token or a reference).
- Mutation (a line the executor did not touch): dropped `or _is_var_ref(value)` from `prose`.
  Written prediction: `test_the_grader_text`, `test_forms_in_assign`, `test_prose`, `test_sentence_end`
  fail; everything else green. Result: exactly those 4 fail, 991 run, red-team suites green. Reverted
  with `git checkout`; `git status` and `git diff HEAD` empty afterwards.
- Gates on 62de728: suite 991 OK in 41 s; `SAY_ONCE_TEST_NO_GIT=1` OK; `tests/run-py39` OK (991);
  `claude plugin validate solution` passed with warnings; `./check` all PASS; `git merge-tree` against
  origin/main (bef3913, after a fetch) clean.
- Secrets search over the diff (provider prefixes, private keys, URL credentials, every literal of
  16+ characters): nothing found.

### Findings
1. **High, a regression: a second reference or a `}` lets a glued value through.** The new `_ASSIGN`
   alternative `\$\{[A-Z_][A-Z0-9_]*\}[^\s;&|"'<>`,}\\]*` stops its tail at the next `}`, so the rest
   stays in the text and no later pass catches it. Main scrubbed all of these whole:
   - `PASSWORD=${A}${B}sunrise77`: main `PASSWORD=[secret]`, branch `PASSWORD=[secret]}sunrise77`;
   - `password: ${A}${B}hunter22`: main `password: [secret]`, branch `password: [secret]}hunter22`;
   - `export DB_PASSWORD=${A}${B}Sunrise77`: main `export [secret]`, branch
     `export DB_PASSWORD=[secret]}Sunrise77`;
   - `TOKEN=${T}ab}12xq`: main `TOKEN=[secret]`, branch `TOKEN=[secret]}12xq`.
   A possible repair, tried only in a scratch copy against my probe sets (not against the suite):
   drop `}` from that alternative's tail class (secrets.py line 158). With it every case above is
   `[secret]` again and no other probe changes for the worse.
2. **Low, accepted limit:** an all-capitals value after `$` is kept: `PASSWORD=$HUNTER22`,
   `export API_KEY=$K9X2M7Q4`, `PW=$_HUNTER`. Recorded above as the author's known limit.
3. **Low, not a regression:** the "plain words" exemption in Part B keeps word-shaped tokens:
   `Bearer correcthorsebattery`, `Bearer xkqzvbwmrt`, `Bearer xkqz.vbwm.rtpl`, `Bearer abc~def+gh/ij`,
   `Bearer a-b_c-d_e-f`. Main kept them too. A random machine token rarely passes (it needs no digit and
   no capital inside a run); a person-chosen token does. The audit's "letters in one case" overstates
   it: an all-capitals token (`Bearer ABCDEFGHIJKLMNOP`) is scrubbed.
4. **Low, not a regression:** Part B does not reach a quoted token (`Bearer "ab12cd34ef"`), `BEARER`
   in capitals, or `Bearer: tok`; main kept all three as well.
5. **Low, false positive:** prose with a digit after `Bearer` is now scrubbed: `the Bearer k8s-token is
   in vault` becomes `the Bearer [secret] is in vault`; also `Bearer python3.12`, `Bearer gpt4o-mini`,
   `Bearer header123`. Over-scrubbing only.
6. **Info:** `PW='$DB_PASS'hunter22` now comes out as `[secret]` whole (main kept `hunter22`): wider, not
   a leak.

### Verdict: fix
Finding 1 is a secret that main scrubbed and the branch keeps. Everything else holds: the intended
references are kept, the corpus shows only intended differences, Part B leaks nothing main scrubbed,
and the gates are green.

## Fix round
Executor: Sonnet 5.5 (claude-sonnet-5-5). Commit on top of 64267a8.

- Finding 1 repaired: `}` dropped from the tail class of the `${NAME}` alternative in `_ASSIGN`
  (secrets.py line 158). Test `test_second_reference_or_brace_before_a_value` holds the reviewer's four cases
  and `PASSWORD=${A}${B}${C}<value>`. It failed first (`PASSWORD=[secret]}monkey46` kept the value), green after.
- Prediction (written before the mutation): putting `}` back fails only that new test; every other test,
  the red-team suites included, stays green. Result: 992 run, exactly 1 failure, that test. Reverted by
  restoring the repaired file; `git diff` shows only the one-character repair.
- Gates: suite 992 OK; `SAY_ONCE_TEST_NO_GIT=1` OK; `tests/run-py39` OK; `claude plugin validate solution`
  passed with warnings; `./check` all PASS.
- Finding 3, wording corrected: the "plain words" exemption keeps a token only when it is word-shaped (no digit
  and no capital inside a run), not "letters in one case". An all-capitals token (`Bearer ABCDEFGHIJKLMNOP`) is
  scrubbed. Known limit, kept as before by main: `Bearer correcthorsebattery`, `Bearer xkqzvbwmrt`,
  `Bearer xkqz.vbwm.rtpl`, `Bearer abc~def+gh/ij`, `Bearer a-b_c-d_e-f`.
- Finding 5, known limit, stays (errs toward scrubbing): prose with a digit after `Bearer` is scrubbed, as in
  `the Bearer k8s-token is in vault`, `Bearer python3.12`, `Bearer gpt4o-mini`.
- Finding 4, known limit, not this lane's: `Bearer "ab12cd34ef"` (quoted), `BEARER` in capitals and
  `Bearer: tok` are kept, as on main.

## Re-review after the fix round

Reviewer: Opus 5.5 (claude-opus-5-5), the same landing reviewer. Range 64267a8..690ef5b. The fix
changes one character class (secrets.py line 158) and adds one test. Main is now bef3913, and its
`secrets.py` is the same as at fedb1d2.

### What I ran
- **Probes, main (bef3913) against the branch.** I re-ran every earlier probe set:
  - the 101 Part A attacks, plus the 19 glued probes from the first review;
  - the 81 Bearer and prose probes;
  - the 101 realistic rule texts.

  For each output that differs, I listed every word the branch shows and main hid, leaving out
  reference names and the word `Bearer`. All three sets came back empty. The four cases of the first
  review's finding 1 now come out as `[secret]`, as on main.
- **New glued forms, 57 cases:**
  - `${A}x${B}value`, `${A}}value`, `${A}}}}value`, `${A}}${B}value`, `${A}{value}`;
  - `${A}${B:-value}`, and five references glued in a row;
  - spaced and tab-separated forms, and `\n` and `\r\n` between the parts;
  - JSON, YAML and quoted forms;
  - a shell separator inside the value;
  - on the keep side, `${NAME}}` and `{ token: ${TOKEN}}` in object literals.
- **Mutation, a line no one had mutated:** the `Bearer` skip in `assign` was made never to fire
  (`if False and ...`). Prediction, written first: exactly 3 failures, all in `BearerPartB`
  (`test_short_values_scrubbed`, `test_word_stays`, `test_reference_kept`), and everything else green.
  Result: 992 run, exactly those 3 failed. Reverted with `git checkout`; `git status` and
  `git diff HEAD` are empty, and the mutated text is gone from the file.
- **Gates on 690ef5b:**
  - the suite: 992 OK in 41 s;
  - `SAY_ONCE_TEST_NO_GIT=1`: OK;
  - `tests/run-py39`: OK;
  - `claude plugin validate solution`: passed with warnings;
  - `./check`: all PASS;
  - `git merge-tree` against origin/main bef3913, after a fetch: clean.

  `git diff fedb1d2 -- tests/` still shows only the new test file. The red-team, false-positive and
  guard suites are unchanged and green.
- **Secrets search over 64267a8..HEAD:** nothing found. The only long literals are made-up example
  tokens in this audit.

### Findings
1. **Low, the earlier finding 1 is fixed.** Every glued form I tried, with a second reference, a
   stray `}`, nesting, or a literal between the references, is scrubbed at least as far as on main.
2. **Low, a shell separator inside the value, only with a one-letter reference name.**
   - The case: in `PASSWORD=${A}${B}sun|rise77`, main scrubs the whole value; the branch gives
     `PASSWORD=[secret]|rise77`. The same happens with `&`, `<`, a backquote, `,` and `;`.
   - Why main scrubbed it: by accident. Main cut the value to `${A`, which is shorter than 4
     characters, so it kept it, and the prose pass then took the whole run.
   - Main with any other name: with a name of 2 or more letters, main shows more than the branch.
     For `PASSWORD=${DB_PASS}sun|rise77`, main gives `[secret]}sun|rise77` and the branch gives
     `[secret]|rise77`.
   - Main without a reference: main also stops a plain value at a separator. For
     `PASSWORD=Tr0ub4|dor9x`, main gives `[secret]|dor9x`.

   So the branch follows main's own rule for where a value ends. To follow the coordinator's rule
   word for word, this lane would have to change that rule for every value, which is beyond the lane.
3. **Low, false positive from the fix round.** A `${NAME}` that closes an object literal loses the
   object's brace and is scrubbed:
   - `{ token: ${TOKEN}}` becomes `{ token: [secret]`;
   - `X-Api-Key: ${API_KEY}}` becomes `X-Api-Key: [secret]`.

   Main gave `[secret]}}`, so the reference was scrubbed on main too; only the closing brace is lost.
   This scrubs more than main did; it does not leak.
4. **Info:** findings 2 to 6 of the first review stand as recorded in the fix round.

### Verdict: land
No value that main scrubbed on its own terms survives on the branch. Finding 2 is the one literal
exception, and it comes from main's own cut on a one-letter name; I judged it not a regression and
name it here so the coordinator can overrule. The gates are green.
