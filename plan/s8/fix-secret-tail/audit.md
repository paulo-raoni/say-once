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
