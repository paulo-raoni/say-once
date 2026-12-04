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
