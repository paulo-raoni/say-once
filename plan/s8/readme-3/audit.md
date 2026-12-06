# Audit: readme-3

Executor: Sonnet 5.5 (claude-sonnet-5-5). Branch `docs/s8-readme-3`. README.md only. Not pushed.

## Claim table (README sentence -> evidence)

| README change | Evidence |
|---|---|
| Data folder: `storewatch.json` is a file of its own, not session state | `store.py` `_FINGERPRINT` (line 702) and its path in the data dir (line 775) |
| Commands table: `add` lists `--said-by` | said-by audit; `solution/skills/say-once/SKILL.md` lines 26-27 |
| Known limits, `--by`: `--said-by` (80 printable characters, only with `--by person`), else git user | said-by audit, "What changed" and "Fix round" |
| Job 3: a text condition naming a tag ends the rule; phrasings and "next session start or commit" | git-tag audit, "Phrasings" and "Mechanism and limits"; `expire.py` `TEXT_TAG`; run in a scratch project: "say-once: rule ended: Do not touch web/ until v2.3.0 is tagged (tag v2.3.0 exists)." |
| Tag limits: local tags only; "and" read as "or"; stop words; other moving names; other product's version; quoted name not read; glued `# = non-ASCII` | git-tag audit: Mechanism, fix round, re-review findings 5-8 |
| Job 4: failed relative import gets the nudge | `failures.py` `_UNUSABLE` (`attempted relative import`, `no known parent package`); learn-import audit Part A; run in scratch: nudge for `python3 app/cli.py hello` |
| Limit: ImportError other than a relative import is not noticed; assertion text that quotes the words nudges | learn-import audit, landing review findings 2-3 |
| Part B cut: a rule's own exact command is refused once (unchanged lines in "A rule's own command" and in the limits) | `scope.py` line 378 still `len(words) <= len(want)`; learn-import audit, landing review finding 1 |
| Secrets: nested `config: DB_PASSWORD=`, `env:GITHUB_TOKEN=`, `?access_token=` are scrubbed (limit removed) | fix-secret-nested audit; run in scratch: all three became `[secret]` |
| Secrets, still kept: `redis://:v@h`, `sig=`, `NAME : value`, `\tiger99`, entropy-cut `.lowpart99`; per-value cap | fix-secret-nested audit "Known limits (pinned)" and re-review finding 1; run with `secrets.scrub`: `redis://`, `sig=` and `DB_PASSWORD : v` came out unchanged |
| Own-text limit: a `.env` value of 24 characters or fewer that is a phrase of the plugin's text is not redacted outside rule fields. The old sentence said "redacts that word in its refusals", which was backwards | `secrets.py` `output_env_values` and `_OWN_WORD_MAX = 24`; status-cmd landing review finding 6 |
| Status limits: no flag for a missing root or unreadable rule files; "Hooks ran" only means the variable is set; written rules not counted | status-cmd audit "Definitions" and landing review finding 4 |
| `/say-once:status` runs without asking, seen once in `claude -p` on Sonnet, mode not recorded | status-cmd landing review finding 7 (no permission denial); mode not stated there |
| "Not built" no longer lists status, git-tag end or a who other than the typist | said-by, git-tag, status-cmd audits |

## Run in a scratch project (git user "Typist")

- `say-once status`: 10 lines, "Hooks ran this session: not seen (SAY_ONCE_PROJECT is not set)", 0 rules.
- `say-once add ... --by person --said-by Marta` then `list`: `(why: stability; Marta, 2026-12-06)`.
- Tag rule, then `git tag v2.3.0`, then SessionStart: "rule ended: ... (tag v2.3.0 exists)"; `list --all` shows `[expired]`.
- Rule text with the three nested secrets: stored as `config: [secret] and env:[secret] and https://x.io/?access_token=[secret]`.
- PostToolUseFailure with the relative-import error: "`python3 app/cli.py hello` failed here. ... save the lesson: ...".

## Gates

- `./check`: All good (plugin valid, README 675 lines, no secrets).
- Relative links and in-page anchors: all resolve (script run, 0 bad).
- No code, no tests changed; the unit suite was not run (README only).
- Scratch folder removed.

## Not verified

- `/say-once:status` permission behaviour in Manual mode or an interactive session.
- The 40-minute aim and merge with origin/main: see below.

## Landing review

Reviewer: Opus 5.5 (claude-opus-5-5), a fresh context that did not write the lane. Read the README
diff against main (d010a19) and checked each changed sentence against main's code, with scratch
runs of `expire._evaluate` on a throwaway repository with tags and of `secrets.scrub` and
`secrets.output_env_values`. The audit was read as a claim only.

1. **Fix: the own-text sentence understates the leak.** README says a short `.env` value "equal to a
   word of the plugin's own text" is not redacted outside rule fields. `output_env_values` drops any
   value of 24 characters or fewer that is a substring of the joined own text, not only a whole
   word: with `remember` loaded, `ule fi` and `ing sav` were dropped, `Qz81vX` was kept. Say "any
   piece of the plugin's own text, even part of a word or phrase", which also matches the task's
   wording ("a phrase").
2. **Fix: the `DB_PASSWORD : value` example is wrong as written.** At top level it is scrubbed
   (`DB_PASSWORD : Zk81mqTr0ub4x` -> `DB_PASSWORD : [secret]`). Only behind another name is it
   kept: `cfg: DB_PASSWORD : v`, `cfg: DB_PASSWORD = v` and `cfg: DB_PASSWORD =v` all came out
   unchanged. The example needs the prefix (`config: DB_PASSWORD : value`).
3. **Fix: the "still kept" list misses two pinned nested leaks.** `tests/test_s8_fix_secret_nested.py`
   `FixRoundKnownLimits` pins a quoted nested name (`cfg: "DB_PASSWORD"=v`) and a nested secret inside
   a JSON-escaped string (`{"a": "{\"DB_PASSWORD\": \"v\"}"}`); both came out unchanged with the full
   scrub (entropy and prose on). A list that names what is still kept should name these.
4. **Checked, no change: the per-value cap.** It exists and bites: `x:` + `pin:in:` x 100 +
   `DB_PASSWORD=<v>` keeps the value with entropy and prose off (10 repeats scrub it). With the full
   scrub the prose pass still catches it at 100, 1000 and 5000 repeats. "Left to the earlier passes"
   matches the code comment.
5. **Checked, no change: `.lowpart99`.** `config: DB_PASSWORD=<24 high-entropy chars>.lowpart99`
   gives `config: [secret].lowpart99`, as the README says. The same happens with a 13-character
   front, so the `<24 ...>` is an example, not a threshold; harmless. `\tiger99` is kept as a tail
   (also at top level), `redis://:<v>@host` and `sig=` are kept: true.
6. **Minor, optional: git-tag phrasings and stop words are listed in part.** `TEXT_TAG` also takes
   "X gets tagged" and "tag X is created / is pushed / gets created"; `TAG_STOP_WORDS` also holds
   "branch", "this", "that". The README's lists are not false, only incomplete. Every listed
   behaviour was reproduced: the three phrasings, the version-only "released/shipped/ships",
   v-less/v-prefixed twin, "or" and "and", stop word, `canary`/`beta`/`main` ending a rule,
   `Django 5.0 is released` ending on tag `5.0`, backticks and quotes not read, `#`/`=`/`é` glued
   before a name looking up what follows, a rule with no `until` read from its text.
7. **Minor: a branch limit is glued to the end of the git-tag bullet.** "A branch rule is not ended by
   a squash or rebase merge alone..." now closes the tag-limits bullet; it reads as a tag limit. Move
   it to its own line or back next to the branch line.
8. **Checked, no change:** `--said-by` row and limit (`remember.py` lines 192-223, 277-279: only with
   `--by person`, stripped, printable, at most 80, else git `user.name`); relative-import nudge
   (`failures.py` `_UNUSABLE` matches both phrases, nudge once per session in `_nudge`); status
   limits (`cmd_status`: no root-exists check, `store.list` counts only what it read, "yes" only from
   `SAY_ONCE_PROJECT`, written rules not counted); `/say-once:status` line (`commands/status.md`
   pre-approves `say-once status *` as `rules.md` does; the live run is status-cmd landing review
   finding 7, `-p`, Sonnet, mode not stated, and the README says so); `storewatch.json` nit;
   "Not built" trimmed truly.
9. **Scope:** the diff against main touches only README.md and this audit; every README hunk maps to a
   task item. `./check`: All good. Relative links and in-page anchors: 0 bad.
10. **For the owner, not blocking:** the branch brings main in by a merge commit (da7024d), as the
    task ordered ("merge origin/main in (never rebase)"). The standing contract says a one-writer
    branch is rebased; the audit did not name the conflict. Main is unchanged since, so it costs
    nothing here.

**Verdict: fix.** Findings 1-3 are untrue or incomplete statements in the secrets limits, the part a
reader relies on most; each is a one-line README edit. 6 and 7 are optional in the same round.
Everything else is true against the code.

## Fix round

Executor: Sonnet 5.5 (claude-sonnet-5-5). README wording only, Revision 1.
1. Own-text sentence: now "a `.env` value of 24 characters or fewer that appears anywhere in the
   plugin's own text, even as part of a word or phrase" (`output_env_values`: substring test).
2. The kept case is written behind another name: `config: DB_PASSWORD : value`. Re-run with
   `secrets.scrub`: `cfg: DB_PASSWORD : Zk81mqTr0` comes out unchanged.
3. "Still kept" gains the quoted nested name (`config: "DB_PASSWORD"=value`) and the nested secret in a
   JSON-escaped string; both re-run with `secrets.scrub` and checked against the output.
4. Tag lists completed against `expire.TEXT_TAG` and `TAG_STOP_WORDS`: "gets tagged", "tag X is/gets
   created/pushed"; stop words add "branch", "this", "that".
5. The squash/rebase branch sentence is its own limit bullet, no longer closing the tag bullet.
Finding 10: the merge stands, as the task says; the standing contract's rebase rule conflicts with the
task's "never rebase" order, named here.
`./check`: see the commit; relative links unchanged.

## Re-review after the fix round

Reviewer: Opus 5.5 (claude-opus-5-5), the same landing reviewer. Read the diff 707dc99..a73d5cd and
re-ran the new claims against the code in a scratch repository.

1. **Own-text sentence: true.** "Appears anywhere in the plugin's own text, even as part of a word or
   phrase", 24 characters or fewer, matches `output_env_values` (substring of `own_text()`), as
   shown in the landing review with `ule fi` and `ing sav`.
2. **`config: DB_PASSWORD : value`: true.** Comes out unchanged with the full scrub.
3. **Two added kept cases: true.** `config: "DB_PASSWORD"=<v>` and `{"a": "{\"DB_PASSWORD\": \"<v>\"}"}`
   both come out unchanged with the full scrub.
4. **Tag lists: true.** "v2.3.0 gets tagged" and "tag v2.3.0 is/gets created/pushed" each end the
   rule against a real tag; the stop-word list now equals `TAG_STOP_WORDS`, and "this is tagged"
   does not end a rule even with a tag named `this`.
5. **Branch squash sentence: fixed.** It is its own limit bullet again.
6. **Scope:** only README.md (the three hunks above) and the audit moved. `./check`: All good.
   Links were not touched by the fix round.
7. **Nits, not blocking:** one README line in the tag-limits bullet runs past the usual wrap width;
   the fix-round audit says "`./check`: see the commit" instead of stating the result.
8. **Finding 10** is closed by the owner's recorded rule for this project (Revision 1): the merge stands.

**Verdict: land.**
