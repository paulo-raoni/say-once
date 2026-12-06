# Audit: fix-secret-nested

Executor: Sonnet 5.5 (claude-sonnet-5-5). Branch `fix/s8-secret-nested` from main f8e4c37. Read the task
with Revision 1 and the critique.

## Mechanism (finding 3)

`_ASSIGN.sub(assign, text)` became `_sub_assign(text, assign)`, a forward search loop over the whole
string. `assign` now returns None to keep a match. On a kept match (quoted or plain value), the value
span is scanned once for a nested name with `_next_name`; a nested name that is not secret costs only
its name; a secret name runs `_ASSIGN.match(text, start)` and `assign` on the whole string, so the
PR #57 glued-tail mark (`mark`, `_eat_tails`), the `_BEARER_TAIL` lookahead and `_LOCATION` see text
past the outer value. A scrubbed nested match may end past the outer value (`env: {DB_PASSWORD: v}`);
the loop then continues after it. A nested name followed by `[secret]` is skipped without a match
(keeps the `token=[secret]x=` chain linear).

`_next_name` is not a regex search. It walks back from each `:` or `=`, because a search with the name
pattern is quadratic on `x: a.a.a.a. ...` (8 s at 50 KB, against 0.5 s on main) while a run of name
characters is read once this way. A differential test against the regex over 300,000 random strings
found 0 differences (script in scratch, not committed).

Prose: for an unquoted value, `_tail_end` after the value adds `mark` after `[secret]`, as `assign` and
`flag` do. This is a second cause (the prose value stops at `\`), in the same file.

## Gates

- unittest discover: 1057 tests OK, 41.8 s (skipped 1). `SAY_ONCE_TEST_NO_GIT=1`: OK, 39.8 s (skipped
  75). `tests/run-py39`: OK, 72.9 s (skipped 78; slower interpreter, not the 60 s gate).
- `claude plugin validate solution`: passed with the usual warnings.
- `./check`: all PASS except "no secrets", which lists `plan/s8/blind-grading-2.md`,
  `plan/s8/fix-secret-vars/TASK.md` and `plan/s8/fix-secret-vars/critique.md`. They are tracked on
  main f8e4c37 (URL-credential examples in docs), not from this lane. My test file first tripped the
  same rule (a `postgres://u:v(at)h` case) and was changed to build the string at run time. Blocked:
  needs the author to fix those three files.
- Protected suites unchanged; `git diff f8e4c37 -- tests/` shows only `tests/test_s8_fix_secret_nested.py`.
  The tail test file keeps its now stale comment at line 142 ("the prose pass stops at a backslash on
  main too"); left alone, the test is not weaker.
- Secrets: added lines searched for key shapes, private keys, URL credentials, bearer tokens; none.
- Fail-first: on main 7 of 11 tests in the new file fail (MustChange x4, ProseCaughtOnMain, the two
  accepted over-scrubbing pins). PinsOnBoth, MustStay, KnownLimits and Linear pass on both.

## Timing (50 KB, main / branch, seconds)

`a=` chain 0.006 / 0.045; `x:x=` 0.005 / 0.043; `token=[secret]` chain 0.003 / 0.005;
`n=abcdefgh=` 0.005 / 0.015; `a.b=` chain after `config:` 0.006 / 0.035; URL query list 0.027 / 0.026;
`token=[secret]x=` chain 0.004 / 0.010; separator runs, tail runs, backslash runs, many assignments:
equal or under 0.011. `x: a.a.a.` 0.50 / 0.50. Pre-existing on main and unchanged: top-level `a.a.a.`
takes 8 s (quadratic name search in `_ASSIGN`); not touched. The test gate is 0.25 s per 50 KB chain.
The two chains of plain `a=` and `x:x=` are about 7x main (a constant factor, linear).

## Main versus branch

Corpus: 34,630 distinct strings (string constants of every .py file in the repo and worktrees, every
line of every .md, 111 hand-written rule texts with URLs and configs). 54 outputs differ, all more
scrubbing; no private-use mark in any output. By the finding 4 rule, 9 outputs have a word that main
removed back in the output; each is a secret-named key main swallowed with its value, now in front of
`[secret]`: `--env=DB_PASSWORD=`, `docker run -e=DB_PASSWORD=`, `?client_secret=`, `?id_token_hint=`,
`?refresh_token=`, `AWS_SECRET_ACCESS_KEY=`, `keyStorePassword=`, `secretKeyRef` (a doc line) and the
doc line quoting `config: DB_PASSWORD=`. None is a finding. The rest: the critique's must-change
cases, the doc lines that quote them, and new ones found in the rule texts: `GITHUB_TOKEN=<v>`,
`API_TOKEN=<v>` after `Remember:`/`env:` (real leaks now closed).

## Accepted over-scrubbing (author, Revision 1; pinned with the date 2026-12-06)

Same rule as main at top level, now at nested positions: `?token_type=bearer`, `?session_id=...`,
`?key=...`, `config: token_ttl=3600`, `config: password_policy=strict`, `config: secret_name=prod-db`,
`settings: api_key_header=X-Api-Key`, `k8s: secretKeyRef: name=db` (becomes
`secretKeyRef: [secret]`), the keyword before a Windows path (`the secret is C:\Users\x\key.pem`
becomes `the secret is [secret]`). Seen in the corpus beyond the list: `?auth=none`,
`mongodb://h/db?authSource=admin` becomes `?authSource=[secret]`, `callback ... session_id`.

## Known limits (pinned)

- The prose tail keeps `\tiger99` and `\nightowl` (stops before `\n \t \r`, as for PASSWORD=abc\ndef).
- Not built, other lane: `redis://:<v>@h` (empty user) and `https://a.io/?sig=<v>`.
- Top-level `a.a.a.` is quadratic on main and here.
- A nested name more than one separator away from the outer match is covered; a name whose `:` or
  `=` falls after the outer value span (`k : v` with spaces) is not rescanned.

## Mutation

Prediction (before): with the nested scan neutered (`nm = None` in `_sub_assign`), fail: both tests of
MustChange that check the nested leaks, the later-secret test, ProseCaughtOnMain, and both
AcceptedOverScrubbing tests (6). Stay green: backslash prose test (other cause), PinsOnBoth, MustStay,
KnownLimits, Linear. Result: exactly those 6 failed. Reverted with `git checkout`; tree clean, no
`MUTATION` in the file. The prose-tail mutation was not run.

## Cleanup

Scratch only under the lane's scratch folder; no process left; no `__pycache__` left in the worktree.

## Landing review

Reviewer: Opus 5.5 (claude-opus-5-5), a fresh context that did not write the lane. Read TASK.md with
Revision 1, the critique, this audit and the diff `f8e4c37..HEAD`. Main moved past f8e4c37 with docs
only; `git merge-tree origin/main HEAD` merges clean, and every gate below ran on that merged tree.
Probes compared main's and the branch's `secrets.py` side by side in a scratch folder, now deleted.

### What I ran

- **Diff:** `git diff f8e4c37 -- tests/` shows only `tests/test_s8_fix_secret_nested.py`. The
  protected suites are unchanged and green.
- **Attack:** about 75 hand-built nested forms: JSON in JSON, YAML, URL fragments, several nested
  levels, quoted nested values, nested names behind a non-secret name with tails glued on, and a
  later `-p`, flag or prose secret after a nested tail. Then two grammar fuzzers (75,000 strings,
  default scrub, prose off and entropy off) that compared main and the branch on unique value
  tokens.
- **`_next_name`:** a differential test against `_ASSIGN`'s name part, searched over
  `[scan, end)`, on 400,000 random strings: 0 differences. Timing on 50 KB strings: the
  executor's shapes plus 17 new ones.
- **Corpus:** 172 hand-written rule texts (URLs, OAuth, signed links, webhooks, configs, .env,
  docker, k8s, connection strings, CLI), each with an 8- and a 10-character value: 344 texts, and 108
  outputs differ. Findings 1 and 5 list the differences. The rest are more scrubbing, or a
  secret-named key back in front of `[secret]` (finding 4 of the critique).
- **Mark and idempotence fuzz:** 120,000 runs, with `max_len` and with inputs that already hold
  U+E000. No private-use character reached any output. On the same input, `scrub(scrub(x)) == scrub(x)`
  fails 1,524 times on the branch and 2,779 times on main, so the branch is no worse.
- **Fail-first:** the new file run against main fails 7 of 11 tests, as the audit says.
- **Mutation (the prose backslash tail, which the executor did not mutate).** Prediction, written
  first: with `tail = ""` in `prose()`, exactly 2 tests fail, `MustChange.test_prose_backslash_tail`
  and `AcceptedOverScrubbing.test_pinned`, and everything else stays green. Result: those 2 failed
  and nothing else (1057 tests). Reverted with `git checkout`. `git diff --exit-code` is clean, and
  `MUTATION` occurs 0 times in the file.
- **Gates on the merged tree:**
  - the suite: 1057 tests OK in 41.5 s;
  - `SAY_ONCE_TEST_NO_GIT=1`: OK in 39.7 s;
  - `tests/run-py39`: OK in 72.0 s (the slower interpreter);
  - `claude plugin validate solution`: passed with warnings;
  - `./check`: 1 FAIL (finding 4).
- **Secrets:** I searched the added lines for provider keys, private keys, URL credentials, bearer
  tokens, JWTs and long base64. No real secret. One placeholder trips `./check` (finding 4).

### Findings

1. **High (fix): secrets that main scrubbed reach storage on the branch.** In a kept outer value,
   the re-scan now scrubs a nested `token=`, `password=` or `api_key=`. Its PR #57 tail stops before a
   separator that opens a new name. The prose pass then sees `[secret]` and stops. On main, the prose
   pass caught the same keyword, and its value ran up to the next space, over the following key's
   value. Each of these is fully scrubbed on main, and the branch keeps the part after the separator
   (`<w>`):
   - `curl https://x.io/?token=<v>&sig=<w>`: a signed download link; `sig=<w>` is kept;
   - `url: https://x.io/?api_key=<v>&hash=<w>`;
   - `export URL=https://x.io/?token=<v>;q=<w>`;
   - `cfg: password=<v>;q=<w>`, `  db: password=<v>&q=<w>`, `cfg: api_key=<v>,q:<w>` and
     `cfg: token=<v>|q=<w>`.

   The audit's comparison ("54 outputs differ, all more scrubbing") did not include this shape. A
   possible direction, for the author to choose: at a nested position the prose pass would catch,
   leave the match to the prose pass when it is on, or give the nested scrub the prose value's
   extent. Each shape above should become a must-change test.
2. **Low (fix, or the author pins it): a nested scrub can remove the anchor of a later pass.**
   - `env: AUTH_TOKEN=--token <w>`: main gives `--token [secret]`, the branch gives `[secret] <w>`;
   - `DB_PASSWORD=apiKey:"<w>"` behind another name: the quoted value is kept.

   Main does the same at top level (`AUTH_TOKEN=--token <w>` leaks on main), and the shapes are
   contrived. Still, main scrubbed them in nested position.
3. **Medium (fix): the re-scan is quadratic on a new shape.** The shape is a nested secret name that
   `assign` keeps, here by the `_LOCATION` rule: `"x:" + "token:in:" * N`.

   | Size | Main | Branch |
   |---|---|---|
   | 25 KB | 0.002 s | 0.081 s |
   | 50 KB | 0.003 s | 0.290 s |
   | 100 KB | 0.007 s | 1.127 s |
   | 200 KB | 0.016 s | 4.474 s |

   `"x:" + "password:at:" * N` behaves the same (3.2 s at 200 KB). Each kept nested match runs
   `_ASSIGN.match`, and its value runs to the end of the outer value: about 0.9 s of 1.1 s at 100 KB
   is spent in `re.match`. So the `_sub_assign` docstring ("reads each character of a value a
   bounded number of times") is not true, and the `Linear` test lacks this shape. The critique's
   target was under 0.05 s per 50 KB string. Every other shape I timed stayed within it: 16 new
   ones, among them the `[secret]` chains, quoted chains, weak `pin` chains, `Bearer` chains,
   `$VAR` chains, backslash and tail runs.
4. **Low (fix, gate): `./check` fails on the merged tree.** "no secrets" flags this audit. Line 33
   holds a URL-credential placeholder (scheme, user, colon, value, at sign) in the executor's text.
   Write it with `(at)`, as main did in PR #58.
5. **Low (author decision): over-scrubbing that Revision 1 does not list.**
   - `mongodb://h1:27017/db?authSource=admin` gives `authSource=[secret]`;
   - `?auth=none`;
   - `?token_type_hint=access_token` (in critique finding 5, but not named in Revision 1);
   - `config: TOKEN_EXPIRY=3600`;
   - `valueFrom: secretKeyRef: key=password` gives `secretKeyRef: [secret]`.

   The audit records the first two as "seen beyond the list" without the author's acceptance.
6. **Info: leaks on both main and the branch** (not regressions, another lane):
   - `cfg: DB_PASSWORD = <v>`, `DB_PASSWORD =<v>`, `DB_PASSWORD :<v>`: a space before the
     separator puts it outside the outer value;
   - `cfg: "DB_PASSWORD"=<v>`;
   - escaped JSON inside JSON (`{"a": "{\"DB_PASSWORD\": \"<v>\"}"}`);
   - `config: password=mysql -u r -p<w>`.
7. **Info: verified.**
   - `_next_name` matches the regex it replaces.
   - No mark leaks, and idempotence is no worse than on main.
   - The executor's timings and the 7-of-11 fail-first reproduce.
   - The words that come back in the corpus are either secret-named keys (accepted by critique
     finding 4) or harmless query keys main had swallowed (`format=json`, `channel=C1`).
   - The comment at line 142 of the tail test is stale, as the audit says.

### Verdict: fix

Findings 1 and 3 block the landing: finding 1 is a secret that main scrubbed and the branch keeps.
Finding 4 blocks the hand-in gate. Findings 2 and 5 need the author's decision in the fix round.

## Fix round

Executor: Sonnet 5.5 (claude-sonnet-5-5). Revision 2 of TASK.md; the one fix round.

### What changed

- **Finding 1 (the regression).** The nested pass now runs after the prose and flag passes, not in the
  first assign pass: `_scrub_once` calls `_sub_assign(text, assign)` as before (top level only), and
  `_sub_assign(text, assign, nested=True)` once more after the flag pass, before entropy. So a keyword
  value (`token=`, `password=`, `api_key=`) keeps the extent the prose pass gave it (to the next space),
  because the prose pass has already scrubbed it, exactly as on main. The nested pass only adds what
  neither main's passes found (the `_PASSWORD` and `_token` names). All seven reviewer shapes now give
  main's output with the prose pass on; with it off they scrub the value and keep the rest.
- **Finding 2.** Same change: the flag, `-p` and quoted-prose passes see the original text. `env:
  AUTH_TOKEN=--token <w>` gives `AUTH_TOKEN=[secret] [secret]`, and `x: DB_PASSWORD=apiKey:"<w>"`
  scrubs the quoted value.
- **Finding 3 (quadratic).** A nested match is first read through a window of 256 characters
  (`_ASSIGN.match(text, start, endpos)`). A kept match (its value starts with a location, `token:in:`)
  costs the window, not the rest of the outer value. A match that scrubs, or that hits the window,
  is read whole once and the scan continues after it. Weak names (`pin`, `seed`) and a quoted value
  longer than the window are read whole, as their keep decision depends on the whole value. Docstring
  rewritten to say this. Timings, seconds, main / branch: `x:` + `token:in:` chain 50 KB 0.003 / 0.038,
  100 KB 0.009 / 0.083, 200 KB 0.017 / 0.181 (reviewer's branch before the fix: 4.5 s); `password:at:`
  200 KB 0.015 / 0.146; `a=` chain 200 KB 0.023 / 0.167; `x:x=` 0.021 / 0.164; `pin=abc` chain 0.125 /
  0.163. Growth is linear (about 4x per doubling of 2x is not seen; 2x to 2.2x). The Linear test now runs
  13 shapes at 50, 100 and 200 KB with a gate of 0.25 s per 50 KB.
- **Finding 4.** The URL-credential example in this audit is written with `(at)`.
- **Finding 5 (author decision, accepted).** Pinned with the date 2026-12-06 in
  `FixRoundAcceptedOverScrubbing`: `authSource=admin` in a mongodb URL, `?auth=none`,
  `?token_type_hint=access_token`, `config: TOKEN_EXPIRY=3600`, `valueFrom: secretKeyRef: key=password`
  (becomes `secretKeyRef: [secret]`).
- **Finding 6 (known limits, another lane), pinned in `FixRoundKnownLimits`:** a space before the
  separator in a nested name (`cfg: DB_PASSWORD = <v>`), a quoted nested name (`cfg: "DB_PASSWORD"=<v>`),
  escaped JSON inside JSON, and `config: password=mysql -u r -p<w>` (the `-p<w>` stays).

### Tests

- New in the file: `FixRoundSignedUrls` (2 tests), `FixRoundAcceptedOverScrubbing`,
  `FixRoundKnownLimits`, `FixRoundProperty`, and Linear widened. Against the first-round code, the
  fail-first run gives 4 failures: the property test, both `FixRoundSignedUrls` tests, and Linear.
  The accepted-over-scrubbing and known-limit pins pass on both, as pins.
- Property test: for every string constant in `tests/` and `solution/` and every line of every `.md`
  in the repo (with a `:` or `=`, under 300 characters) plus nine reviewer shapes, every character that
  the scrub replaced with the re-scan switched off (the test patches `_sub_assign` to ignore `nested`;
  that equals main plus the prose tail) stays replaced with it on. Exempt: a name directly before its
  `:` or `=` (a secret-named key that main swallowed with its value and that now stands in front of
  `[secret]`). Run by difflib alignment.
- The same property against real main (`secrets.py` at f8e4c37) over 34,854 strings (the PR #57 corpora,
  the repo, and 115 hand-written rule texts): 71 outputs differ, all more scrubbing or a key back in
  front of `[secret]`; 4 flagged by the character check, all `?refresh_token=`, `?id_token_hint=`,
  `AWS_SECRET_ACCESS_KEY=`-style keys that main swallowed; difflib mis-aligns a few key characters, so
  the test keeps the key exemption. No private-use character in any output.
- The random value in the tests no longer starts with n, t or r (after a backslash that is a JSON
  escape, a known limit); the first run flaked once on `\rrpnp3019`.

### Mutation

Prediction (before): moving the nested pass back into the first assign pass (and removing the late one)
fails `FixRoundSignedUrls` (both tests) and `FixRoundProperty`, and nothing else; Linear, the accepted pins,
the known limits and MustChange stay green. Result: exactly those 3 failed. Reverted with
`git checkout`; tree clean, no `MUTATION` in the file.

### Gates on the merge with origin/main

Run on a detached merge commit of HEAD and origin/main (`git merge-tree` clean; the scratch worktree is
removed): unittest discover 1062 tests OK in 44.3 s; with `SAY_ONCE_TEST_NO_GIT=1` OK in 42.5 s;
`tests/run-py39` OK; `claude plugin validate solution` passed with warnings; `./check` all PASS (no
secrets: 456 files looked at). `git diff f8e4c37 -- tests/` shows only the new file. Added lines searched
for secrets: none. No process left, no `__pycache__` left.

## Re-review after the fix round

Reviewer: Opus 5.5 (claude-opus-5-5), the same context that wrote the landing review; it did not
write the fix. Read Revision 2, the "Fix round" section and the diff `3ab1864..HEAD`. Main (f8e4c37),
the first round (3ab1864) and HEAD were loaded side by side in a scratch folder, now deleted.

### What I ran

- **First-review cases:** 60 hand-built nested forms, including all of findings 1 and 2. Each ran
  4 ways (default, prose off, entropy off, both off), checked character by character against main
  (difflib) and by value tokens. No value that main removed is kept. The only hit is difflib
  misaligning one letter of a key in `a=b=c=DB_PASSWORD=<v>`.
- **Corpus:** the same 344 texts as the landing review, character check against main. 94 outputs
  differ. The check flags 5, all secret-named keys back in front of `[secret]` (`-e=DB_PASSWORD=`,
  `--env=AUTH_TOKEN=`, `keyStorePassword=`, `secret_key_base=`). No value is kept.
- **Grammar fuzz:** 40,000 strings per mode, checking value-position tokens against main. Default
  mode: 75 strings keep a token main removed (finding 2). Entropy off: 0. Prose and entropy off: 0.
  In 160,000 runs (`max_len` among them) no private-use character reached an output.
- **The 256-character window:**
  - a nested value of 250 to 261, 300, 600 and 5,000 characters, bare, with a glued tail, quoted, and
    in a URL followed by `&page=2`;
  - a nested name more than 256 characters past the outer value's start, and a second nested name
    behind a long first one;
  - a location-kept nested match (`token:in:`) followed by a secret;
  - long weak values, `${X}`, `$CAPS` and `Bearer` values;
  - a value ending at 254 to 258 characters with `;tail`, `&q=`, a space, a quote or a backslash
    after it.

  Every extent is whole, except finding 4.
- **Timing:** my first-review shapes plus 15 new ones, at 50, 100 and 200 KB.
- **Property test:** read it, and probed its exemption with handmade outputs.
- **Mutation:** one fresh mutation (below).
- **Gates on the merge with origin/main** (`merge-tree` clean):
  - the suite: 1062 tests OK in 45.0 s;
  - `SAY_ONCE_TEST_NO_GIT=1`: OK in 42.7 s;
  - `tests/run-py39`: OK in 78.1 s;
  - `claude plugin validate solution`: passed with warnings;
  - `./check`: all PASS (no secrets: 456 files looked at).

  `git diff f8e4c37 HEAD -- tests/` shows only the new file. The protected suites are unchanged and
  green.
- **Secrets:** I searched the lines added in `3ab1864..HEAD`. None.

### Mutation

Prediction, written first: replacing `elif r is not None and inner.end() >= cap and cap < len(text):`
with `elif False:` leaves a scrubbed nested value longer than the window cut at 256 characters, and
no test fails, because no test has a nested value over 256 characters. Result: with the mutation,
`config: DB_PASSWORD=` followed by a 360-character value keeps its last 104 characters in the output,
with the entropy pass on or off. The whole suite stayed green: 1062 tests OK. Reverted with
`git checkout`; `git diff --exit-code` is clean, and `MUTATION` occurs 0 times in the file.

### Findings

1. **Medium (fix): the re-scan is still quadratic, on weak names.** When a weak name (`pin`, `seed`,
   `signature`, `passcode`) is kept inside the window, the code reads its value again with no window,
   up to the end of the outer value.

   | Shape (main stays under 0.02 s) | 50 KB | 100 KB | 200 KB |
   |---|---|---|---|
   | `"x:" + "pin:in:" * N` | 0.48 s | 1.70 s | 6.2 s |
   | `seed:at:` | 0.43 s | 1.45 s | 5.4 s |
   | `signature:on:` (after `cfg=`) | | | 3.4 s |
   | `passcode:in:` | | | 3.8 s |
   | `db_pin:in:` | | | 4.6 s |
   | `PIN:in:` | | | 6.2 s |
   | `x: "pin:in:...` inside quotes | | | 6.6 s |

   The executor's shapes are now linear: `token:in:` takes 0.18 s and `password:at:` 0.17 s at
   200 KB. The Linear test has `pin=abc ` (the space ends each value), not a weak chain.
2. **Medium (fix): Revision 2's rule, "each character that main replaced stays replaced", fails
   through the entropy pass.** The nested pass runs before the entropy pass. Its `[secret]` splits a
   run that main's entropy pass judged as a whole, with the key inside it. The remainder is then too
   short to be caught:
   - `env: DB_PASSWORD=seed:'mz81&kq'`: main gives `env: [secret]'`, the branch gives
     `env: DB_PASSWORD=[secret]'mz81&kq'`;
   - `settings = page=DB_PASSWORD:seed:'Kd72mn&Pq3x}Rs9'`: the same.

   75 of 40,000 fuzz strings in default mode, and 0 with the entropy pass off. A realistic remainder
   of high entropy is still caught (`'h7Gq9Lm2Xk4Pz8RtW3vN6bYc'` after a quote, `&`, `<` or a
   backtick). A possible direction: run the nested pass after the entropy pass, or let the entropy
   pass see the original text, as the flag and prose passes now do.
3. **Low (fix): the window's full re-read of a scrubbed nested value is not tested.** The mutation
   above leaves 104 characters of a secret in the output, and every test stays green. Add a nested
   value longer than 256 characters (at 255, 256 and 257, entropy on and off).
4. **Low (info): the window can misjudge a long `$` value.** `cfg: DB_PASSWORD=$` followed by 255 or
   more capitals and then `zz9q` is kept: the window sees an all-capitals `$NAME` reference. The
   first round scrubbed it. Main keeps it too, so this is not below main, and the shape is
   contrived.
5. **Low (test strength): the property test's exemption is broader than critique finding 4.**
   - `_KEY` (`[A-Za-z0-9_.-]+[:=]`) exempts any name-like run followed by `:` or `=`, anywhere in the
     text. The critique's rule exempts only a secret-named key that stands in front of `[secret]`.
   - So a leaked value that ends with one `=` (base64 with one padding character, such as
     `Qz81xyw9Kd8=`) or with `:` is exempt on its own. Today such a leak is caught only because the
     separator before it is not exempt.
   - The baseline is not main either. It patches `_sub_assign` to skip the nested scan, which runs
     the top-level pass a second time and includes the prose tail. It is close to main; I compared
     against real main separately (above).
6. **Info: verified.**
   - Landing-review findings 1, 2 and 4 are fixed.
   - Findings 5 and 6 are pinned with the date.
   - Finding 3 is fixed for its own shapes, but not for weak names (finding 1 here).

### Verdict: fix

Findings 1 and 2 block the landing. Finding 2 breaks the character rule that Revision 2 set, and
finding 1 is the same quadratic class on a sibling path. Finding 3 should come with the same fix.
Revision 2 called the fix round the only one, so the author decides how these are handled.

## Second fix round

Executor: Sonnet 5.5 (claude-sonnet-5-5). Revision 3 of TASK.md (owner-approved). `origin/main` was
merged in first (merge commit, no rebase; README and plan files only).

### What changed

- **Finding 1 (quadratic on weak names).** The work the scan spends on a match it keeps is now charged
  to a budget per outer value: 2000 plus 8 per character of the outer value (`_NESTED_BASE`,
  `_NESTED_PER_CHAR`). Charged: the window read of a kept match, and the full re-read of a weak name
  or a quoted value (so the weak re-read cannot escape the cap). A match that scrubs makes progress
  and is not charged. When the budget is spent the scan of that outer value stops, and the rest of it
  is left to the passes that already ran, as on main. So nothing below main is kept. Timings, seconds,
  main / branch, at 50, 100 and 200 KB: `pin:in:` 0.004 / 0.005, 0.009 / 0.011, 0.015 / 0.022;
  `seed:at:` and `signature:on:`, `passcode:in:`, `db_pin:in:`, `PIN:in:`, `"pin:in:`: all within
  0.025 at 200 KB (reviewer's branch before: 3.4 to 6.6 s); `token:in:` 0.004 / 0.015, 0.007 / 0.034,
  0.015 / 0.075. The Linear test adds the reviewer's chains and two of mine (`api_key:no:` strong,
  `secret_seed:to:pass:` mixed), each under the same gate (0.25 s per 50 KB), and fails on the
  second-round code.
- **Finding 2 (entropy).** Instead of a second entropy pass after the nested one, the nested pass now
  runs last: after prose, flag and main's whole entropy block (`_ENTROPIC` and password tokens). Those
  passes see exactly the text main gave them, so every character main's entropy pass replaced is still
  replaced; the nested pass only adds. This is the same guarantee as the owner's "second net", without
  merging spans of two outputs, and I judged it simpler and safer. Deviation from the wording of
  Revision 3: noted here for the author. The reviewer's `env: DB_PASSWORD=seed:'mz81&kq'` now gives no
  more of the value than main (main: `env: [secret]'`).
- **Finding 3 (long nested value).** Test `test_long_nested_value_scrubbed_to_its_end`: nested values
  of 255, 256, 257, 360 and 5,000 characters, bare and in a URL before `&page=2`, entropy on and off,
  scrubbed to their end. With the long re-read turned off, it fails.
- **Finding 4 (long `$` value)** stays: not below main (main keeps it). Pinned as a known limit
  (`cfg: DB_PASSWORD=$AAAA...zz9q`, 300 capitals).
- **Finding 5 (property test).** The exemption now follows the critique's rule: a secret-named key (by
  `is_secret_name`) followed by its separator, kept only when the output holds that key and separator
  directly in front of `[secret]`. The comparison is against real main: `git show f8e4c37:...` is
  loaded as a module (the test skips without git history), over the repository strings and `.md`
  lines, the reviewer's shapes, and a seeded fuzz (seed 20261206, 6,000 generated strings from keys,
  separators, quotes, glued tails, `--token` and the reviewer's `seed:'...&...'` shape, default mode).
  The old patched-baseline property test stays.

### Judgement call in the property test

It counts only letters and digits that main replaced and the branch kept. Main's password-token
pass sometimes takes a quote, a bracket or a separator next to a value with it (`'[[secret]`,
`[[secret]: [secret]|`); a branch that keeps such a punctuation mark is not keeping a secret. The
reviewer's `&` case is still covered, since its letters are checked. The comparison also masks
`[secret]` before aligning (difflib otherwise matches its letters with the text's letters).

### Mutation

Predictions, written before each run (from the plan for the round): (a) the budget set huge: only
`Linear.test_chains` fails; (b) the long re-read branch off (`elif False`): only the long-value
test fails; (c) the nested pass moved back before entropy: the reviewer's entropy case, the fuzz, the
shapes and the repository-strings tests against main, and the old property test fail; the rest
green. Results: (a) exactly `test_chains`; (b) exactly the long-value test; (c) exactly those 5.
Each reverted with `git checkout`; tree clean; `MUTATION` occurs 0 times.

### Gates (on the branch, which holds the merge of origin/main)

Suite 1068 tests OK in 55.8 s (skipped 1; close to the 60 s gate, the new fuzz and repository tests
add about 3 s); `SAY_ONCE_TEST_NO_GIT=1` OK in 48.0 s; `tests/run-py39` OK; `claude plugin validate
solution` passed with warnings; `./check` all PASS (no secrets: 463 files). `git diff f8e4c37 -- tests/`
shows only the new file. Against the first-round test file, the lines removed are mine and only
stricter: the exemption narrowed, the alignment masks `[secret]`, one shape list lengthened; no
assertion loosened. No process left, no `__pycache__` left.

## Re-review after the second fix round

Reviewer: Opus 5.5 (claude-opus-5-5), the context that wrote the two earlier reviews; it wrote none of
the code. Read Revision 3, the "Second fix round" section and the diff `35a104b..HEAD`. Real main
(origin/main's `secrets.py`, the same file as f8e4c37) and HEAD were loaded side by side in a scratch
folder, now deleted.

### What I ran

- **Fuzz against real main**, from a grammar of keys, nested chains, quotes, glued tails, prose,
  flags, `-p`, `Bearer` and `[secret]`:
  - A character check (`[secret]` masked, only letters and digits counted, secret-named keys in
    front of `[secret]` exempt): 30,000 strings in default mode and 30,000 with entropy off.
  - A check that uses no difflib: every value is a unique token, and a token that main removed
    entirely must not appear in the branch's output. 40,000 strings each in default mode, entropy
    off and prose off.
  - Whether a private-use mark reaches any output.
- **Timing:** the seven weak-name chains and the earlier shapes, plus nine new shapes that try to
  drain or dodge the budget, at 50, 100 and 200 KB.
- **Fail-first:** the new test file against the second-round `secrets.py` (35a104b).
- **Mutation:** one fresh mutation (below).
- **Gates on the merge with origin/main.** origin/main has moved to 3e50383 (PR #62, plan files
  only) since the executor's merge, and `merge-tree` is still clean.
- **Secrets:** I searched the lines added in `35a104b..HEAD`.

### Mutation

Prediction, written first: replace the budget charge of the weak or quoted full re-read
(`budget -= max(span_end, inner.end() if inner else 0) - start`) with `pass`. Then only
`Linear.test_chains` fails, because the weak chains go quadratic again. Every other test stays green,
the property tests included, because the mutation changes time, not output. Result: exactly
`Linear.test_chains` failed (1068 tests, 50.6 s). Reverted with `git checkout`; `git diff
--exit-code` is clean, and `MUTATION` occurs 0 times. The executor mutated the budget size, the long
re-read and the pass order; this line is a different one.

### Findings

1. **Info, for the owner: the deviation meets the guarantee.**
   - **The structure.** The prose, flag and entropy passes, and the password-token pass, now see the
     same text as on main. The top-level assign pass is unchanged. The only addition before them is
     the prose backslash tail, which only adds scrubbing. The nested pass runs last and only adds
     `[secret]`.
   - **The fuzz agrees.**
     - The character check found 0 letters or digits that main removed and the branch keeps, in
       default mode and with entropy off.
     - The token check found 0 leaks in all three modes.
     - No mark reached any output.
   - **Can the entropy pass cut a nested value?** Yes, but never below main. The entropy pass can
     swallow a nested name together with the front of its value: `config: DB_PASSWORD=<24
     high-entropy characters>.lowpart99` gives `config: [secret].lowpart99`. The nested pass then no
     longer sees the name, so `.lowpart99` stays. Main gives exactly the same output, so this is not
     below main. Compared with the first fix round, though, which scrubbed the whole value, it is a
     lost improvement.
   - **What the owner must decide.** Whether this way of meeting the "second net" is acceptable
     instead of the owner's literal wording; a decision the owner recorded is the owner's to
     change.
2. **Info: linear time holds.**
   - The seven weak-name chains take 0.020 to 0.025 s at 200 KB (main 0.016 to 0.018 s).
   - `token:in:` and `password:at:` take 0.077 s at 200 KB.
   - Nine new shapes grow about 2x per doubling of the input:
     - a long glued tail after a kept chain (strong and weak names);
     - many short outer values, each with its own base budget (`a:pin:in:x `);
     - many 250-character values of `pin:in:`;
     - a quoted value of more than 256 characters, kept and read again per outer value;
     - a scrub (which is not charged) followed by a chain;
     - a chain followed by one huge quoted value;
     - a weak quoted chain;
     - a location tail.

     The worst is `a:pin:in:x ` repeated: 0.067, 0.154 and 0.388 s at 50, 100 and 200 KB (main
     0.017, 0.039 and 0.101 s). That is linear, at about 4x main. No shape is quadratic.
3. **Low: the property test's judgement is sound for its purpose, with three limits.**
   - **Counting and masking are sound.** Counting only letters and digits drops punctuation that
     main's password-token pass takes, and masking `[secret]` stops its letters from aligning with
     the text.
   - **Alignment.** difflib can match a kept value's letters with an identical run elsewhere in the
     text, which could hide a leak when the same letters occur twice. My unique-token fuzz needs no
     alignment and found nothing.
   - **Key exemption.** `_key_exempt` exempts a key when that key and `[secret]` occur together
     anywhere in the output, not at that position. Only the key's own characters are affected.
   - **Where the main comparison runs.** It needs git history: it runs in the suite and in the
     `SAY_ONCE_TEST_NO_GIT=1` run, but it is skipped in `tests/run-py39` (81 skipped against 78
     before).
4. **Info: the new tests fail first.** Against 35a104b these fail:
   - the entropy case;
   - the three property tests against main (checked with git available);
   - the old property test;
   - `Linear`.

   The long-value test passes on 35a104b by design: that code already had the long re-read. It
   fails only with the re-read turned off, which both the executor and the first re-review showed.
5. **Info: gates on the merge with origin/main.**
   - The suite: 1068 tests OK in 51.2 s and in 51.7 s on two runs. Under the 60 s budget, not over,
     with about 8 s to spare; the executor measured 55.8 s.
   - `SAY_ONCE_TEST_NO_GIT=1`: OK in 52.2 s.
   - `tests/run-py39`: OK in 96.6 s.
   - `claude plugin validate solution`: passed with warnings.
   - `./check`: all PASS (465 files looked at).
   - `git diff f8e4c37 HEAD -- tests/` shows only the new file. The protected suites are unchanged
     and green.
   - No secrets in the added lines.
   - The branch is one docs PR behind origin/main, and the merge is clean.

### Verdict: land

I found no value that main removed and the branch keeps, and no quadratic shape. Finding 1 is the
owner's decision: the nested pass runs last, in place of the owner's literal "second net".

## Owner's addition

Executor: Sonnet 5.5 (claude-sonnet-5-5). Revision 4 of TASK.md. `origin/main` merged in first (no rebase).

- **Frozen reference.** `tests/fixtures/main_secrets_f8e4c37.py` is `solution/lib/say_once/secrets.py` at
  f8e4c37, with a six-line header saying what it is. The test loads it under the module name
  `say_once_main_secrets` (exec of the file, never registered as `say_once.secrets`). It imports
  `common` and `gitrun` from the live `say_once` package; that is satisfied by the live code, as the
  task allowed. The git-history loader (`git show`) and its skip are gone, so nothing depends on
  history: the guarantee tests run under `SAY_ONCE_TEST_NO_GIT=1` and `tests/run-py39`.
- **Guarantee test** (`FixRound2Property`, default suite, no environment variable): a seeded fuzz
  (seed 20261206, 6,000 generated strings), the repo strings and `.md` lines, and the reviewer's
  shapes. Every letter or digit the reference redacts is redacted by the live code, except a secret-named
  key in front of `[secret]` (critique rule). The three tests take about 0.6 s together.
- **Timing:** `WorstShapeTiming`, 200 KB of `a:pin:in:x ` repeated, limit 2 s (it takes about 0.03 s).
  The Linear test stays.
- **Fail-first:** with the nested pass moved back before entropy, 5 tests fail (the entropy case, the
  fuzz, the shapes, the repo strings, the older property test). Reverted; tree clean; `MUTATION` 0 times.

Gates: suite 1078 tests OK in 50.4 s; `SAY_ONCE_TEST_NO_GIT=1` OK in 48.6 s (the new file has no skip);
`tests/run-py39` OK, the guarantee tests run there; `claude plugin validate solution` passed with
warnings; `./check` all PASS (no secrets: 472 files); `git merge-tree` against origin/main clean.
