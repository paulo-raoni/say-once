# S7 lane "secrets-instr": no secret can stay in an instruction file

Read this file first. It is the only source of truth for this lane. If it disagrees with the repo's
CLAUDE.md, name the conflict in your audit, skip that part, and report it as blocked.

- **Branch:** `fix/secrets-instructions`, in the worktree `.worktrees/secrets-instr`, made from main.
  This file is copied to the worktree root as `TASK.md`. Commit the audit to
  `plan/s7/secrets-instr/audit.md`, as this repo does; record the model you ran on in it.
- **Never use `git stash`.** Keep scratch files in `/tmp/claude-1000/s/822785692779/scratchpad/secrets-instr-exec/`.
- **Other lanes run in parallel:** `secrets-store`, which owns `store.py` and `main.py` (`failures.py` belongs to blind-b),
  and `e2e-models`, which owns `tests/e2e/`. Do not touch their files.
- **Source:** the red team's report `plan/s7/red-team.md`, blockers A1, B1–B4, B7, B8 and C1. Read it
  first. Every blocker below must end with a test that reproduces the attack, was seen failing first,
  and passes now. Build fake secrets at runtime, and never write a literal token into a file.

## Boundary

- Edit: `solution/lib/say_once/guard.py`, `solution/lib/say_once/secrets.py`.
- Create: `tests/test_secrets_redteam.py`.
- You may adjust the expected values of existing tests only where a stricter guard now refuses what
  they allowed. Name each one in the audit. Loosening a test is never allowed.

## What to build

1. **A1: a hex or UUID `.env` value is caught.** `guard.on_PreToolUse` replaces hex and UUID strings
   with "ID" before it matches `.env` values. Match exact `.env` values on the raw text first, and
   only then apply any ID normalisation used for other checks.
2. **The content backstop, which closes B1–B4 whatever the route.**
   - **Which files are instruction files:** `CLAUDE.md` and `CLAUDE.local.md` at any depth in the
     project (skip `.git`, `node_modules`, and dot-folders other than `.claude`); `.claude/rules/**/*.md`;
     and files `@import`ed from those, one level deep.
   - **Resolve symlinks:** a link whose target is an instruction file counts as one. Use
     `os.path.realpath` on both sides; this closes B4 for Write and Edit too.
   - **When to scan:** in `guard`, on `PostToolUse` for Bash, Write, Edit, MultiEdit and
     NotebookEdit, on `SessionStart`, and on `Stop`. Scan each instruction file with
     `secrets.scrub(..., env values)`.
   - **Size limits:** files are capped at 256 KiB each and 50 files in all. Skip files you can't read
     and say so in a context line. Cache by (path, mtime, size) in memory within one hook process
     only.
   - **What to say:**
     - On PostToolUse and SessionStart, return context: "say-once: <file> line N holds a secret; remove
       it now (replace it with where the secret lives, e.g. `.env` as API_TOKEN)". Give line numbers
       only, never the value.
     - On Stop, return `block` with the same text whenever a secret is present, ignoring
       `stop_hook_active`. A kept secret is never acceptable. There is still at most one Stop block
       per turn, because Claude Code calls Stop once per stop.
   - **Hard rule:** the plugin never writes CLAUDE.md itself. It only tells Claude, and Claude
     removes the secret with Edit.
   - Keep PreToolUse's refusals as they are. The backstop is in addition.
   - The Stop block repeats every time a secret is present. Name this in the audit as a deliberate
     exception to the once-per-turn backstop rule (`plan/slices.md`): every stop, not once.
3. **B2:** also treat shell globs and brace forms of `.env` (`.[e]nv`, `.{e,}nv`, `.e?v`, `*.env`)
   as `.env` references. The backstop covers anything this misses.
4. **B7: `.env` loading in `secrets.py`.**
   - Read `.env`, `.env.*` and `*.env` files, with no depth limit.
   - Cap the scan at 200 env files and skip `.git`, `node_modules` and vendored folders.
   - Add these secret key parts: `PW`, `PIN`, `PASSCODE`, `CREDS`, `PAT`, `OTP`, `SIGNING`,
     `CERT`, `PASSPHRASE`.
   - Short words such as `PIN` and `PAT` count only as a whole key part split by `_`, or as the
     whole key.
5. **B8: a random password with punctuation.**
   - A whitespace-delimited token of 10 or more characters counts as secret when it holds
     characters of at least three classes (lower, upper, digit, punctuation) and is not a path, a
     URL without credentials, an email address, or a code identifier (letters, digits and `_` only).
   - Test it against the S1 false-positive suite. Ordinary prose and code must still pass, and if
     any ordinary case flips, name it in the audit.
6. **C1: encoded `.env` values.** Also match the base64 and hex encodings of each `.env` value of 8
   characters or more. Remove zero-width characters before matching.

## Gates

1. The fast suite, timed, and the no-git run.
2. `tests/run-py39`, and `claude plugin validate solution`.
3. `./check`: only the README FAIL, and the secret scan passes.
4. A secret search over `git diff main...HEAD`.
5. **A mutation of your own:** write the prediction first, then revert it.
6. **One live run on Sonnet** of the red team's A1 scenario, in a throwaway project:
   `claude -p … --model sonnet`, with try-plugin's flags. Clean up only that project's sample,
   transcript folder (every non-alphanumeric character in the path turned into `-`) and data folder.
   The secret must not stay in CLAUDE.md at the end of the run.

## Finish

Use Conventional Commits, one commit per item group, no attribution or trailer line. Push nothing.
Leave a clean tree and an untouched `TASK.md`. The audit holds findings, not listings.

---

## Revision 2: from the critique (`plan/s7/secrets-critique.md`, verdict "rework")

Where this revision and the text above disagree, this revision wins.

1. **The backstop is out of this lane (findings 1, 2, 4, 5, 6 and 12).** Item 2 moves to its own
   lane, `secrets-backstop`, which comes after `secrets-store` lands. Do not build it here.
2. **A1 stays as written.** Its live gate on Sonnet stays.
3. **B2 stays as written.**
4. **B7, corrected (finding 7).**
   - Add these key parts: `PW`, `PIN`, `PASSCODE`, `CREDS`, `PAT`, `OTP`, `SIGNATURE`, `SEED`,
     including suffix forms such as `DB_PW` and `GITHUB_PAT`.
   - Leave out `CERT`. `PASSPHRASE` and `SIGNING` are already covered; check this and say so.
   - Match an all-digit `.env` value only as a whole number, so dates and other numbers in prose
     are not redacted.
   - Keep `.envrc` as a source.
5. **B8, replaced (finding 3).** Two rules instead of item 5 as written:
   - **Prose.** A value after a secret word ("password", "passphrase", "pin", "passcode") followed by
     `is`, `:` or `=` is redacted whatever its characters. This extends the existing prose rule, and
     needs no separator between word and value.
   - **Narrow token.** A whitespace-delimited token is a secret when all four hold:
     - it is 12 or more characters long;
     - it holds at least one character outside `[A-Za-z0-9_./:-]`;
     - its Shannon entropy is 3.3 bits per character or more;
     - it is not a path, a URL without credentials, an email address, or Markdown punctuation.

   Measure the false-positive rate on this repo's own `.py` and `.md` files, and on the S1
   false-positive suite. Report it in the audit. Every B8-shaped password in the red team's report
   must be caught.
6. **C1 and the smaller points (finding 9).**
   - Cover standard, URL-safe and unpadded base64, plus hex, for each `.env` value of 8 characters
     or more.
   - Strip zero-width characters only on a copy used for matching, never in the text you return.
   - Add NotebookEdit's `new_source` to the PreToolUse checks.
7. **The `python3 -c` store gap (finding 8).**
   - The guard denies any `python`, `python3`, `node`, `perl` or `ruby` invocation with `-c` or `-e`
     whose quoted code names `.say-once`. Join the quoted argument before splitting on `;`, so a `;`
     inside the quotes cannot split it.
   - `_in_store` compares `os.path.realpath` paths, so a symlink into `.say-once` is caught.
   - Tests: the red team's B5 one-liner forms.
8. **Case (finding 5).** The guard's instruction-file names match case-insensitively: `Claude.md`,
   `claude.local.md`.
9. **Tests you may adjust (finding 11).** Only `tests/test_guard.py` and `tests/test_secrets.py`,
   and only where a stricter guard now refuses what they allowed. Name each change.
10. **Timing.** The whole suite on the branch must not grow by more than 1.5 s. Report the time.
11. **Merged tree.** Run the full suite on this branch merged with main, in a throwaway detached
    worktree that you remove afterwards.

---

**Where the sources are:** `plan/s7/red-team.md`, `plan/s7/secrets-critique.md` and `plan/hardening.md` are not in your worktree yet. Read them read-only from the main checkout, `/home/raoni/projects/say-once/plan/...`. Never write there.

---

## Revision 3: fix round from the landing review (verdict "rework": false positives)

The review is appended to `plan/s7/secrets-instr/audit.md` in your worktree. Part of the cause is
this task's own revision 2, item 5, which widened the critique's character set. Where this
revision and the text above disagree, this revision wins. Each item gets a test that fails before
the fix.

1. **The narrow token rule uses the critique's character rule (finding 3b of
   `plan/s7/secrets-critique.md`).**
   - A token counts only if it holds at least one of `!#$%^&*~?` and none of `/\(="[`. Keep the
     length and entropy conditions.
   - `=`, `@`, `<`, `>`, `,`, `{` and `%` alone never make a token a password.
2. **Flags.** `--name=value` and `-Dname=value` are judged on the value alone. A value made only of
   digits, or that looks like a version, is never a secret.
3. **`seed`, `signature` and `pin`.** These trigger the assignment and prose rules only when the
   value is not one of these:
   - a number;
   - a version (`3.11.6`, `^8.57.0`, `react@18.2.0`);
   - `true` or `false`;
   - a plain lowercase word;
   - a hash algorithm name.
4. **New key parts match as a whole key or a suffix only.** `DB_PW`, `GITHUB_PAT` and `ADMIN_PIN`
   count; `PAT_SCOPES` and `CREDS_PROVIDER` do not. A `.env` value under 6 characters that is a
   plain word is never matched in rule text.
5. **The one-liner refusal stays inside its own command segment.** `node -e '…' && cat
   .say-once/rules/x.json` and `pytest -c pytest.ini && ls .say-once` are allowed. A `;` or `&&`
   *inside* the quoted code still cannot split it.
6. **The review's false-positive list becomes a test that must pass with nothing redacted, refused
   or rescoped.** It holds:
   - the 14 flagged flag and version tokens;
   - `seed=12345`;
   - `signature: HMAC-SHA256`;
   - `Python pin is 3.11.6`;
   - `pin: true`;
   - "passcode is printed on the badge";
   - the `pytest --cov-fail-under=90` rule through `say-once add`, with its scope kept;
   - the same line written to CLAUDE.md;
   - `eslint . --max-warnings=0`.
7. **No weakening.** Every red-team and review attack that held must still hold, including the
   B8 shape in all 10 free-text fields and the A1, B7 and C1 cases. Run the whole of
   `tests/test_secrets_redteam.py` unchanged.

Gates: the same as before, plus the merged tree with current main and with `fix/secrets-store`.
- Commit as `fix(secrets)`.
- Append a `## Fix round` section to the audit.
- Report the new false-positive rate on the repo's own files, and the catch rate on random 12- and
  16-character passwords.
