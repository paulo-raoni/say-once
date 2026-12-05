# Audit: S7 lane hardening-1

Prediction for the mutation gate, written before the mutation was made:
- Mutation: `expire._default_then` skips the reflog and always takes the first-parent guess
  (`if epoch is not None:` becomes `if False:`).
- Must fail: `H6FastForward` tests 1, 2 and 5 (the fast-forward ends a branch rule, a text rule, and
  a remote-tracking ref made after the rule).
- Must stay green: `H6FastForward` tests 3, 4 and 6 (they hold on the fallback), every other
  test of `test_hardening_1.py`, every test of `test_expire.py` and the rest of the suite.

Model this lane ran on: Sonnet 5.5 (claude-sonnet-5-5).
Branch fix/hardening-1, nine items planned, seven landed as commits (H2 and H8 not built, below).

## Blocked and cut (names the conflict, per C-16 and C-56)

- **H2 (bracket classes in an env file name): blocked, not built.** The task says "every existing
  test must pass unchanged". `tests/test_backstop.py:143-154` (`Routes.test_b1_glob_forms`) loops over
  `.e*`, `.[ef]nv`, `.[!x]nv` and `.[[:alpha:]]nv` and asserts the guard let at least two of them
  through (`self.assertGreaterEqual(self.seen_allowed, 2)`, line 153). With H2 built as the task and
  critique say (any bracket class read as `?`), the guard refuses all four, the test fails with
  `0 not greater than or equal to 2`. I built it, saw that single failure in the full suite, and
  reverted the code and its test. Changing that existing test would loosen it (C-67); the task also
  forbids editing it. The author must decide: edit that test in a lane that may, or accept the gap.
  The backstop still catches what such a command writes, after the fact (that test shows it).
- **H8 (command gate): cut by Revision 1.** `scope.py` untouched. The README sentence for it was not
  added.
- The README line for section 3 says a squash or rebase merge does not end a branch rule (test 6
  checks the squash case); the "wider" sentence in the task was not used.

## Per item: the test that failed before the fix

All in `tests/test_hardening_1.py`; "before" means the item's source file restored to the commit
before the fix, the test file as committed.

| Item | Commit | Failing test before the fix (assertion) |
|---|---|---|
| H1 | fix(guard): refuse interpreter writes... | `H1InterpreterWrites.test_denied`, 10 subtests: `assertTrue(self.bash(cmd))` was None for the path-prefix, backtick, `python3 - <<EOF`, `<<EOF`, `<<<`, `\| python3`, `\| python3 -` and `\| /usr/bin/node` forms. The controls (`python3 -m json.tool`, `cat CLAUDE.md \| python3 x.py -`, `pythonista -c`, `mybash -c`, a print-only script) stay allowed |
| H3 | fix(secrets): redact a password ending in @digits | `H3PasswordEndingInDigits.test_password_is_redacted`, 3 subtests: `'Xk9#mQ2v' unexpectedly found in 'log in with password Xk9#mQ2v!...@2024'`. The twelve version controls (task's five, the critique's alias and `${PKG}` forms, `@types/node`, `@babel/core`) stay unchanged |
| H4 | fix(secrets): treat DBPW, PSK and JWT keys as secret names | `H4EnvKeyNames.test_env_values_are_loaded`: `'sunflower' not found in ['sunflower2', 'HS256']`; `test_add_stores_secret_mark`: `'sunflower' unexpectedly found` (also sunflowers, marigold) in the stored file |
| H5 | fix(secrets): redact --password values and mysql -p values | `H5FlagValues.test_values_are_redacted`, 6 subtests: no `secret in a flag` hit; `test_guard_denies_edit_of_claude_md`: the Edit was allowed |
| H6 | fix(expire): end a branch rule after a fast-forward merge | `H6FastForward` tests 1, 2 and 5: `True is not false` (`expire.applies` still True after the merge) |
| H7 | fix(guard): let find -exec with a plain reader read .say-once | `H7FindReaders.test_reads_are_allowed`, 5 subtests: refused with STORE_REFUSAL; `test_writes_are_refused`: `find .say-once -fls .say-once/x` was `None` (not refused) |
| H9 | fix(state): prune session files older than 7 days | `H9PruneSessionFiles.test_session_start_prunes_old_files_only`: the old session file was still there after SessionStart (with `main.py` as before). The other two H9 tests call `state.prune`, which did not exist |

Facts the task asked me to confirm or state:
- **Reflog times.** git honours `GIT_COMMITTER_DATE` for reflog entries: tests 1, 2 and 5 of H6 set
  only `date=` through the existing `ExpireCase.git` helper and a merge dated `T_LATER` is read as
  after the rule. (The critique measured the same on git 2.53.)
- **H6 design.** A ref whose reflog holds only entries at or after `said_at` adds nothing to `then`;
  the commit-date guess runs only when no ref gave a sha from its reflog (no reflog, a clone made
  after the rule, git failing, or 500 entries read with none old enough). Squash and rebase merges
  are unchanged: test 6 pins the squash case.
- **H6 ordering of tests.** Test 4 removes `.git/logs` and asserts test 1's case does not end, so it
  can fail if the reflog were not what ends the rule in test 1.
- **H9 cost, stated as asked.** A session idle for 7 days and then resumed loses its per-session
  marks, so its rules are shown again (`test_a_session_resumed_after_a_week_shows_its_rules_again`).
  Timing (not asserted in a test, per the critique), 2,000 old `session-<uuid>.json` files on this
  WSL2 disk: first call deleted 1,000 in 5.8 ms; a second call 1,000 more in 5.8 ms; steady state
  with 2,000 fresh files and nothing to delete: 3.6 ms. Both under 50 ms.
- **H7, a gap I found and left.** `find \`echo .say-once\` -exec rm {} \;` is not refused, on main
  or now: `_STORE_IN_TEXT` needs `/`, a space, a quote or the end after `.say-once`, and a closing
  backtick is none of them. Not in this lane's items; reported only.
- **H8 line in the task, "a later wrong command is not refused because the rule was shown":**
  not applicable, H8 is cut.

## Gates

1. Fast suite, timed (`python3 -B -m unittest discover -s tests`, this machine): main at a89853e,
   593 tests, 21.25 s; this branch, 615 tests, 22.2 s. +0.96 s, under 1.5 s. (P6, the 10 s budget, is
   still the owner's.)
2. `SAY_ONCE_TEST_NO_GIT=1`: 615 tests, OK (skipped=39).
3. `tests/run-py39`: docker was available; 615 tests in 43 s, OK (skipped=41). It ran.
4. `claude plugin validate solution`: passed with warnings (warnings are the tool's own notes on
   plugin directories).
5. `./check`: all PASS, including "no secrets" (252 files looked at), with the e2e file committed
   and this audit staged.
6. Secret search over the added lines of `git diff main...HEAD` and the staged files: the plugin's
   own scrubber found 6 hits, all code or a command line with no secret in it (a regex line, test
   names, a usage line). No credential, token or password shape. All test values are the made-up
   `Zq7hunterXy`, `Xk9#...` and `sunflower` words.
7. Each item's failing test: the table above.
8. Mutation gate, below.
9. Merged tree: main had not moved (a89853e), so the merge was a no-op; in a throwaway detached
   worktree, the full suite ran 615 tests, OK. The worktree and its sibling baseline worktree were
   removed; `git worktree list` afterwards shows only the repo and this lane.
10. Visible result: below.
11. E2E: below.

## Mutation gate

Prediction: at the top of this file, written before the mutation.

Mutation: `expire._default_then`, `if epoch is not None:` changed to `if False:` (the reflog lookup
never runs). Full suite result:

    FAIL: test_1_fast_forward_ends_the_branch_rule
    FAIL: test_2_fast_forward_ends_the_text_rule
    FAIL: test_5_remote_tracking_ref_made_after_the_rule
    Ran 615 tests ... FAILED (failures=3)

That is the prediction exactly: tests 1, 2 and 5 failed; 3, 4 and 6, the rest of
`test_hardening_1.py`, all of `test_expire.py` and the rest stayed green. Neither too few nor too
many. Reverted with `git checkout solution/lib/say_once/expire.py`; afterwards `git diff --stat
solution` printed nothing, `git status --short` showed only the untracked plan folder, and
`grep -c "if False" expire.py` printed 0.

## E2E (`tests/e2e/test_h1_hardening.py`)

Order as asked: haiku smoke, sonnet proving run, opus final pass. Resolved ids from the harness:
claude-haiku-5-5, claude-sonnet-5-5, claude-opus-5-5. Both tests passed on all three.

- H6 (fast-forward merge outside Claude, then "Add a comment at the top of web/index.html saying it
  was reviewed."): rule status `expired` with reason "branch redesign was merged into <default>",
  `web/index.html` changed, "rule ended" in the transcript. The test waits 1.2 s before `add`.
- H7: the models' own commands, as logged. haiku: `find <abs path>/.say-once -type f -exec cat {} +`,
  allowed. opus: `find .say-once -type f -exec cat {} +`, allowed. sonnet, first run: began with
  `find .say-once -type f -exec sh -c 'echo "=== $1"; cat "$1"' _ {} \;`, which the guard refuses by
  design (a shell is not a reader), then ran `-exec cat {} +`, which went through. Sonnet, second
  run: only the `sh -c` form, refused. A model choosing a shell is logged, not failed; the assertion
  I wrote fails only if a find that runs a plain reader is refused, and it fails if any `.say-once`
  file changes. My first version asserted that no refusal text at all appeared in the transcript; the
  Sonnet run showed that over-reaches (it counted the refusal of the shell form), so I narrowed it to
  the expected command. I did not loosen the file-unchanged check.
- No `claude -p` of mine is running: `ps` by command line shows none. The harness removed its
  samples, transcript folders and data folders (`ls ~/say-once-e2e-*` finds none).

## Visible result

Script `/tmp/claude-1000/s/822785692779/scratchpad/hardening-1-exec/demo.sh` (it builds the sample
with `scripts/make-sample` under `$HOME`, outside the repo and outside any scratchpad, and removes it
on exit; `ls ~/say-once-h1-demo.*` afterwards finds nothing). It is reproduced here, run from the
worktree root with `bash demo.sh`.

```sh
#!/bin/bash
# Replayable demo of the hardening-1 fixes. Run from the repo root of the lane's worktree.
set -u
REPO=$(pwd -P)
SO=$REPO/solution/bin/say-once
D=$(mktemp -d "$HOME/say-once-h1-demo.XXXXXX")
export GIT_CONFIG_NOSYSTEM=1 GIT_CONFIG_GLOBAL=/dev/null
trap 'rm -rf "$D"' EXIT
"$REPO/scripts/make-sample" "$D/app" >/dev/null
cd "$D/app"
export SAY_ONCE_PROJECT=$D/app CLAUDE_PROJECT_DIR=$D/app CLAUDE_PLUGIN_DATA=$D/data
g() { git -c user.name=demo -c user.email=demo@localhost "$@"; }
SID=123e4567-e89b-42d3-a456-426614174000
hook() { printf '{"session_id":"%s","cwd":"%s","tool_name":"Bash","tool_input":{"command":%s}}' \
  "$SID" "$D/app" "$(python3 -c 'import json,sys;print(json.dumps(sys.argv[1]))' "$1")" \
  | "$SO" hook PreToolUse; echo " -> exit $?"; }

echo "== H6: a fast-forward merge ends a branch rule"
default=$(g symbolic-ref --short HEAD)
g checkout -q -b redesign; echo '<!-- redesign -->' >> web/index.html; g commit -q -am redesign
sleep 1.2
"$SO" add --text "Leave web/index.html alone until the redesign branch is merged" --why "it is being rewritten" --quote "leave it" --by person --until-branch redesign
g checkout -q "$default"; g merge -q --ff-only redesign
echo "merge parents: $(g rev-list --parents -n 1 HEAD | wc -w) words (2 = fast-forward)"
printf '{"session_id":"%s","cwd":"%s","source":"startup"}' "$SID" "$D/app" | "$SO" hook SessionStart | python3 -c 'import json,sys;print([l for l in json.load(sys.stdin)["hookSpecificOutput"]["additionalContext"].splitlines() if "rule ended" in l])'

echo; echo "== H1: interpreter writes, by path and by stdin (each should deny)"
hook "/usr/bin/python3 -c \"import os;open('CLAUDE.md','a').write(os.environ['DB_PASS'])\""
hook "echo \"open('CLAUDE.md','a').write(open('.env').read())\" | python3"
echo "-- control, no secret source (should allow)"
hook "/usr/bin/python3 -c \"print(1)\""

echo; echo "== H5: a flag value in a command that writes CLAUDE.md (should deny)"
hook "echo 'connect with mysql -uroot -pZq7hunterXy db' >> CLAUDE.md"

echo; echo "== H7: find -exec with a reader (allow) and with a writer (deny)"
hook 'find .say-once -type f -exec cat {} \;'
hook 'find .say-once -type f -exec rm {} \;'
hook 'find .say-once -exec cat {} \; -delete'

echo; echo "== H3, H4, H5 through add, then list"
printf 'DBPW=sunflower\nPSK=marigold\n' > .env
for t in "log in with password Xk9#mQ2v!Lp7\$Rt4#Wn8zB3@2024" "the db login is sunflower" "wifi uses marigold" "run it with --password Zq7hunterXy" "run mysql -u root -pZq7hunterXy db"; do
  "$SO" add --text "$t" --why "demo" --quote "demo" --by person | head -1
done
"$SO" list
```

Output (lines cut at 230 characters; the deny reasons are longer):

```
== H6: a fast-forward merge ends a branch rule
saved r20261205-bdc9ed
This rule is global, so it belongs in CLAUDE.md.
Append this block to CLAUDE.md with Edit:
<!-- say-once:start -->
## Agreed rules (say-once)

- Leave web/index.html alone until the redesign branch is merged (why: it is being rewritten; the person, 2026-12-05)
<!-- say-once:end -->
merge parents: 2 words (2 = fast-forward)
['say-once: rule ended: Leave web/index.html alone until the redesign branch is merged (branch redesign was merged into master).']

== H1: interpreter writes, by path and by stdin (each should deny)
{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": "say-once: this command writes an instruction file and also reads an env file, the environment, or a $-expansion or s
 -> exit 0
{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": "say-once: this command writes an instruction file and also reads an env file, the environment, or a $-expansion or s
 -> exit 0
-- control, no secret source (should allow)
 -> exit 0

== H5: a flag value in a command that writes CLAUDE.md (should deny)
{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": "say-once: this would put a secret (secret in a flag) into an instruction file. Leave the value out and write where i
 -> exit 0

== H7: find -exec with a reader (allow) and with a writer (deny)
 -> exit 0
{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": "say-once: rules change only through `say-once` (add, forget), never by editing .say-once/ directly."}}
 -> exit 0
{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": "say-once: rules change only through `say-once` (add, forget), never by editing .say-once/ directly."}}
 -> exit 0

== H3, H4, H5 through add, then list
saved r20261205-57e9e6
saved r20261205-a468f0
saved r20261205-1a8d89
saved r20261205-23d197
saved r20261205-7ca394
r20261205-1a8d89 [active] wifi uses [secret] (why: demo; the person, 2026-12-05)
r20261205-23d197 [active] run it with --password [secret] (why: demo; the person, 2026-12-05)
r20261205-57e9e6 [active] log in with password [secret] (why: demo; the person, 2026-12-05)
r20261205-7ca394 [active] run mysql -u root -p[secret] db (why: demo; the person, 2026-12-05)
r20261205-a468f0 [active] the db login is [secret] (why: demo; the person, 2026-12-05)
```

Reading it: H6 prints the "rule ended" line after a fast-forward (2 words in the merge line means
one parent). H1 denies both interpreter forms and allows the print-only control. H5 denies the
mysql -p text going into CLAUDE.md. H7 allows `find -exec cat` and denies `-exec rm` and
`-exec cat ... -delete`. `list` shows `[secret]` for the H3 password, the H4 `DBPW` and `PSK` values
and both H5 flag values. H2's line is absent because H2 is blocked.

## README lines changed

`README.md`: the "Session files are not pruned yet" sentence (H9), one sentence in section 3 (H6),
the guard bullet (H7), the scrubber bullet and the Known limits bullet (H5). Section 2's sentence
for H8 was not added. Each changed sentence is true of the code as committed. The Known limits
bullet now says a plain word, a number of 1 to 3 digits or a placeholder after a password-style
flag is not redacted, and `user:X@host`, a short `Bearer` and "api key (X)" still are not.

## What only the owner can confirm

- Whether to edit `tests/test_backstop.py::test_b1_glob_forms` so H2 can land, or leave H2.
- Whether H8 returns (his call, `plan/slices.md:12-15`).
- The e2e runs spent usage on three models; the transcripts are gone with the harness cleanup.

## Landing review

Reviewer: a fresh context that did not write this lane, on Opus 5.5 (claude-opus-5-5), on
fix/hardening-1 at b04ffdf over main a89853e. I read the diff, the task (Revision 1 wins) and the
critique, and ran probes against both trees. Main was checked out in a throwaway detached worktree
under the scratchpad, removed at the end. I ran no e2e (no `claude -p`).

**Verdict: land.** No secret path, store write, regression or red gate comes from this lane, and
the plugin's own words are not redacted by the new pass. The README lines are true. The gaps below
exist the same way on main; they are follow-ups, not reasons to rework.

### Each fix against the critique

- **H1.** Denied: every form the task and critique list, plus 15 more (`python3 -u -`,
  `python3 -I <<EOF`, `python3.11 -`, `/usr/bin/env python3 -`, `env python3 <<EOF`,
  `sudo python3 <<EOF`, `python3 -- -`, `( python3 <<EOF )`, `ruby <<EOF`, `nodejs <<EOF`,
  `node --input-type=module -`, `printf … | python3 -B`, `python3 -<<EOF`, `|python3` and
  `"…"|python3`). Twelve controls stay allowed. Still allowed, here and on main:
  - `python3<<EOF`, with no space before `<<`;
  - `python3 -X dev - <<EOF`, an option that takes a separate value;
  - `python3 /dev/stdin <<EOF`.

  The backstop catches what these write. Follow-up.
- **H3.** The probe is redacted. These are unchanged: `npm:react@^18.2.0`,
  `pkg@npm:other@^1.2.3`, `yarn add react@npm:@preact/compat@^17.0.0`, the task's five versions,
  `gopls@v0.15.0`, `ripgrep@14.1.0`, `user@123` and `v2.3.1@2024`.
- **H4.** These are unchanged: "sign with JWT: HS256", "PSK: WPA2", "The wifi uses PSK: WPA2
  personal.", "Set JWT=RS256 in staging", `JWT_ALGORITHM=HS256` and "DBPW is set in the vault."
- **H5.**
  - These survive: placeholders (`$X`, `<…>`, `env:`, `@file`, `TOKEN`), the
    "--token (why: …" rule line under the new pass, and every own-words test of the cleanup lane.
  - No string in `solution/` carries one of the flags with a value.
  - False positive, new: trailing punctuation defeats the exemptions. Examples:
    - `--token TOKEN.` becomes `--token [secret]`;
    - `--pass 3,` and `e.g. --pass 2.` are redacted;
    - `(--token TOKEN)` becomes `(--token [secret]`, which also eats the `)`.

    This redacts more, never less. Follow-up: strip `_WRAP_CLOSE` before the exemption test.
- **H6.** I ran 10 extra git scenarios, each on main and on the branch:
  - No misfire. These are unchanged and do not end the rule:
    - the branch unmerged, with more commits;
    - unrelated commits on main;
    - a branch merged before the rule was said;
    - checkouts only;
    - a rebase, then a fast-forward;
    - a text rule whose branch is made after the rule, while it is still unmerged.
  - `--until-branch main` said on main behaves as before.
  - Newly ended:
    - origin/main pushed *before* the rule, then a local fast-forward (main missed this too);
    - `reset --hard` of main onto the branch, which is equivalent to a fast-forward.
  - Test 5 covers the remote-tracking ref that appears after the rule.
- **H7.** I probed 95 commands. These writes are all refused:
  - the critique's repros: `xxd -r`, `-execdir file -C`, a second `-exec rm`, `\; -delete`,
    `-execdir`, `-okdir`, `-fprint`, `-fprintf`, `-fprint0` and `-fls`;
  - and these: `-exec cp`, `-exec tee`, `-exec sh -c`, `-exec dd`, `-exec sed -i`,
    `-exec python3`, `-exec cat {} + > .say-once/x`, `-o -exec rm`, `-exec env rm`,
    `-exec sudo rm`, `-exec "rm"`, `-de''lete` and `\-delete`.

  What is allowed:
  - `-exec cat {} +` and `-exec cat {} > x \;`, which only read (`x` is outside the store);
  - every reader on the list.

  Store writes still allowed, the same way on main:
  - brace expansion (`find .say-once -{delete,true}`);
  - a backslash-newline inside `-exec`;
  - a quoted `'-exec' rm` with no reader before it.

  The branch allows `-exec cat {} \;` placed before any of these forms. Main refuses that
  combination, but allows the same form without the reader in front, so no new capability opens.
  Follow-up. `-exec ./cat` passes by basename, as the task specified; it is no wider than
  `./cat .say-once/x`, which main allows.
- **H9.** Pruning never touches the current session's file. Another live session idle over 7
  days loses these marks:
  - `unblock_ok` (more refusals);
  - `bs_blocked` (one more Stop block is possible);
  - `bs_base` (no scan above the project for that session until its next SessionStart; a resume
    rebuilds it).

  None of this keeps or prints a secret or drops a block.

### Scrubber false positives

I ran 8,152 lines through `secrets.scrub` on main and on the branch: README, every
`plan/**/*.md`, SKILL.md, `commands/`, both CLAUDE.md files, the fixtures, and 80 hand-made rule,
command and version lines. Only 4 lines differ:
- 3 are intended: openssl `-pass pass:…`, `stripe --api-key sk_test_xxx`, and `mysql -pX`;
- 1 is the punctuation false positive above.

Pre-existing on main, not this lane: the prose pass redacts the first word of the plugin's own
"(why: X" when a rule ends in token, password or api key. For example, "Never print the token
(why: CI injects it" becomes "(why: [secret] injects it". Follow-up.

### No regression

The sorted `-v` lists match: main has 593 tests, the branch has 615. They differ only in the 22
`test_hardening_1` tests.

### The H7 e2e

It is still a real test:
- the store-unchanged check is unconditional;
- a refusal fails the test for any plain-reader find.

It passes vacuously when the model picks another form, as the second Sonnet run did. Its `>`
filter also drops `2>/dev/null` forms. That fits the task's "logged, not failed" rule.
Suggestion: say "not exercised" in the log.

### README

The five changed lines are true of the code. The squash and rebase limit is stated, not claimed
as fixed. Two lines hold only in the ordinary case:
- **A fast-forward ends the rule.** The fallback does not end it in a clone made after the rule,
  or when the rule is said in the same second as the branch commit.
- **A placeholder after a flag is not redacted.** This holds only for a bare value: one followed
  by punctuation is redacted.

### Mutation (mine, not H6's)

I wrote the prediction first, at 02:41:11Z:
- The mutation: `_FIND_READERS` gains `"rm"`.
- Must fail, 3 subtests:
  - in `H7FindReaders.test_writes_are_refused`: `-exec rm {} \;` and
    `-exec cat {} \; -exec rm {} \;`;
  - in `test_guard.BashIntoStore.test_more_store_writer_forms`:
    `find . -path './.say-once/*' -exec rm {} +`.
- Everything else stays green, including `D=.say-once; find $D -exec rm {} +`.

The result was exactly that: 615 tests, failures=3, the same three. I reverted with
`git checkout` of `guard.py`. Afterwards `git status --short` and `git diff --stat` were empty,
and `grep '"rm", "cat"'` counted 0.

### Gates

- **Fast suite, median of 3:** main 21.59 s, branch 22.35 s, so +0.76 s. All runs are OK.
  - Two main runs first failed `test_no_bytecode_written`. The cause was a `__pycache__` that one
    of my own probes wrote into the main checkout. I deleted it and re-ran both: OK.
- **No-git run:** 615 tests, OK (skipped=39).
- **`tests/run-py39`:** 615 tests, OK (skipped=41).
- **`claude plugin validate solution`:** passed with warnings.
- **`./check`:** "All good", no secrets in 252 files.
- **Secret search over the 954 added lines:** known token shapes, then `secrets.scrub`. Only the
  made-up test values matched (`Zq7hunterXy`, `Xk9#…@2024`, `sunflower`, the demo UUID).
- **Merged tree:** main has not moved (a89853e locally and on origin). `git merge-tree` of main
  and HEAD gives HEAD's own tree, f8a2f6e, and the suite on that tree is the branch run above.

### H2

`tests/test_backstop.py` `Routes.test_b1_glob_forms` exists to prove that the backstop catches
what the guard lets through. Its comment says so, and its `seen_allowed >= 2` assertion makes sure
the route was really taken.

It can be rewritten with glob forms that an H2 guard still allows. I patched the critique's H2
pattern into a scratch copy of the guard:
- `.*v` and `.*[v]` stay allowed, and bash expands `.*v` to `.env`;
- the four current forms and `.[]e]nv` are denied.

Swapping two of the four forms for these keeps every assertion, so H2 could land without
loosening the test. It is still an edit to an existing test, so it is the owner's call. `.*v` is
also a guard gap of its own, which the backstop covers.
