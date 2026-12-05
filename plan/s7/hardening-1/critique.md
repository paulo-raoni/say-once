Verdict: accept with changes

Critic: a fresh context that did not write TASK.md, on Opus 5.5 (claude-opus-5-5), on main at
a89853e. I read the code and the plan records read-only. I ran the risky claims on throwaway copies
under the scratchpad (`hardening-1-critic/`, now deleted). The copies were: `solution/`, a patched
`expire.py`, three small git repos, a fake store, and the existing suite run against the patched
expire. Nothing in the repo was edited except this file.

The pick is right and the item list is honest. Every bug the task names is real on main, and the
code claims hold, with small line drift. But four of the fixes, as written, would do harm:
- H7 opens a write path into the store (finding 5).
- H5 makes the plugin redact its own words (finding 4).
- H8 lets restricted commands through, and it changes an owner decision (finding 6).
- H6 still fails when a remote-tracking ref is younger than the rule (finding 3).

Each one has a small fix that keeps the item. Nothing needs a redesign.

## Findings

1. **The bugs are real, and the code claims are true, with small drift.**
   I reproduced the following on main through `guard.on_PreToolUse` and `secrets.scrub`:
   - **H1:** `/usr/bin/python3 -c "...open('CLAUDE.md','a').write(os.environ['DB_PASS'])"`, the
     backticked form and `python3 - <<'EOF'` are allowed. The plain `python3 -c` form is denied.
   - **H2:** `.[ef]nv`, `.[!x]nv` and `.[a-z]nv` are allowed. `.[e]nv` and `[.]env` are denied.
   - **H3:** `Xk9#mQ2v!Lp7$Rt4#Wn8zB3@2024` is not judged a password.
   - **H4:** `is_secret_name` is False for `DBPW`, `PSK`, `WIFI_PSK` and `JWT`.
   - **H5:** both probes scrub to themselves.
   - **H6:** in a repo with dates set, `_evaluate` returns `(False, '', {... 'tip': None})`, and
     the text condition returns `(False, '', {})`. This matches the task exactly.
   - **H7:** `find .say-once -type f -exec cat {} \;` is denied.

   Line drift:
   - The disarm is at `expire.py:230-231`, not 232-234. The "fresh" check is at `236-241`, not
     238-243. The text-condition branch is at `378-385`.
   - `build_output` starts at `main.py:122`, not 118.

   Every other file:line I checked matches: the guard, secrets, scope, state, remember, `main.py`
   (192-196) and the named README lines.
   Change: fix the line numbers.

2. **H1 misses the plainest stdin form, and "after any options" needs a precise regex.**
   - `echo "open('CLAUDE.md','a').write(open('.env').read())" | python3` is allowed on main. It
     stays allowed under the fix as written, because there is no `-` and no `<<`.
     `node <<< "...process.env.X"` is covered by `<<`.
   - The task says "after any options". `(?:\S+\s+)*?`, as `_ONE_LINER` uses today, takes any
     words, so `python3 x.py -` would count as a stdin script. A prototype matched every task case
     and none of the controls:

     ```
     (?:^|[\s;|&(`])(?:[^\s;|&()`]*/)?(?:python[0-9.]*|node|nodejs|perl|ruby|bash|sh|zsh|dash)
     (?:\s+(?:\S+\s+)*?-[A-Za-z]*[ce](?=$|\s|['"])|(?:\s+-\S+)*\s+(?:-(?=$|\s)|<<))
     ```

     The controls were `python3 -m json.tool`, `cat CLAUDE.md | python3 x.py -`, `pythonista -c`
     and `mybash -c`.

   Change:
   - Also accept a bare interpreter followed only by options, then the segment's end. That covers
     `| python3`.
   - Add the pipe case to the test.

   Refusing here still needs a secret source in the same command, so the extra noise is small.

3. **H6: the reflog fix is right, but the per-ref fallback brings the bug back when there is a
   remote.**

   Checks that passed:
   - git honours `GIT_COMMITTER_DATE` for reflog times. On git 2.53, a merge dated
     2026-06-01T10:00Z logged `main@{1780308000}`.
   - With `--date=unix`, `%gd` prints `main@{<epoch>}` and `origin/main@{<epoch>}`, so parse
     `@\{(\d+)\}$`.
   - A prototype of the fix (about 15 lines) ends both the `--until-branch` rule and the text
     condition in the task's repro.
   - The whole existing suite passed against the patched `expire.py`, apart from three failures
     that came from my partial copy and not from the patch: a missing CLAUDE.md, a missing
     `.claude-plugin`, and bytecode in the copied folder. So no `--no-ff` test moves.

   The failing case:
   - `default_branch` returns both `refs/heads/main` and `refs/remotes/origin/main`, and `then`
     is their union.
   - Repro: the rule is said, then the fast-forward merge, then
     `git remote add origin ...; git push origin main`.
   - The tracking ref's reflog starts after the rule was said. That ref falls back to
     first-parent, lands on the branch tip, and disarms the rule. Result:
     `(False, '', {... 'tip': None})`.
   - A judge who pushes a new repo for the first time after saving the rule hits this.

   The fix I checked: a ref whose reflog exists but holds no entry before `said_at` did not exist
   then, so it adds nothing to `then`. Fall back to first-parent only when no ref gave a reflog
   answer. This covers a clone made after the rule. That version ends the rule in both repros.

   Other points:
   - **Rules saved on main itself.** `--until-branch main` behaves as before: it disarms, then
     ends on the first new commit on main ("branch main was merged into main"). The reflog does
     not change that. On a plain branch, the stored tip, the disarm and arming all behave as
     before.
   - **Test 4 cannot fail.** "With the reflog removed, test 3's case still does not end" holds
     with the reflog and without it (C-27). Change: with `.git/logs` removed, assert that test 1's
     case does not end. That proves the fallback was taken.
   - **The e2e will fall back.** `scripts/make-sample` commits at the real time. If the branch
     commit and the CLI `add` follow in the same second, no entry is strictly before `said_at`,
     because `said_at` has second precision. The fallback then gives the old bug. Change: in the
     e2e and in the visible-result script, wait until the clock passes a second boundary before
     `add`, or date the sample's commits in the past. Keep "strictly before".
   - **The README sentence is too wide.** "Ends on any merge into the default branch, a
     fast-forward included" is false for squash and rebase merges, which the task itself lists as
     a "no". Change: "a merge commit or a fast-forward; not a squash or rebase merge".

4. **H5 as written redacts the plugin's own words, and placeholders.**
   I prototyped the flag pass exactly as specified and ran it over 45 realistic lines.
   - **The plugin's own words.** Both scope's `_body` and `remember`'s list put `(why: ...)`
     after the rule text. "Never call deploy with --token (why: CI injects it; ...)" became
     `--token [secret] CI injects it`. The `(why:` is gone. This is the same class as the
     cleanup audit's finding 1. `remember.say` passes `use_prose=False` exactly to avoid it.
   - **False positives on placeholders and references.** These were all redacted:
     - `--token TOKEN`, `--token YOUR_TOKEN` and `--password PASSWORD`;
     - `--pass 3`, `--token Bearer` and `ng build --secret Development`;
     - `-pass env:ENC_PASS` (openssl's env reference) and `az login --password @secrets.txt`.
   - **Already redacted on main.** `docker build --secret id=npmrc,src=.npmrc` is partly
     redacted today through `id=`, so it is not new.
   - **No plugin string is caught.** No string in the plugin's source carries one of these flags
     with a value. The only list of them is `failures._SECRET_FLAGS`, which is never printed.
   - **`(b)` is ambiguous.** "A segment that starts with `mysql`" would miss
     "Connect with mysql -uroot -pX db" in rule prose.

   Change:
   - Run the pass only when `use_prose` is on.
   - Take the value on the same line only: `[ \t]+`, not `\s+`.
   - Add to the exemptions:
     - a value starting with `(`;
     - a plain word in the sense of `_PLAIN_WORD`, any case;
     - an all-caps placeholder `^[A-Z_]+$`;
     - a 1-3 digit number;
     - `env:`, `file:`, `fd:` and `stdin`;
     - a leading `@`.
   - For `(b)`, let the client word stand after a word boundary or a backtick, with `-p` in the
     same shell segment.
   - Test the `(why:` line, the placeholders, and a backticked mysql in prose.
   - Keep "a plain lowercase word after `--password`" in the README's Known limits.

   With these exemptions, each probe the task names is still redacted.

5. **H7 as written opens a write path into the store.**
   - **`xxd` writes.** `xxd [infile [outfile]]` writes its outfile, and `xxd -r -p` writes
     arbitrary bytes. I ran
     `find .say-once -name r.json -exec xxd -r -p payload.hex .say-once/rules/evil.json \;` on a
     fake store, and it wrote `{"b":2}` into the store.
   - **`file` writes.** `find .say-once -name m -execdir file -C -m {} \;` wrote
     `.say-once/rules/m.mgc`.
   - **The splitter cuts the find.** `_SEGMENT_SPLIT` splits at the `;` of `\;` and inside `';'`.
     So `find .say-once -exec cat {} \; -delete` becomes `find .say-once -exec cat {} \` and
     ` -delete`. A per-segment reader check then allows both. The second `-exec rm` in
     `... \; -exec rm {} \;` escapes the same way. `_quote_aware_segments` keeps each of these
     commands whole.
   - **The other readers cannot write**, as far as I found: `cat`, `head`, `tail`, `wc`, the
     greps, `jq`, `ls`, `stat`, the `*sum`s, `od` and `hexdump`.
   - **No new read path to a secret.** `cat .env` is not refused today. A find whose output goes
     into CLAUDE.md still meets `_WRITE_INSTRUCTION` and the env-file check, because
     `bash_writes_store` returning False only lets the call fall through to them.
     `D=.say-once; find $D -exec cat` stays refused through `via_variable`.

   Change:
   - Drop `xxd` and `file` from the readers.
   - Judge the find on its quote-aware segment: every action in it must pass, and
     `-delete`/`-fprint*`/`-fls` anywhere in it refuses.
   - Refuse `-execdir` and `-okdir` always.
   - Add the two `xxd` commands and `-execdir file -C` to the denied tests.

6. **H8 lets restricted commands through, and it changes an owner decision.**
   - **It loosens the gate.** I prototyped the occurrence rules as written. These rules allowed
     the very command they restrict:
     - "npm publish requires approval from the release manager" (`npm publish`);
     - "Ask before terraform apply in prod";
     - "Only Paulo runs make deploy";
     - "Confirm with the person before git push origin main";
     - "Run npm publish --dry-run before a release; npm publish itself only from CI".

     Two rules make it loose: the "before a space and a lowercase word" end, and a negation list
     that cannot list every kind of restriction. The call runs before Claude reads the rule.
   - **It changes an owner decision.** `plan/slices.md:12-15` records: "A write or command in a
     rule's scope is refused once only if that rule has not been shown yet this session." H8
     makes an exception to that, so it is Paulo's call (O-05).

   Change:
   - Put one line in `plan/waiting-for-paulo.md`: let the exact command a rule recommends run
     with the rule shown, instead of being refused once? Cut H8 until he answers.
   - If he agrees, narrow the match. Every task test still gives its stated verdict under this
     version, and each example above is refused:
     - the segment must be strictly longer than the rule's `--command` prefix;
     - the occurrence must end at the text's end, a backtick, a quote or `,;:!?)`, or a `.`
       before a space or the end;
     - a positive word (`use`, `run`, `with`, `via`, `always`, `prefer`) must stand within the 4
       words before it;
     - the negation and ban checks stay.
   - Say that a later path or prefix "write" in the same call still wins (`scope.py:432,436`).

7. **H3: the fix is right, but measure the prefix by its characters.**
   - Exempting a token only when it is a whole version (`_VERSION.match(core)`) catches the
     probe.
   - It also newly flags these, which a rule's install line can hold:
     - npm aliases: `npm:react@^18.2.0` and `pkg@npm:other@^1.2.3`;
     - `name+tag@^1.2.3`, `node:20-alpine@^1.0` and `${PKG}@^1.2.3`.
   - The task's five versions, `@types/node@^20.11.0`, `@babel/core@^7.24.0` and
     `pnpm@^9.1.0+sha512...` are unchanged.

   Change: keep the version exemption when the part after the last `@` is a version and the part
   before it holds none of `[!#$%^&*~?]`. Add the alias forms as controls.

8. **H4: adding `jwt` and `psk` also redacts prose.**
   `is_secret_name` also drives `_ASSIGN` over all text. With the fix:
   - "sign with JWT: HS256" becomes `JWT: [secret]`;
   - "Set JWT=RS256 in staging" and "PSK: WPA2" are redacted too.

   These are algorithm names in ordinary rule text. `DBPW` and `adminpw` cause no such noise.
   `JWT_ALGORITHM`, `JWT_ISSUER` and `JWKS_URL` stay non-secret.

   Change: either apply the new names only in `_read_env_values`, through a small list used
   only for `.env` keys, or exempt `_HASH_ALGO` values for them. Add "sign with JWT: HS256" as a
   control. Neither choice redacts less than main.

9. **H2: also handle POSIX classes, and `]` first.**
   - The task's "replace any bracket class with `?`", written as `\[[^\]]*\]`, misses
     `.[[:alpha:]]nv` and `.[]e]nv`. Both are still allowed.
   - `\[[!^]?\]?(?:\[:[a-z]+:\]|[^\]])*\]` catches every case, keeps `[.]env`, and leaves
     `docs/[a-z]*.md` alone. Add both cases to the test.

10. **H9 is sound. One gate is fragile.**
    - The name regex, `lstat`, the 1,000 cap and the exclusions protect `usage.json` and
      `backstop.key`.
    - Sessions without an id share `session-unknown.json`, and "never the current session's"
      covers that file.
    - The "under 50 ms with 2,000 files" check deletes 1,000 files, and the time depends on the
      disk (WSL2 on /mnt/c is much slower). Change: record the time, and do not assert it in the
      unit test. Also time the steady state, with nothing to delete.

11. **The waiting list and the recorded decisions.**
    - **H8** changes the owner decision quoted in finding 6.
    - **Nothing on the waiting list is decided:**
      - H3 and H5 leave hashes (P1) alone;
      - H5's plain-word exemption keeps P3 a known limit;
      - P2 and P4 are not touched;
      - the `add` hint (P5) is not touched.
    - **P6 is not on Paulo's list.** The table calls P6 "Paulo's" (the fast suite at 21 s against
      a 10 s budget). It is not in `plan/waiting-for-paulo.md`. Change: add the line, or drop the
      claim.
    - **The other records agree:**
      - "Never squash, rebase or force-push" (`slices.md`) agrees with one commit per item.
      - The fix window, Tue 8 Dec 22:00 UTC, matches `slices.md:174-175`.

12. **Time: about 6 hours only with H8 out.**
    - **Items.** The task's own estimate is 6-7 hours: six S items, plus H5 and H6 at M, plus H8
      at M.
    - **Gates.** On top of that: e2e runs on three models, the mutation gate, the merged-tree
      run and the visible-result script. The changes above add about 30 minutes, mostly in H5
      and H7.
    - **Cut order:**
      1. H8, which waits for Paulo anyway (finding 6);
      2. H9;
      3. the haiku smoke and the Opus pass of the H7 e2e, keeping the Sonnet proving run.
    - **Never cut:** H1 to H7, their secret tests, the mutation gate, or H6's e2e on Sonnet and
      Opus.

Model: Opus 5.5 (claude-opus-5-5).
