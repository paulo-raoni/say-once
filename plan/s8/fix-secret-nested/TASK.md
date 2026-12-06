# S8 fix lane "fix-secret-nested": an assignment hidden behind another name

Read this file first. It is the only source of truth for this lane. If it disagrees with the repo's
CLAUDE.md, name the conflict in your audit, skip that part and report it as blocked.

Planner: Opus 5.5 (claude-opus-5-5), on main at f8e4c37.

## Source

- `plan/s8/fix-secret-tail/critique.md` finding 8.
- `plan/hardening.md`, rows "S8 fix-secret-tail critique" and "S8 fix-secret-tail executor".

On main, a whole secret reaches storage when its assignment follows another `name:` or `name=`:
- `config: DB_PASSWORD=Zk81mq7Ttr` and `env:DB_PASSWORD=...` come out unchanged;
- `curl https://x.io/api?access_token=Zk81mq7Ttr` is unchanged, because `https:` is taken as the
  name and its value runs over `access_token=...`.

The cause: `_ASSIGN` matches the first name, keeps the value because the name is not secret, and
never revisits the real assignment. Separately, the prose pass stops at a backslash, so
`the password is monkey53\dragon93` keeps `\dragon93`.

A secret reaching storage is a blocker (S7b).

## Setup

- **Branch and worktree:** branch `fix/s8-secret-nested`, in worktree `.worktrees/fix-secret-nested`,
  from main at f8e4c37. This file is copied to the worktree root.
- **Audit:** `plan/s8/fix-secret-nested/audit.md`, committed. Record the model in it.
- **Scratch:** `/tmp/claude-1000/s/210135349012/scratchpad/fix-secret-nested-exec/`. Never use
  `git stash`.
- **Owns:** `solution/lib/say_once/secrets.py` and a new
  `tests/test_s8_fix_secret_nested.py`.

## What to build

1. **Tests first,** each failing on main:
   - `config: DB_PASSWORD=<v>`, `env:DB_PASSWORD=<v>` and `settings = API_KEY=<v>`;
   - a URL query with `access_token=<v>`, `api_key=<v>`, `token=<v>` or `password=<v>`, first and
     not first in the query;
   - `https://host/path?client_secret=<v>&x=1`;
   - a YAML line nested under another key (`  db: password=<v>`);
   - the backslash prose case.

   Generate the values at run time.
2. **The fix.** When `_ASSIGN` keeps a value (a non-secret name), it scans that kept value again for
   a nested assignment, so the real assignment is judged on its own name. Choose the mechanism and
   justify it in the audit. It must keep the glued-tail marking of PR #57 working; read that design
   in `plan/s8/fix-secret-tail/audit.md` first. The prose pass also takes a backslash-glued tail,
   by the same rule as PR #57's tail.
3. **No new false positives.** Each of these must be kept exactly as main keeps it:
   - URLs with non-secret query keys (`?page=2&sort=asc`, `?state=xyz`, `?redirect_uri=...`);
   - `--flag=value`, `NODE_ENV=production`, `config: debug=true`;
   - Windows-style paths in prose (`C:\Users\x`);
   - every case in `test_secrets_falsepos`.
4. **Compare main and the branch** over the PR #57 review's corpora (rebuild what you can), plus at
   least 100 realistic rule texts with URLs and configs. List every output that differs; the only
   allowed difference is more scrubbing.
5. **Mutation.** Write a prediction first, then neuter the re-scan, run the tests, revert, and show
   the tree is clean.

## Gates

- **Tests and checks:**
  - `python3 -B -m unittest discover -s tests` green, under 60 s;
  - the same run with `SAY_ONCE_TEST_NO_GIT=1`;
  - `tests/run-py39`;
  - `claude plugin validate solution`;
  - `./check` all PASS.
- **Protected suites:** test_guard, test_secrets_redteam, test_s8_redteam, test_secrets_falsepos,
  test_s8_fix_secret_vars and test_s8_fix_secret_tail stay unchanged and green.
  `git diff f8e4c37 -- tests/` shows only the new file.
- **Secrets:** search the diff for secrets.
- **Commits:** Conventional Commits, with no attribution lines. Leave a clean tree and no process
  running.

---

## Revision 1 (author, after `plan/s8/fix-secret-nested/critique.md`; this section wins over anything above it)

Read the critique in full at `/home/raoni/projects/say-once/plan/s8/fix-secret-nested/critique.md`
(main checkout, read-only). Every finding's "Change wanted" applies:
- the corrected fail-first list (1);
- a linear re-scan with the timing gate (2);
- the mechanism of finding 3;
- the exact comparison rule of finding 4;
- the further leaks as must-change tests (6);
- the escape-stop known limit, pinned (7);
- the stale comment noted (8).

**Author decision on finding 5:** the new over-scrubbing is accepted, because it is the same rule
main applies at top level. Pin each listed case in a test dated 2026-12-06 with this note:
- `?token_type=bearer`, `?session_id=...`, `?key=...`;
- `config: token_ttl=3600` and the other config examples;
- the keyword before a Windows path.

Record all of them in the audit as accepted over-scrubbing. The must-stay list in finding 5 stays
exactly as on main.

---

## Revision 2: the fix round (author, after the landing review in the audit; this section wins)

Read the landing review appended to your audit.

1. **Finding 1 (high, a regression).** A nested secret value is scrubbed to the end of the outer
   value, up to the next whitespace or closing quote, as main's prose pass did. It does not stop
   at the next `&`, `;`, `,` or `|` key. Every one of the reviewer's seven cases must give at least
   main's scrubbing. Add them as tests and watch them fail first. A general rule to hold: for every
   input, each character that main replaced stays replaced. Add a property test over your 34,630
   corpus plus the reviewer's shapes that checks this character by character (allowing for the
   length change from `[secret]`).
2. **Finding 2:** the nested pass must not hide text from the later flag or quoted passes. Use the
   PR #57 way: mark, then let the later passes see the original, or scrub nested values last. Add
   both reviewer cases as tests.
3. **Finding 3 (quadratic).** Bound the work, so that each character of an outer value is re-read
   at most a constant number of times. For example, scan the outer value once, left to right, and
   never restart from a kept nested match's value start. Add `"x:" + "token:in:" * N` and
   `password:at:` chains to the linear-time test at 50 KB, 100 KB and 200 KB, and fix the
   docstring.
4. **Finding 4:** write the audit's URL-credential example with `(at)`. `./check` must be all PASS
   on the merge with origin/main.
5. **Finding 5 (author decision):** the extra over-scrubbing is accepted on the same ground as
   Revision 1, as the same top-level rule. Pin each case with the date.
6. **Finding 6:** record each as a known limit for another lane.

Write a prediction first, then make a mutation on the finding-1 change, revert it, and run all the
gates on the merge with origin/main. Commit. This is the one fix round.
