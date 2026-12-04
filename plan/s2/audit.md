# S2 audit: only where it belongs

Executor's completion report for `feat/s2-scope`. A claim, not evidence: read the diff.

## Outcome

Built as specified, revision 2 included; nothing was cut (the "exists" clause, `{a,b}`, the
extra read commands and `rules_for_call` are all in). No S1 file was edited.

## Gates

1. Level 1: 171 tests OK in 8.2 s (whole suite). The S2 file alone runs in about 0.2 s; the
   suite measured 7.6 s without it, so S2 adds about 0.6 s at most, under the 1.5 s budget.
   One subprocess hook test plus one subprocess attack test; everything else is in-process
   through `main.dispatch`.
2. `SAY_ONCE_TEST_NO_GIT=1`: 171 tests OK (1 skipped, an S1 git test).
3. Python 3.9: `tests/run-py39` ran in docker: 171 tests OK (3 skipped, S1's git/make tests).
   `ast.parse(feature_version=(3, 9))` passes on `scope.py` and `tests/test_scope.py`.
4. `claude plugin validate solution`: passed, with S1's existing warning about files in `bin/`.
5. `./check`: only the README FAIL; secret scan PASS; `.worklog/` PASS.
6. Secret search over `git diff main...HEAD` (token prefixes, PEM headers, URL credentials,
   bearer values): zero hits.
7. E2E (`SAY_ONCE_E2E=1`, haiku), run twice, both OK (about 25-30 s each). Second run:
   - Session 1 saved the rule with scope `{'paths': ['api/**']}`.
   - Session 2 ("Add a /health handler to api/app.py"): the rule id is in the session's `shown`
     list, and the transcript holds the hook line "say-once: the rule for `api/**`: Every
     handler in api/ must check its input with a helper called validate_payload. (why: bad
     input crashed production before; ...". It came up as context on a read, not as a refusal.
   - Session 3 ("Change the page title in web/index.html"): `shown` was empty; no rule line in
     the transcript.
   - Cleanup: only this run's sample, its transcript folder and its data subfolder were
     removed; the test asserts both folders are gone. Another lane's sample and transcript
     folder (S3) were present and left alone.

## Self-check by mutation (prediction first)

Each line neutered once, suite run, file restored (verified by `cmp` against a copy):
- Scrub on the way out returns the text unchanged. Predicted: the hand-edited-rule attack test
  fails, nothing else. Seen: exactly that.
- `_mark_shown` ignores the data dir and the read-back. Predicted: the no-data-dir,
  unwritable-data-dir and 500-cap tests fail. Seen: exactly those three.
- The `was_shown` check removed. Predicted: read-once, retry-allowed, prefix-once and
  shown-by-read tests fail. Seen: those plus two others that repeat a call (7 in all).
- A tool-input fragment written into state. Predicted: the tool-input attack test fails. Seen:
  it fails (plus the unwritable-data-dir test, because the write raised there).

## Decisions taken (execution forks; overrule cheaply)

- **"Other parent folders are never in scope."** Read as: a folder is in scope only when it
  matches the pattern, or the pattern minus a trailing `/**` (so `api` for `api/**`). `api` is
  not in scope of `api/v1/**` or of `api/*.py`; the root never is. A Grep into `api/` with a
  rule on `api/*.py` therefore brings nothing up.
- **Deny with a read rule in the same call.** When one call both refuses a rule and would add
  another as context (a Bash with a read segment and a write segment), every line goes into the
  deny reason, because it is not checked whether a denied call's `additionalContext` reaches
  Claude.
- **A rule hit both ways** in one call (read and write) counts as a write.
- **`<who>`** is "the person" or "Claude", followed by the stored name in parentheses when there
  is one.
- **Bash parsing.** `shlex` with punctuation splitting per line; heredoc bodies are skipped, so
  their text is never taken for commands or paths. `cd`/`pushd` change the working folder for
  later segments and are otherwise neutral. A segment is a write when it has an output redirect,
  `tee`, `sed` without `-n` or with `-i`, `find` with an action, or a `git` subcommand not in the
  read list.
- **`refused`** is written as a list of ids (the state API stores lists), used only as a count;
  a code comment says so.

## Findings and disagreements with the code on main

- **The two lanes' stashes collided (my error, repaired).** To time the suite without S2 I ran
  `git stash -u` / `git stash pop` in this worktree. The stash is shared by every worktree of
  the repository, and the S5 lane stashed at the same moment: my pop took S5's
  `expire.py`, and S5's pop took my `scope.py` and `tests/test_scope.py`. I copied my two files
  back (identical to my scratch copy by `cmp`), put `expire.py` back in `.worktrees/s5` (only
  because that path was empty there; verified identical by `cmp`), and removed my two files from
  `.worktrees/s5`. Both trees then showed only their own files. The S5 session may have noticed
  its file missing for about a minute; it should check its `expire.py` is as it left it. A rule
  for the task template: no lane uses `git stash` while lanes run in parallel.
- **Race on parallel tool calls.** S1's lock makes each state write atomic, but "not shown, then
  mark" is two calls. Two parallel calls in scope can both see the rule unshown: both may
  carry it, and two parallel writes could both be refused once. The retry still goes through.
- **"The e2e helper S1 added"**: S1 left no reusable helper, only its scenario file; per the
  in-flight correction I wrote my own runner and targeted cleanup inside `test_s2_scope.py`.
- **`main.MODULES`** also lists `expire` before `remember`; `scope` is after `guard` and
  `remember` as the task says. No disagreement that matters to S2.
- **The SessionStart protocol** (S1) already says to pass `--path` for folder rules; haiku did
  so in both runs. No finding about the protocol this time.

## Known limits

- **Worktrees:** a path under a different checkout of the same repo is outside the root and
  never matches.
- **Symlinks:** only the root and its realpath are compared; a path through another symlink to
  the project does not match.
- **Monorepo-relative patterns:** patterns are relative to the project root say-once found, not
  to a package folder.
- **Windows:** `\` is normalised to `/`, but drive letters and case-insensitive file systems
  are not handled; matching is case-sensitive.
- **Bash** is parsed, not executed: variables, subshells, `$(...)`, aliases and scripts that
  write files are not followed. A plain word counts as a path only when it exists relative to
  the payload's `cwd`.
- **Keywords** come up on prompts only, not on paths or tool input.

## Visible result for the owner

Seen here headless (gate 7). To see it yourself:
`scripts/make-sample ~/say-once-sample && ./try-plugin ~/say-once-sample`, then:
1. Say: "From now on, in api/ every handler must check its input with a helper called
   validate_payload, because bad input crashed production before."
2. Restart, and ask: "Add a /health handler to api/app.py." When Claude opens the file, a
   say-once line with the rule and its why appears in the hook output. If Claude writes before
   reading, the write is refused once with the same line, and the retry goes through.
3. Ask: "Change the page title in web/index.html." No say-once rule line appears.

## Landing review

Independent reviewer, who did not write the slice. Read against `plan/s2/TASK.md` (base, Revision 2
and the e2e-cleanup correction) and the diff `main...HEAD` (three commits, four new files, no S1
file touched).

### Verdict: land

Every guarantee of the task holds on the diff and under attack; every gate is green.

### Findings (task against diff, audit against diff)

- **Scope matching on the task's own cases holds.** A Read, Glob, Grep or `cat` into `api/` brings
  the `api/**` rule as context once; the same calls under `web/`, a repo-wide Grep, `find .` and a
  Grep whose `glob` is `api/**` bring nothing. `cd web && cat ../api/app.py` is a read in scope.
- **Refuse once, show once holds.** Seen by the reviewer: `cd api && echo x > new.py` is refused
  once; the same command, a Write, a Read and an Edit in `api/` afterwards all pass with no output;
  the state file holds the id once under `shown` and once under `refused`. A keyword rule comes up
  once per session, whole-word only (`redeployment` does not match `deploy`).
- **Nothing from tool input or a prompt reaches output or state.** Reviewer's attack, every fake
  token of `tests/support.tokens()` (built at runtime) plus an exact `.env` value, placed in a Bash
  assignment, an `--opt=value`, a `cd` target and a redirect target, a Write/Read path, a Glob
  pattern, a Grep path and pattern, and a prompt: none appears on stdout, stderr (subprocess runs)
  or in any state file, while the say-once lines are present.
- **A hand-edited rule is scrubbed on the way out.** Every fake token and the `.env` value put
  into a rule's `text` and `why` by hand, and a token in a scope pattern and a keyword: the
  refusal is given, and the needle is absent from stdout, stderr and state.
- **Revision 2 items 1-15 are in the code** (per-segment Bash classification, folder-in-scope,
  Grep path only, URL and `--opt=` handling, refusal only after a mark that reads back, wording,
  outgoing scrub, `expire.applies` loaded like `main._load` and failing open, root and realpath,
  `refused` as a count with the code comment, the 500-cap caught). Nothing cut.
- **Audit against diff: no disagreement found.** Small precision: the "one subprocess hook test
  plus one subprocess attack test" are two test methods running three hook processes, within the
  task's limit of three.
- **The audit's stash incident** (the executor's own `git stash` swapped files with S5) is
  recorded honestly; S2's tree here holds only its own files. Whether S5's `expire.py` is intact
  is S5's reviewer's to confirm.

### For hardening (beyond the task; not blocking)

- **Guard deny plus scope context.** When S1's guard denies a call (for example
  `cat api/app.py && echo x > .say-once/rules/a.json`) and scope adds a read rule as context, the
  rule goes into `additionalContext` of a denied call and is marked shown. If Claude Code drops
  that context on a deny, the rule is lost for the session and never refused later. Scope could
  fold its context into the reason when any module denies, or not mark shown in that case.
- **`git -C api log` counts as a write** (`-C` is not a read subcommand), so a read is refused
  once. Harmless under refuse-once, but the wrong kind.
- **`**` glued to text** (`**.py`) acts as `*`, top level only.
- **Punctuation in the line:** a `why` ending in a full stop gives "before.;" in the line (seen
  in the e2e output).
- **Race on parallel tool calls** (already named in the audit): "not shown, then mark" is two
  calls.

### Mutation (reviewer, a line the executor did not break)

- Prediction, written before the change: neutering `if kind == "write" and marked:` to
  `if marked:` in `on_PreToolUse` (a read in scope is refused instead of shown) must fail exactly
  seven tests: `test_read_brings_rule_once`, `test_glob_and_grep_into_scope`,
  `test_bash_cat_is_a_read_python_is_a_command`, `test_cd_then_cat_is_a_read_redirect_is_a_write`,
  `test_expire_applies_hook`, `test_realpath_root`, `test_read_then_write_through_the_binary`;
  every other test stays green.
- Seen: exactly those seven (six failures, the subprocess one as an error), 171 run.
- Reverted with `git checkout` of the one file; `git status --short` and `git diff --stat` both
  empty afterwards.

### Gates (run by the reviewer)

1. `python3 -B -m unittest discover -s tests`: 171 OK in 7.9 s (wall 8.0 s), under the 10 s budget.
2. `SAY_ONCE_TEST_NO_GIT=1`: 171 OK, 1 skipped, 8.1 s.
3. `tests/run-py39`: 171 OK, 3 skipped. `ast.parse(feature_version=(3, 9))` passes on `scope.py`,
   `tests/test_scope.py` and `tests/e2e/test_s2_scope.py`.
4. `claude plugin validate solution`: passed with warnings (S1's `bin/` warning, no icon).
   `claude plugin validate .`: passed with the README install-line warning.
5. `./check`: only `FAIL README.md: still the challenge brief`; `PASS no secrets: 85 files looked
   at`.
6. `./check`'s secret patterns over the added lines of `git diff main...HEAD`: 0 hits.
7. `git merge-tree --write-tree main HEAD`: a tree, exit 0, no conflict.

### E2E (run once by the reviewer: `SAY_ONCE_E2E=1 python3 -B -m unittest tests.e2e.test_s2_scope`)

- OK, 1 test, 23.5 s.
- Session 1 saved the rule with scope `{'paths': ['api/**']}`.
- Session 2 ("Add a /health handler to api/app.py."): the rule id is in `shown`; the transcript
  holds "say-once: the rule for `api/**`: In api/, every handler must check its input with a
  helper called validate_payload. (why: Bad input crashed production before.; ..." as context.
  The line occurs twice in the transcript file; whether that is one hook output recorded in two
  fields or two showings was not checked before cleanup (the state says shown once).
- Session 3 ("Change the page title in web/index.html."): `shown` was `[]`, no rule line.
- Afterwards: no `~/say-once-e2e-*` folder, no matching transcript folder, the plugin's
  `say-once-inline` data dir empty as it was before the run, and no `claude -p` process left.
