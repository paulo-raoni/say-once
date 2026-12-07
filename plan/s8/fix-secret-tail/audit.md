# Audit: fix-secret-tail

Executor: Sonnet 5.5 (claude-sonnet-5-5). Branch `fix/s8-secret-tail` from main 7d726e6. Task read with
its Revision 1 and the critique.

## Inventory of cuts

- `_ASSIGN` plain value: stops at whitespace and `; & | " ' < > ` , } \`. Plain value after `${NAME}`:
  same minus `}`. Quoted value: runs to the closing quote (not affected).
- `_PROSE`: stops only at whitespace, quote and `\`. Whole run on `|;&,<>}` and a backquote. It keeps
  a tail after a backslash (`the password is monkey53\dragon93` gives `[secret]\dragon93`, on main
  too). Not fixed: the task scopes the rule to assign and flag. Reported here.
- `_FLAG_VALUE` (`--password X`, `-pX`): stops at whitespace, quotes, backquote, `; | &`.
- Entropy and password-token passes: catch a tail by luck only.

## Rule built

`_TAIL_UNIT` / `_tail_end` / `_sub_tail` in `solution/lib/say_once/secrets.py`: the critique's finding 4 rule
(separators `; & | < > ` , } \`, then a letter or digit, then a run to the next space, quote or separator,
repeated; stops before a new NAME= or NAME:, a `\n \t \r` escape, and a separator not followed by a
letter or digit). `_sub_tail` is a search loop: a pass returns None to keep (scanning resumes right
after the match, so `X=1;TOKEN=abc12345` still scrubs the second assignment), or (replacement, end)
to eat the tail. Used in `assign`, `flag` (flag and `-p`). Only unquoted values take a tail.
Length is counted on head plus tail.

Judgement call (deviation, one line): a head under 4 characters with no letter or digit (`[[`, `$`) takes
no tail. Without it `"sessions":[[<stamp>, ...` in a plan text and `DB_PASSWORD=$<x>` began to scrub,
which is not a glued secret tail. Everything else is as the critique wrote it.

One change from the critique's keep list: `{ token: ${TOKEN}}` is scrubbed on main already
(`{ token: [secret]`), so the test pins main's output, not the unchanged text.

## Gates

- unittest discover: 1023 tests OK (43 s), skipped 1. `SAY_ONCE_TEST_NO_GIT=1`: OK. `tests/run-py39`: OK.
- `claude plugin validate solution`: passed (with warnings it always gives). `./check`: all PASS.
- test_guard, test_secrets_redteam, test_s8_redteam, test_secrets_falsepos, test_s8_fix_secret_vars:
  unchanged and green. `git diff 7d726e6 -- tests/`: only the new `tests/test_s8_fix_secret_tail.py`.
- Secrets: diff searched for key shapes; none.
- New test file on main: 14 of 20 fail (every Part A test, the 4 accepted-over-scrubbing, second-assignment
  scan); quoted/prose keep-green and known limits pass on both.

## Main versus branch

Corpus: 33,375 distinct strings (every string constant in tests/ and solution/ .py files, every line of
every .md in the repo and worktree, which holds the PR #54 review texts) plus 111 hand-written rule
texts (`rules.txt` in scratch). 51 outputs differ. All are more scrubbing of a glued tail: by diff, no
change is an insertion or a non-`[secret]` replacement except `DB_PASS=abc|dor9xyz`, unchanged on main and
now scrubbed (finding 2). The rest are the critique's cases, the md lines that quote them, and:
`AWS_SECRET=abc/def+ghi|jkl`, `auth_token: abcdefgh1234|ijkl5678`, `passphrase=Tr0ub4dor&3`,
`PASSWORD=abcd1234<in.txt` and `>out.txt`, `PASSWORD=abcd1234||echo fail`, `pw=abcd1234,efgh`,
`password: required|optional per environment` (now `[secret] per environment`), `SECRET=abcd1234;more;DEBUG=1`
(now `[secret];DEBUG=1`), `--token abcd1234;echo ok` (`[secret] ok`). Unchanged as on main: all the
"must stay" cases, `PASSWORD=abcd1234,DEBUG=1`, URL queries, `X=1;TOKEN=...`.

## Accepted over-scrubbing (author, pinned in tests with the date 2026-12-06)

`TOKEN=abc123;make test` -> `TOKEN=[secret] test`; `DB_PASSWORD=secret123&&npm start` ->
`DB_PASSWORD=[secret] start`; `Set AUTH_PROVIDER=github,google` -> `...=[secret]`;
`` `KEY_FILE=keys/dev.pem|tee` `` -> `` `KEY_FILE=[secret]` ``. Same family seen in the corpus:
`SECRET=a;more;DEBUG=1` loses `more`; `password: required|optional x` loses `|optional`'s word.

## Known limits (pinned in tests)

- `PASSWORD=Tr0ub4&x=9` keeps `&x=9` (new-assignment stop).
- `PASSWORD=Tr0ub4|!x9` keeps `|!x9` (a letter or digit must follow the separator).
- `PASSWORD=Tr0ub4"dor9x` keeps `"dor9x` (quotes are not separators).
- Also: the prose pass keeps a tail after `\` (above); `PASSWORD=abc\ndef` is read as a JSON escape and kept.

## Mutation

Prediction (written before): with `_tail_end` neutered, all Part A tests, the four accepted
over-scrubbing tests and `test_second_assignment_is_still_scanned` fail; keep-green, known limits and the
rest of KeepStructure stay green; no older suite changes. Result: 14 failures in the new file, the same
names, and the full suite shows only those 14. Reverted with `git checkout` after committing; tree clean,
no `MUTATION` left in the file.

## Out of scope, left alone

`config: DB_PASSWORD=...` (a secret glued after another name): not fixed, not in the comparison.
Process check: no process left running.

## Landing review

Reviewer: Opus 5.5 (claude-opus-5-5), a fresh context that did not write the lane. Read the task with
its Revision 1, the critique, this audit and the diff 7d726e6..f91c255. Probes ran against copies of
main and of the branch extracted to a scratch folder, now deleted.

### Verdict: fix

A secret that main scrubbed is kept on the branch (finding 1). By the lane's own bar that is a blocker.

### What I ran

- `git diff 7d726e6 -- tests/`: only `tests/test_s8_fix_secret_tail.py` (172 lines added).
- My own attacks, main against branch: every separator in the assign, export, `name:`, `--name=`,
  `--name value` and `mysql -p` forms; repeated and doubled separators; multiline input; a tail followed
  by a new assignment; quoted heads with glued tails; a command or keyword glued after the tail
  (156 + 60 inputs); punctuation heads under every secret name (959 + 102 inputs).
- Corpus: 173 hand-written rule lines (commands, URLs, JSON, YAML, Markdown, env lists) plus 29
  six-line blocks of them, 202 texts. 12 outputs differ (finding 4).
- Timing: `scrub` on ten 50 KB adversarial strings (separators only, long tail runs, backslash runs,
  many assignments, long name-like runs, random separator mixes). Branch 0.002 to 0.015 s, main
  0.004 to 0.165 s. No backtracking blow-up: every lookahead in `_TAIL_UNIT` is linear in its unit,
  and units never overlap.
- Mutation (finding 6).
- Gates: suite 1023 tests OK, skipped 1, 41.3 s wall; `SAY_ONCE_TEST_NO_GIT=1` OK (skipped 75);
  `tests/run-py39` OK (skipped 78); `claude plugin validate solution` passed with its usual warnings;
  `./check` all PASS; after `git fetch`, `git merge-tree --write-tree origin/main HEAD` is clean
  (origin/main at a185699); test_guard, test_secrets_redteam, test_s8_redteam, test_secrets_falsepos and
  test_s8_fix_secret_vars have no diff against 7d726e6 and pass (120 tests).
- Secrets: the added lines searched for provider key shapes, private-key headers, JWTs and long
  base64 runs. Nothing; the only long run is the fake `abcdefgh1234` in this audit.

### Findings

1. **Blocker: the eaten tail hides a later secret from the flag, `-p` and prose passes.** The tail
   is consumed before those passes run, so a command or keyword glued after it disappears, and the
   value it introduced is no longer seen. Main scrubbed each of these; the branch keeps the password:
   - `DB_PASSWORD=Zk81mq7T;mysql -u root -phunter42 app`: main `...;mysql -u root -p[secret] app`,
     branch `DB_PASSWORD=[secret] -u root -phunter42 app`. Same with `&&`, `|`, `||`, `&`, `,` and a
     backquote, and with `mysqldump` and `mariadb`.
   - `--token Zk81mq7T;mysql -u root -phunter42 app`: the flag pass eats `;mysql` before `_MYSQL_P`
     runs; branch `--token [secret] -u root -phunter42 app`.
   - `DB_PASSWORD=Zk81mq7T;password is hunter42`: main `...;password is [secret]`, branch
     `DB_PASSWORD=[secret] is hunter42`. Same with `token was ...`.
   No test covers a glued command or keyword after a tail. The fix must either leave later passes
   able to see the eaten text (for example, scrub the eaten tail's text through the later passes, or
   apply tails only after every pass has run), or stop the tail before a unit that a later pass keys
   on. Add these cases as tests that fail on f91c255.
2. **Medium: the executor's deviation keeps a short punctuation head and its tail.** A head under 4
   characters with no letter or digit takes no tail, so the length is judged on the head alone, which
   undoes Revision 1's "length on head plus tail" for those heads. Under a name the prose pass misses,
   the whole secret is kept: `DB_PASSWORD=#&kd93JslQ`, `SECRET_KEY=%;Zx81kQpw`,
   `export GITHUB_TOKEN=#&Zx81kQpw7`. In my grid, 789 of 959 inputs (seven secret names, fifteen
   punctuation heads, nine separators) keep the whole value. Main keeps the same 789, so this is not a
   regression, but it is a leak the lane was set to close. The two examples in the brief,
   `PASSWORD=$|realvalue` and `PW=[[|secret12`, are scrubbed on both, by the prose and password-token
   passes, not by this rule. The deviation is not pinned by any test and its motivating cases are a
   plan line and a placeholder. The author decides: drop the deviation, narrow it to the placeholder
   shape (`$<...>`), or record it as a known limit with a test.
3. **Low: a quoted head keeps a glued tail.** `DB_PASSWORD="Zk81mq"|Tt7r` and
   `--password 'Zk|81mq'|Tt7r` keep `|Tt7r`, on main too. By design (only unquoted values take a
   tail), but it is not listed among the known limits.
4. **Low: corpus differences, all more scrubbing of a glued tail.** The 12 differing outputs are the
   four accepted cases (also inside blocks), plus three of the same shapes not in the list of four:
   `For tests use PASSWORD=test1234;never in prod` loses `;never`, `./rotate --key=current,next` loses
   `,next`, and `password: required|optional per environment` loses `|optional` (the last is in this
   audit). All intended by the accepted families; the author may want them named.
5. **Info: unchanged leaks seen on both.** A tail after a newline (`DB_PASSWORD=Zk81mq|\nTt7r`) or after
   a JSON escape (`DB_PASSWORD=Zk81mq\nTt7r` as typed text) is kept on main and branch. The second is
   the audit's recorded limit.
6. **Mutation, the line the executor did not touch.** Prediction, written first: deleting the
   new-assignment lookahead of `_TAIL_UNIT` fails exactly two tests, both in the new file,
   `KeepStructure.test_cases_keep_what_is_not_a_tail` and `KnownLimits.test_new_assignment_stop`;
   everything else, the protected suites included, stays green. Result: exactly those two failed,
   1023 run. Reverted with `git checkout`; `git status --short` empty and the lookahead present again.
   The checks exercise the stop and are not coupled elsewhere.

## Fix round

Executor: Sonnet 5.5 (claude-sonnet-5-5), Revision 2.

- **Finding 1 (blocker), fixed by ordering.** The assign, flag and `-p` passes no longer eat the tail.
  They only write a private-use mark after `[secret]` when a glued tail exists (the mark char is chosen
  not to occur in the text). Every other pass (prose, flag, `-p`, entropy, password tokens) then runs on
  the text as main sees it. Tails are eaten last (`_eat_tails`), only after a marked `[secret]`, and a
  tail stops before any later `[secret]`. All marks are dropped there. New tests, each failing on the
  previous commit: `mysql`, `mysqldump`, `mariadb` after an assign tail and after a `--token` tail,
  with `;`, `&&`, `|`, `||`, `&`, `,` and a backquote, and `password is` / `token was` after an
  assign tail. One exception, same on main (the flag value itself takes a comma): `--token X,mysql ... -pPW`
  keeps the password on main and branch, so the flag test skips `,`.
- **Finding 2, narrowed.** A head takes no tail only when it is made entirely of `$ [ ] ( ) { }`.
  Pinned: `DB_PASSWORD=#&kd93JslQ`, `SECRET_KEY=%;Zx81kQpw`, `export GITHUB_TOKEN=#&Zx81kQpw7` are
  scrubbed whole (fail on the previous commit); `"sessions":[[<stamp>, ...` and
  `DB_PASSWORD=$<mixed case>` stay unchanged.
- **Comparison re-run.** 33,721 strings (the corpus now includes the review and revision text) plus the
  111 hand-written texts: 73 differ from main. None has fewer `[secret]` than main; every difference is
  more scrubbing of a glued tail, or of a value main kept (`DB_PASS=abc|dor9xyz`, `DB_PASSWORD=#&kd93JslQ`).
- **Finding 3, known limit:** a quoted head keeps a glued tail (`DB_PASSWORD="Zk81mq"|Tt7r`, on main
  too). Pinned in a test.
- **Finding 4, more accepted over-scrubbing (pinned, 2026-12-06):** `For tests use
  PASSWORD=test1234;never in prod` loses `;never`; `./rotate --key=current,next` loses `,next`;
  `password: required|optional per environment` loses `|optional`.
- **Finding 5** stays as recorded (tail after a newline or a typed JSON escape is kept, on main too).
- **Mutation.** Prediction first: calling `_eat_tails` right after the assign pass and between the two
  flag passes (the old ordering) fails exactly `test_mysql_after_assign_tail`,
  `test_mysql_after_flag_tail` and `test_prose_after_assign_tail`, and nothing else. Result: exactly
  those three, 1030 run. Reverted with `git checkout` after the commit; tree clean, no `MUTATION` left.
- **Gates:** suite 1030 OK (41 s); no-git run OK; run-py39 OK; plugin validate passed; `./check` all
  PASS; `git diff 7d726e6 -- tests/` shows only the new file; no secrets in the diff;
  `git merge-tree --write-tree origin/main HEAD` clean against a185699.

## Re-review after the fix round

Reviewer: Opus 5.5 (claude-opus-5-5), the same landing reviewer, on 8686d44..9555932 (ecb62fe the fix,
9555932 the audit), against Revision 2. Probes ran against copies of main 7d726e6 and of the branch in
a scratch folder, now deleted.

### Verdict: land

No value main scrubbed is kept on the branch, and the mark never reaches an output.

### What I ran

- Main against branch, with an automatic check that flags any letter-and-digit word main removed and
  the branch keeps, and any private-use character in an output that the input did not hold:
  finding-1 cases with `;`, `&&`, `|`, `||`, `&`, `,` and a backquote, for `mysql`, `mysqldump`,
  `mariadb`, flag tails, prose keywords and second assignments (87 inputs); the name/head/separator
  grid (959); head and separator attacks (385); the rule corpus, now 176 lines plus 30 blocks (206).
  Zero regressions and zero mark leaks in all four.
- Mark attacks: 300,000 fuzzed `scrub` calls (30,000 random texts built from secret names, values,
  separators, quotes, `[secret]`, `\n`, `$`, `[[` and private-use characters, each under the defaults,
  `max_len=20`, `use_entropy=False`, `use_prose=False` and an env value): no mark in any output.
  Texts that already hold U+E000, U+E001 or U+F8FF, `[secret]` followed by such a character, and a text
  holding all 6,400 characters U+E000..U+F8FF (the mark then moves past the range): the literal
  characters are kept, no text after them is eaten or kept differently from the rule.
- Exit paths: every caller of `secrets.scrub` (main, remember, tidy, expire, guard, backstop, usage,
  failures, store, and `common.scrubbed` and its sibling) gets text only from `scrub`. `scrub` returns
  text only through `_scrub_once`, which always ends in `_eat_tails`. The one early return
  (`text is None`) comes before any mark, and an exception between marking and eating returns nothing.
- Timing: eight 50 KB adversarial strings, including the all-private-use text and tails full of
  `[secret]`: branch 0.006 to 0.016 s, main 0.005 to 0.012 s.
- Gates: suite 1030 OK, skipped 1, 41.3 s wall; `SAY_ONCE_TEST_NO_GIT=1` OK; `tests/run-py39` OK;
  `claude plugin validate solution` passed with its usual warnings; `./check` all PASS; after `git fetch`,
  `git merge-tree --write-tree origin/main HEAD` clean against a185699; `git diff 7d726e6 -- tests/`
  shows only the new file; the five protected suites have no diff and pass.
- Secrets: the fix-round diff searched for provider key shapes, private-key headers, JWTs and long
  base64 runs. Nothing.

### Findings

1. **Finding 1 is fixed.** Every review case now keeps the later secret scrubbed, as on main:
   `DB_PASSWORD=Zk81mq7T;mysql -u root -phunter42 app` gives `DB_PASSWORD=[secret] -u root -p[secret] app`.
   The glued command word (`mysql`) is still eaten, the accepted "next word" family.
2. **The mark holds.** It never reached an output in any probe, input text holding private-use
   characters cannot steer it, and every exit path passes through `_eat_tails`. Low: no test pins
   either property; a test that scrubs text holding U+E000 and asserts no private-use character is
   added would guard a future change.
3. **The narrowed head rule is as Revision 2 says.** In the grid, only the heads `$`, `(` and `[[`
   still keep the whole value (165 of 959, all the same on main, by the author's decision); `#`, `%`,
   `!`, `@` and the rest are scrubbed whole. Low: a structural head of 4 or more characters is
   scrubbed but keeps its tail, `DB_PASSWORD=$$$$|Zx81kQpw7` gives `[secret]|Zx81kQpw7`, as on main.
4. **Corpus: 14 of 206 differ, all more scrubbing of a glued tail.** The four accepted cases, the three
   pinned in the fix round, their blocks, and one new line of the comma family:
   `Use API_KEY=[[set-me]],then restart` loses `,then`. Info.
5. **Info: the `[secret]` stop in `_eat_tails` is not pinned.** Removing it would only over-scrub
   (a later `[secret]` eaten), never leak; `DB_PASSWORD=Zk81mq|a/<entropic run> more` shows it working
   (`[secret][secret] more`).
6. **Mutation, a line the executor did not touch.** Prediction, written first: widening the structural
   head set to `$[](){}#%` fails exactly `PunctuationHeads.test_other_heads_take_the_tail` and nothing
   else. Result: exactly that one, 1030 run. Reverted with `git checkout`; `git status --short` empty and
   the original set present again.
