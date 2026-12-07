# Critique of the "fix-secret-vars" task (finding 10)

Critic: Opus 5.5 (claude-opus-5-5), a fresh context that did not write the task or the triage.
Read-only on main at fedb1d2. Repros run with `secrets.scrub` on main and on two scratch copies
of `secrets.py`: one with the triage's proposed fix, one with the task's mutation. All scratch
files are deleted.

## Verdict: accept with changes

The bug is real and the lane is narrow. But the triage's exemption pattern lets real passwords
that start with `$` through unscrubbed, the task's mutation prediction is wrong (neither named
attack fails), and one attack in the list already fails on main for a reason outside this
finding. Each needs a change to the task before an executor is briefed.

## Findings

1. **The claims hold on fedb1d2.** `X-Api-Key: $STAGING_API_KEY` -> `X-Api-Key: [secret]`;
   `X-Api-Key: ${STAGING_API_KEY}` -> `[secret]}`; `export WEBHOOK_SIGNING_SECRET=$FROM_VAULT` ->
   `[secret]`; also `the token is $GITHUB_TOKEN` -> `[secret]` (the prose pass). `_ASSIGN` is at
   `secrets.py:146-148`, `assign` at 715-727, `_FLAG_NOT_VALUE` at 187-190. SKILL.md tells Claude
   to save where a secret lives, so blanking a variable name is a bug. No existing test pins a
   `$NAME` reference as scrubbed (searched every secrets, red-team, CLI-scrub, hardening and
   blind test), so no test needs to change.

2. **The triage's pattern `^\$\{?[A-Za-z_][A-Za-z0-9_]*\}?$` leaks real passwords.** With it in
   `assign` and `prose`: `password: $Tr0ub4dor`, `pw=$hunter22` and `DB_PASSWORD=$Pa55word` come
   out unscrubbed, on main all three are `[secret]`. The entropy and password-token passes that
   run after (`secrets.py:763-776`) do not catch them. A password that starts with `$` is
   ordinary, so this weakens the guarantee that a secret value is scrubbed.
   **Change:** exempt only an environment-variable-shaped name: `^\$\{?[A-Z_][A-Z0-9_]*\}?$`
   (capitals, digits, underscore; braces balanced: both or neither), the same shape
   `_FLAG_NOT_VALUE` already treats as a placeholder (`[A-Z_]+$`). Record as a known limit, in the
   audit, that an all-capitals value such as `$PA55W0RD` is kept.

3. **The mutation prediction is wrong.** With the exemption widened to "any value starting with
   `$`", both named attacks stay green: a `.env` value starting with `$` is scrubbed first by the
   env pass (`_scrub_env`, `secrets.py:708`), and a high-entropy default in `${VAR:-...}` is
   scrubbed by the entropy pass. Measured: `DB_PASSWORD=$Qm7vT2xLp9Rk4w` with that value in env
   -> `[secret]`; `API_KEY=${API_KEY:-Hq4mZ8vR2tLx9pWk}` -> `[secret]}`, under the mutation as on
   main. The attack that fails under the mutation is a low-entropy, mixed-case `$` value not in
   `.env`. **Change:** prediction: "the `$Tr0ub4dor`-shaped attacks and the low-entropy default
   attack (finding 4) must fail; every red-team test and every other attack stays green".

4. **Missing attack cases.** Add, each must still be scrubbed (values generated at run time):
   - `password: $<mixed-case letters and digits>`, `pw=$<word><digits>`,
     `DB_PASSWORD=$<mixed case>`, in assign, prose (`the password is $...`) and quoted forms;
   - `API_KEY=${DB_PASS:-<low-entropy word plus digits>}`: a default the entropy pass misses;
   - `TOKEN=${TOKEN}<value>` and `X-Api-Key: $STAGING_API_KEY<value>` (a reference glued to a
     value);
   - `token=$(cat .token)` and `` token=`cat t` `` keep today's output (a command, not a name);
   - `https://u:${PASS}(at)host` stays as main gives it.
   And each must be kept: `$NAME`, `${NAME}`, `"$NAME"`, `'${NAME}'`, in assign (`=` and `:`),
   `export`, and prose (`the token is $GITHUB_TOKEN`).

5. **The "Bearer <value>" attack already fails on main for short values.** On fedb1d2,
   `Authorization: Bearer <16 random letters and digits>` -> `Authorization: [secret] <value>`
   and plain `Bearer <16 chars>` is kept whole: `assign` blanks the word "Bearer" and the value is
   caught only by the entropy pass, from 20 characters up. As written, the executor's attack test
   fails on main, and the only ways out are to widen the lane or to soften the test.
   **Change:** use a value of 24 characters or more in this lane's Bearer attack, and report the
   short-Bearer leak to the owner as a separate finding (a secret path change, not this lane's).
   Related and also out of scope: `Authorization: Bearer $TOKEN` -> `[secret] $TOKEN` on main and
   after the fix.

6. **A reference at the end of a sentence is still blanked.** With the triage's fix,
   `X-Api-Key: $STAGING_API_KEY.` and `password is ${DB_PASS}.` stay `[secret]`, because the value
   class takes the full stop. A saved rule is a sentence and often ends with one. The flag pass has
   the precedent (`secrets.py:756`, one closing mark after a placeholder). **Change:** allow one
   closing `.`, `,`, `;`, `:` or `)` after the reference, and add both cases to the must-keep list.

7. **`%NAME%` is beyond the finding.** The grader's evidence and the triage are about `$NAME` and
   `${NAME}` only; `pw: %DB_PASS%` is scrubbed today and nobody reported it. **Change:** drop
   `%NAME%` from the task.

8. **Value class change.** The triage extends `_ASSIGN`'s value so `${X}` is not cut at `}`. That
   alternative must match only the plain `\$\{[A-Z_][A-Z0-9_]*\}` form; anything with `:-`, `%`,
   `#` or `/` inside the braces keeps today's cut and stays scrubbed (`secret=${SECRET%%x}` ->
   `[secret]}` on main). **Change:** say so in the task, with a case.

9. **Disjointness holds.** The lane needs only `secrets.py`; nothing in `scope.py` or `enforce.py`
   is needed, and fix-noise needs nothing from `secrets.py`. **Change:** name the test file
   (`tests/test_s8_fix_secret_vars.py`) so the two lanes cannot pick the same name. The guard's
   `$VAR` refusals (`tests/test_guard.py:162-176`) come from guard's own expansion check and are
   unaffected, but name `test_guard`, `test_secrets_redteam`, `test_s8_redteam` and
   `test_secrets_falsepos` as the suites that must stay unchanged and green.

10. **No visible result is named (C-76).** **Change:** name one: in a scratch project,
    `say-once add` with the grader's text, then `say-once list`, shows
    `X-Api-Key: $STAGING_API_KEY` intact and `password: $<value>` as `[secret]`; the audit
    records the output.

11. **Nothing else is built beyond the finding** once finding 7 is applied.
