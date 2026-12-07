# S8 fix lane "fix-secret-vars": finding 10 of the second blind grading

Read this file first. It is the only source of truth for this lane. If it disagrees with the repo's
CLAUDE.md, name the conflict in your audit, skip that part and report it as blocked.

Planner: Opus 5.5 (claude-opus-5-5), on main at fedb1d2.

## Source

`/home/raoni/projects/say-once/plan/s8/grading-2-triage.md` section 10, plus the grader's
evidence (A10) in `plan/s8/blind-grading-2.md`.

The bug: a rule text such as `curl -H "X-Api-Key: $STAGING_API_KEY"` is stored with the variable
reference replaced by `[secret]`. A reference to a variable is not a secret value, and the rule
stops working as an instruction.

## Setup

- **Branch:** `fix/s8-secret-var-refs`, in worktree `.worktrees/fix-secret-vars`, from main at
  fedb1d2. This file is copied to the worktree root.
- **Audit:** `plan/s8/fix-secret-vars/audit.md`, committed, with the model recorded.
- **Scratch:** `/tmp/claude-1000/s/210135349012/scratchpad/fix-secret-vars-exec/`. Never use
  `git stash`.
- **Owns:** `solution/lib/say_once/secrets.py` and a new test file. Another lane owns scope.py and
  enforce.py.

## What to build

1. **A test from the repro that fails on main.**
2. **The fix:** keep a shell variable reference (`$NAME`, `${NAME}`, `%NAME%` if the scrubber
   handles it) as is, while every real value stays scrubbed. This is a secret guard: the change
   must be narrow.
3. **Attack tests:** each of these must still be scrubbed:
   - `X-Api-Key: sk_live_<random>`;
   - `$TOKEN=abcd1234...` (an assignment with a value);
   - `export API_KEY=<value>`;
   - `Bearer <value>`;
   - a `.env` value that happens to start with `$`;
   - `${VAR:-<real value>}` (a default holding a real value);
   - a URL with a password (`https://u:<value>(at)host`);
   - every existing red-team test unchanged.

   Generate fake values at run time, and make sure none looks like a real provider key.
4. **Mutation:** write a prediction first. Widen the exemption to "any word starting with `$`",
   and the `.env`-value or default-value attack must fail. Revert it and show the revert is clean.

## Gates

- **The usual gates:**
  - `python3 -B -m unittest discover -s tests` green, under 60 s;
  - the same with `SAY_ONCE_TEST_NO_GIT=1`;
  - `tests/run-py39`;
  - `claude plugin validate solution`;
  - `./check`, all PASS.
- **A secrets search over the diff:** nothing found.
- **Live:** none needed. The proof is the unit and attack tests.
- **Commits:** Conventional Commits, with no attribution lines. Leave a clean tree and no process
  running.

---

## Revision 1 (author, after `plan/s8/fix-secret-vars/critique.md`; this section wins over anything above it)

Read the critique in full at `/home/raoni/projects/say-once/plan/s8/fix-secret-vars/critique.md`
(on the main checkout, read-only). Every finding's "Change" applies.

- **The exemption (finding 2):** exempt only an environment-variable-shaped reference,
  `^\$\{?[A-Z_][A-Z0-9_]*\}?$`, with braces balanced: both or neither. One closing `.`, `,`, `;`, `:`
  or `)` may follow it (finding 6).
- **What else stays scrubbed:** anything with `:-`, `%`, `#` or `/` inside the braces keeps
  today's cut and stays scrubbed (finding 8).
- **Known limit:** an all-capitals value such as `$PA55W0RD` is kept. Record it in the audit.
- **Dropped:** `%NAME%` (finding 7).
- **Attacks:** the attacks to scrub and the cases to keep are listed in finding 4. The Bearer attack
  uses a value of 24 characters or more (finding 5).
- **The mutation prediction (finding 3):** under "any value starting with `$`", the `$Tr0ub4dor`-shaped
  attacks and the low-entropy default attack fail. Every red-team test and every other attack stays
  green.
- **Suites that stay unchanged and green:** `test_guard`, `test_secrets_redteam`, `test_s8_redteam`
  and `test_secrets_falsepos`.
- **Test file:** `tests/test_s8_fix_secret_vars.py`.
- **Visible result (finding 10):** `say-once add` with the grader's text, then `say-once list`, on a
  scratch project. Record the output in the audit.

### Part B: the short-Bearer leak (author decision; a secret that reaches storage is a blocker, as in S7b)

`Authorization: Bearer <16 random letters and digits>` keeps the value, and plain
`Bearer <16 chars>` is kept whole (critique, finding 5). Fix this in a **second, separate commit** in
this lane:

1. **What to scrub:** the token that follows `Bearer` (and `Basic`/`Token` if the same code path
   handles them) is scrubbed, whatever its entropy, when it is at least 8 characters of
   `[A-Za-z0-9._~+/=-]`. The word `Bearer` itself stays.
2. **What must not change:** `Bearer $TOKEN` keeps its reference under Part A's rule. Prose such as
   "use a bearer token from the vault" is unchanged.
3. **Test-first:** write the tests first and watch them fail on main.
4. **False positives:** add false-positive cases to `test_secrets_falsepos`'s style in your own
   file. Do not edit that suite.
5. **Mutation:** make one for Part B too.

---

## Revision 2: the fix round (author, after the landing review in the audit; this section wins)

Read the landing review appended to your audit.

1. **Finding 1 (high, a regression):** a value glued after a second reference or after a `}` passes
   unscrubbed, as in `PASSWORD=${A}${B}sunrise77` and `TOKEN=${T}ab}12xq`. Fix it at the new
   `_ASSIGN` alternative. The reviewer's suggestion is to drop `}` from that alternative's tail
   character class; any repair that brings every case of the reviewer's back to main's scrubbed
   output is fine. Add each of the reviewer's four cases, plus a three-reference form
   (`${A}${B}${C}value`), as tests. Watch them fail first.
2. **Finding 3:** correct the audit's wording of the "plain words" exemption so it matches the code.
   Record the reviewer's examples as a known limit.
3. **Finding 5** (prose with a digit after `Bearer` is now scrubbed) errs toward scrubbing, so it
   stays. Record it as a known limit.
4. **Finding 4** is not this lane's. Record it as a known limit.

Write a prediction first, then make one mutation on the repair, then revert it and show the tree is
clean. Run all the gates again, and commit. This is the one fix round.
