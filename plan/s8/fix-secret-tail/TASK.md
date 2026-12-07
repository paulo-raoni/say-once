# S8 fix lane "fix-secret-tail": a value cut by a shell separator keeps its tail

Read this file first; it is the only source of truth for this lane. If it disagrees with the repo's
CLAUDE.md, name the conflict in your audit, skip that part and report it as blocked.

Planner: Opus 5.5 (claude-opus-5-5), on main at 7d726e6.

## Source

The landing review of PR #54, in `plan/s8/fix-secret-vars/audit.md` under "Re-review after the fix
round", finding 2, recorded in `plan/hardening.md` (row "S8 fix-secret-vars review"). On main, an
assignment's value stops at a shell separator, so everything after the separator is kept as plain
text:

- `PASSWORD=Tr0ub4|dor9x` becomes `[secret]|dor9x`.
- `PASSWORD=${A}${B}sun|rise77` becomes `[secret]|rise77`.
- The same happens with `&`, `<`, a backquote, `,` and `;`.

A piece of a secret that reaches storage counts as a blocker (S7b). This lane closes it.

## Setup

- **Branch and worktree:** branch `fix/s8-secret-tail`, in worktree `.worktrees/fix-secret-tail`,
  from main at 7d726e6. This file is copied to the worktree root.
- **Audit:** `plan/s8/fix-secret-tail/audit.md`, committed. Record the model in it.
- **Scratch:** `/tmp/claude-1000/s/210135349012/scratchpad/fix-secret-tail-exec/`. Never use
  `git stash`.
- **Owns:** `solution/lib/say_once/secrets.py` and a new `tests/test_s8_fix_secret_tail.py`.
  Another lane in flight owns written.py, enforce.py and scope.py.

## What to build

1. **Inventory.** Map every place where a value is cut at a separator: the `assign` value class,
   the prose pass, and any other pass. For each, list the separators it stops at.
2. **Tests first.** Write tests that fail on main. The value must be scrubbed whole when it runs
   straight into a separator with no space, for each separator in the inventory, in the assign,
   export, quoted and prose forms. Generate the values at run time.
3. **The fix.** Choose a rule and justify it in the audit. One candidate: when a separator is
   glued to a value on both sides, the scrub runs on to the next whitespace. The fix must not
   scrub real shell structure in saved rules. Each of these must be kept exactly as main keeps
   it:
   - `X=1 | grep y`, `A=b && make`, `FOO=bar; ls` (separators set off by spaces);
   - `NODE_ENV=production npm start`;
   - `--flag=value,other` where it is not a secret;
   - every case in `test_secrets_falsepos`.
4. **Compare main and the branch.** Run every corpus from the PR #54 review that you can rebuild,
   plus at least 100 realistic rule texts. Record every output that differs. The only allowed
   difference is more scrubbing of a glued tail.
5. **Mutation.** Write a prediction first, then neuter the new rule, run the tests, revert, and
   show the revert is clean.

## Gates

- **Tests and checks:**
  - `python3 -B -m unittest discover -s tests` green, under 60 s;
  - `SAY_ONCE_TEST_NO_GIT=1 python3 -B -m unittest discover -s tests` green;
  - `tests/run-py39` green;
  - `claude plugin validate solution` passes;
  - `./check` all PASS.
- **Unchanged and green:** test_guard, test_secrets_redteam, test_s8_redteam,
  test_secrets_falsepos and test_s8_fix_secret_vars.
- **Secrets:** search the diff; nothing may turn up.
- **Commits:** Conventional Commits, with no attribution lines. Leave a clean tree and no process
  running.

---

## Revision 1 (author, after `plan/s8/fix-secret-tail/critique.md`; this section wins over anything above it)

Read the critique in full at `/home/raoni/projects/say-once/plan/s8/fix-secret-tail/critique.md`
(main checkout, read-only). Every finding's "Change wanted" applies:

- **The separator set (finding 1).** It is the full set, and the flag and `-p` passes are in scope
  (findings 1 and 7).
- **Length (finding 2).** It is counted on the head plus the tail.
- **The rule (findings 3 and 4).** Build exactly the critique's finding 4 rule, in `assign` and in
  the flag and `-p` passes. Use a `search` loop or a lookahead, never swallowing a tail unscanned
  on the keep path.
- **Author decision on over-scrubbing.** The four "accepted over-scrubbing" cases in finding 4 are
  accepted. Pin each one in a test with today's date and this note, and record them in the audit.
  The three residual leaks are recorded as known limits.
- **The test forms (finding 5).**
  - These must fail on main: unquoted `NAME=`, `export NAME=`, `name: value`, `--name=value`,
    `--password value`, `mysql -pvalue`, and `${A}${B}value` with a glued separator.
  - These are keep-green: the quoted and prose forms, plus every case on the "must stay" list.
- **A new gate (finding 6).** `git diff 7d726e6 -- tests/` shows only the new file.
- **Out of scope (finding 8).** A secret glued after another name, as in
  `config: DB_PASSWORD=...`, is NOT this lane. Do not fix it here, and leave it out of the
  comparison. It is the author's next lane.

---

## Revision 2: the fix round (author, after the landing review in the audit; this section wins)

Read the landing review appended to your audit.

1. **Finding 1 (blocker, a regression).** The tail must never hide a secret from a later pass. In
   `DB_PASSWORD=Zk81mq7T;mysql -u root -phunter42 app`, `--token X;mysql ... -phunter42` and
   `DB_PASSWORD=X;password is hunter42`, the second secret must stay scrubbed, as on main.
   - **The recommended shape:** every other pass runs first, on the text as main sees it. Eating
     the glued tail is the last step, on the already-scrubbed text, and it eats only characters
     that are not themselves part of a later `[secret]`.
   - **Another shape is acceptable** if it meets this rule: a secret that main finds anywhere in the
     text is still found.
   - **Tests:** every reviewer case, with each separator (`;`, `&&`, `|`, `||`, `&`, `,`, backquote)
     and with `mysqldump` and `mariadb`. Each test must fail first.
2. **Finding 2, the head deviation (author decision).** Narrow it. A head takes no tail only when it
   is made entirely of the structural characters `$ [ ] ( ) { }`. Any other head, such as `#` or
   `%`, takes the tail, so `DB_PASSWORD=#&kd93JslQ` and `SECRET_KEY=%;Zx81kQpw` are scrubbed whole.
   Pin both, plus the `"sessions":[[` and `DB_PASSWORD=$<x>` shapes that motivated the deviation.
   Re-run your 33,375-string comparison: any new difference must again be more scrubbing.
3. **Findings 3 and 4:**
   - record the quoted-head tail as a known limit;
   - add the three extra over-scrubbing shapes to the audit;
   - finding 5 stays as recorded.
4. **Mutation:** write a prediction first, then mutate the new ordering and revert it. Run the gates
   again, and commit.

This is the one fix round.
