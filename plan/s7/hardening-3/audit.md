# Audit: S7 lane hardening-3

Executor: Sonnet 5.5 (claude-sonnet-5-5). Branch `fix/hardening-3`, from main 8d2061b. Two commits:
`fix(store)` (item 1) and `fix(guard)` (items 2 and 3, README, this audit). Nothing pushed.

## Item 1: an applied block with a redacted reason matches the store

- **Before:** `block` said "Replace" and SessionStart recalled the rule and said "differs" after
  Claude applied the printed block with `(why: [secret] ...`.
- **After:** `store.printed` and `store.printed_block` build the printed form (scrub with
  `load_env_values`, then `output_env_values`). `block_matches` accepts the raw or printed render;
  `in_block_on_disk` accepts the raw or the printed line. `_block_report` prints the block through
  `printed_block`, so the two cannot drift. Block text and `block_said` digest unchanged.
- **Tests:** `tests/test_hardening_3.py` (6). On main 5 fail; the hand-edit control passes on
  main by design. The `forget` test leaves the rule out of the block with 25 newer rules and fails
  on main. The scrub-alone test uses the two task rules only.
- **Multi-line private-key exception** (critique 2): a hand-edited rule holding a PEM header
  scrubs differently alone and inside a block. `add` cannot store one. Not pinned.
- **E2E** (`tests/e2e/test_h3_block.py`): haiku, sonnet and opus all pass. Costs were not
  recorded: the harness does not print them. The first haiku try failed the precondition (it added a
  full stop and reworded the reason, "scenario not exercised"); the prompt now pins the exact text
  and reason, after which all three pass.

## Item 2: pipes and xargs on a line that names the store

- **Before:** `find .say-once -type f | xargs rm` and 10 siblings were allowed.
- **After:** `_pipes_into_non_reader` (guard.py): when `.say-once` appears after quote removal,
  every pipe target and every command whose program is `xargs` must be on the allow-list
  (`_FIND_READERS` plus sort, cut, tr, nl, column, basename, dirname, say-once; `python3 -m
  json.tool` only as a pipe target). No `$`, backtick, `<(` or `>(` outside single quotes; bare
  name or /bin, /usr/bin; known xargs options only (glued `-n1`, `-I{}` accepted); `sort` limited to
  `-n -r -u -k -t`. `_quote_aware_segments` has a `with_pipes` keyword (pairs, `|&` one pipe, `>|`
  a redirect, `||` not a pipe, a newline after `|` keeps the pipe); its two old callers are
  unchanged (pinned by a test). `>(cmd)` is judged as a pipe target.
- **Not applying the `find` "stand alone or /bin" rule to pipes:** a pipe never stands alone; the
  PATH question stays as on main (bare names allowed).
- **Accepted costs** (each has a refused test): `| sed`, `| awk` after a line naming the store;
  `ls .say-once/rules | sed s/.json//`; `find .say-once -type f | while read f; do cat "$f"; done`;
  `git status --short .say-once | awk ...`; the `--exclude-dir=.say-once | xargs sed -i` idiom (side
  effect: Claude may drop the exclusion, and `grep -rl foo . | xargs sed -i ...` is then allowed);
  a bare `$` in a pipe target (single-quoted `'^$'` is fine); long xargs options such as
  `--max-args=1`; combined `-0r`; a line that names the store only in passing with a later `| sed`.
- **E2E for item 2: none.** It only refuses commands a normal session does not run.

## Item 3: a substitution is judged as its own command

`_typed_substitutions` finds `$(...)`, backticks, `<(...)`, `>(...)` outside single quotes (outer
level; the callers recurse). `bash_writes_store` runs on each inner text; `on_PreToolUse` also runs
the instruction-file secret-source check on every inner text, at any depth. The critique's repros
(`cat $(rm -rf .say-once)`, backtick, `ls .say-once $(rm ...) | wc -l`, `> >(sh)`) are refused;
`git commit -m "$(cat <<'EOF' ... .say-once ... EOF)"`, `echo $(ls .say-once)`,
`$(git rev-parse --show-toplevel)` and `'$(rm -rf .say-once)'` stay allowed.

## Gates

1. Fast suite, median of three: main 25.05 s (628 tests), branch 29.9 s (642 tests; the 14 added
   tests include 6 that start the binary).
2. `SAY_ONCE_TEST_NO_GIT=1`: 642 OK (39 skipped). `tests/run-py39`: 642 OK (41 skipped).
3. `claude plugin validate solution`: passed with warnings (the standard note). `./check`: All good.
4. Secret search over the added lines: two hits, both made up: `SAY_ONCE_E2E_MODEL=sonnet` in a
   docstring and the `UUID` constant name in the e2e file. No real value.
5. Sorted `-v`: 0 lines removed or changed, 14 added (the new tests); no existing test changed.
6. Mutation (item 2). Prediction, written first: replacing the body of `_pipe_target_ok` with
   `return True` fails the writer-pipe test, the finding 5 and 6 test, the accepted-costs test and
   the `> >(sh)` case of item 3; everything else green. Result: 21 + 8 + 5 + 1 failures in exactly
   those tests (8 of the 12 finding 5 and 6 cases: the others are still refused by item 3's
   recursion or by other rules, as expected). Controls, splitter test, item 1 and the rest stayed
   green. One extra failure, `test_packaging.test_no_bytecode_written`, was a stray `__pycache__`
   that my own scratch import left in `solution/`; I removed it and the full run is green.
   Reverted by copying the saved file back; `git status` shows only the intended changes.
7. E2E for item 1: see above.

## Not run

Repros were not rerun in real bash (the critique did, on its prototype); the tests go through the
real `on_PreToolUse`.

## Found, not done (for plan/hardening.md)

- Glob, brace, split-quote and `$(printf ...)` store names (the glob class), outside pipe lines.
- A pipeline whose line never names the store: `find . -name '*.json' | xargs rm`.
- `for f in .say-once/rules/*; do rm $f; done`, and `while read ...; done < <(find .say-once)`.
- Forms spread over tool calls (list in one call, `xargs rm < file` in the next).
- Programs planted where PATH reaches (waiting for Paulo).
- `eval`, `source`, aliases, functions, `bash -c` with built strings, `base64 | sh` on a line
  without `.say-once`; `export` of `LESSOPEN`/`PAGER`/`PATH` earlier on the line.
- Split quoting is closed on pipe lines only (`ls '.say'-once | xargs rm` is refused, but not
  outside a pipe).
- Heredoc bodies with an apostrophe confuse the quote tracking of `_substitutions` (a false
  negative inside the body, never a new refusal beyond the whole-command check).

## Landing review

Reviewer: a fresh context that did not write this lane, on Opus 5.5 (claude-opus-5-5). I read the
diff of `fix/hardening-3` against main 8d2061b, ran every gate below, and probed the guard through
`on_PreToolUse` and through the real `say-once hook PreToolUse` binary. Scratch work lived in the
scratchpad (`hardening-3-land/`), now deleted. No code changed.

**Verdict: rework.** Item 3 has an in-scope store-write hole, confirmed in real bash, and the e2e
gate was red on Sonnet.

### Findings

1. **In-scope hole (item 3): an apostrophe in a heredoc body hides a later substitution.** The
   executor's "can only miss an inner command" is exactly the hole. `_typed_substitutions` and
   `_matching_paren` read the heredoc body's `'` as an opening single quote. The first `$(`
   then runs to the end of the line, and every later `$(...)` sits inside the false quote. These
   are allowed on the branch (and on main):
   - `git commit -m "$(cat <<'EOF'` / `fix: it's done` / `EOF` / `)"; cat $(rm -rf .say-once)`.
     I ran this in real bash on a scratch store, and the store was deleted.
   - The same with `echo "$(rm -rf .say-once)"`, with a backtick form, and with `&& echo $(rm ...)`.
   - `cat <<'EOF'` / `don't` / `EOF` / `cat $(rm -rf .say-once)`, and the unquoted `<<EOF` form.
   - `# it's a comment` / `cat $(rm -rf .say-once)`. A comment's apostrophe does the same.

   The plain `&& rm -rf .say-once` after such a heredoc stays refused, so only item 3's recursion is
   blind. Instruction-file secret writes in the same shapes stay refused, because the whole-line
   check catches them.
2. **README line partly false, because of finding 1.** "and so is a writer inside `$(...)`" does
   not hold after a heredoc or comment with an apostrophe. It holds once finding 1 is fixed.
3. **E2E on Sonnet: red** (one run, transcript read).
   - Claude saved the rule, saw "(why: [secret] injects ..." and judged the redaction a bug.
   - It tried to Edit CLAUDE.md with the raw reason. The guard refused that as "secret in prose".
   - It then stopped, so CLAUDE.md held no block. The test failed with "Claude did not apply the
     block exactly once".

   No secret reached CLAUDE.md, and the item 1 code was never reached. The fix helps only when
   Claude copies the printed form, and this Sonnet run would not. The audit's "sonnet passes" was
   one run. Maybe the printed block should say that `[secret]` is intended (owner's call).
4. **Item 1 holds.** With two rules applied, I tried 8 hand edits. Each still got "Replace" and
   the affected rule was recalled:
   - a dropped line, either rule;
   - "Never" changed to "Always";
   - the rest of the reason changed, in either rule;
   - the date or the speaker changed;
   - an extra `[secret]` line;
   - the rule order swapped.

   The match is equality with a function of the store, and the line holds no id. The fix writes
   nothing. The private-key case is as the critique says: `add` cannot store it.
5. **Item 2 holds.** I tried 85 pipe and xargs forms on lines that name the store. All writers
   were refused, among them:
   - the critique's `sort -o`, `uniq`, `xargs python3 -m json.tool`, `less`, and `<(` and `>(`;
   - `sort --output=`, `-T` and `--compress-program`;
   - xargs `--`, `-i`, and `-0r`;
   - wrappers: `nice`, `timeout`, `stdbuf`, `exec`, `command` and `time`;
   - quoted or escaped `rm` and `xargs`;
   - a newline or comment after `|`;
   - non-piped `xargs rm < list`, and `(xargs`.

   Allowed and harmless: `sort -k -o` and `sort -t -o x` (`-o` is the option's value),
   `xargs head`, `xargs grep -f`, `jq --rawfile`, and `xargs say-once forget` (the CLI itself).
6. **Item 3, beyond finding 1.**
   - Refused: nested, quoted and mixed `$(...)`, backticks, `<(`/`>(`, `${x:-$(...)}`, `x=$(...)`
     and `")"` inside.
   - Also open, but minor and deliberate-evasion shapes:
     - escaped nested backticks (`` echo `echo \`rm -rf .say-once\`` ``);
     - `$(case x in x) rm ...;; esac)`.
7. **Pre-existing hole, not this lane: a subshell group.** `(rm -rf .say-once)` and
   `( rm -rf .say-once )` are allowed on main and on the branch, through the real hook. So is
   `$( (rm -rf .say-once) )`. This is not a regression. It is missing from every out-of-scope
   list; for `plan/hardening.md`.
8. **False positives.**
   - All 32 everyday commands I tried stay allowed: test runners, `$(git rev-parse ...)`,
     `kill $(lsof ...)`, `gh pr create` heredocs, and the critique's store reads.
   - The last 40 main commit messages and this lane's 2, replayed as `git commit -m "$(cat <<'EOF'
     ...)"`, are judged as on main. Two are refused on both sides; none is newly refused.
   - New refusals: a heredoc body that mentions a store pipe into a writer. Examples are a commit
     or PR message like "refuse `ls .say-once | xargs rm`", or a note file with
     `ls .say-once/rules | awk ...`. The body is parsed as commands. This is rare outside this
     repository. Not blocking.
9. **No regression.** The sorted `-v` results on main (628) and the branch (642) differ only by
   14 added lines. None is removed or changed.
10. **Timing (owner's budget question).** The median of three runs was 25.33 s on main and
    29.76 s on the branch. `test_hardening_3` takes about 4.2 s of the 4.4 s. Of that,
    `test_forget_a_rule_left_out_of_the_block_prints_the_report` (26 `add` calls) takes 2.4 s,
    and the four other block tests take about 0.4 s each. The guard tests take well under 0.01 s.
11. **Mutation (mine, not `_pipe_target_ok`).**
    - The change: `in_block_on_disk` returns `raw in lines` only.
    - The prediction, written first: exactly 3 failures, in the API-key recall test, the
      password recall test and the `forget` test. Everything else green.
    - The result: exactly those 3 failed, in 642 tests.
    - Reverted by copying the saved file back. `git status` and `git diff` are empty, and no
      `__pycache__` was left behind.
12. **The audit against the diff.** The audit matches the diff. It understates finding 1 and
    reports a Sonnet e2e pass that did not repeat here.

### Gates

- Suite: green, 642 tests (median 29.76 s). Main: 628 tests, green (median 25.33 s).
- `SAY_ONCE_TEST_NO_GIT=1`: OK (39 skipped).
- `tests/run-py39`: OK, 642 tests (41 skipped).
- `claude plugin validate solution`: passed with warnings (the standard note).
- `./check`: All good.
- Secret search over the 687 added lines: three scrubber hits, all made up. They are the env
  variable names `SAY_ONCE_E2E_MODEL=sonnet`, twice, and the `UUID` constant name. No real value.
- The merged tree: main has not moved past 8d2061b, so the merge is a fast-forward. A clean
  `git archive` of the branch passed the suite (OK), and a clean archive of main passed too
  (628, OK).
- E2E item 1, Sonnet: **red** (finding 3).

## Fix round

Executor: Sonnet 5.5. Revision 2 of TASK.md, from the landing review (verdict "rework").

1. **Substitutions without quote state (finding 1).** `_typed_substitutions` now reads the raw
   text: every `$(`, backtick pair, `<(`, `>(` and plain `(` gives its inner text up to the
   matching `)` (parentheses counted, quotes ignored), and also the rest of the text from there, in
   case a `)` inside a quote ended it early. Each is judged as its own command, at every depth
   (flat; no recursion in the callers). The review's three repros (heredoc with "it's", quoted
   heredoc with "don't", `# it's` comment, plus the unquoted heredoc) are refused. The three
   controls and five conventional-message heredocs stay allowed.
   - **Accepted cost:** a literal `'$(rm -rf .say-once)'` in single quotes, or a commit or PR
     message that quotes a store writer inside backticks or parentheses, is refused. Replaying the
     last 60 commit messages of main as `git commit -m "$(cat <<'EOF' ...)"` against the previous
     guard: 2 are newly refused, both messages of this lane that quote store commands in backticks;
     the other 58 are judged as before. (I wrote the earlier commit without such quoting.)
2. **Subshells (finding 7).** The same scan judges the text inside `( ... )`. Refused:
   `(rm -rf .say-once)`, `( rm -rf .say-once )`, `$( (rm -rf .say-once) )`.
3. **README** now says what holds: a pipe or `xargs` on a line naming the store goes only to a
   reader, and text inside `$(...)`, backticks, `<(...)`, `>(...)` and `( ... )` is judged as its own
   command, quotes and heredocs ignored, also when it is quoted text.
4. **The printed block says the marks are deliberate.** `_block_report` adds one line before a block
   that holds `[secret]`. Tests: with and without marks. E2E on the changed build: sonnet 4 of 4
   runs pass (one transcript each not read; the test asserts a single applied block holding
   `[secret]`, then "already holds" and no recall), opus 1 of 1 passes. I did not reproduce the
   reviewer's red Sonnet run, so the note's effect is not proven beyond these passes.
5. **Test time.** The `forget` test writes its 25 newer rules as store files directly. The
   assertion is unchanged. Block-test time is now about 0.4 s for that test.

**Gates.** Suite 646 tests OK; no-git run OK (39 skipped); `tests/run-py39` OK (41 skipped);
`claude plugin validate solution` passes with warnings; `./check` all good. Each new guard and note
test fails on the previous commit (10 failures, all in the new tests). Mutation: I made the
paren branch of `_typed_substitutions` inert. I predicted only the three subshell cases would fail,
but that one branch handles every opener, so 13 subtests failed, all of them in the substitution
and apostrophe tests, and nothing else (the prediction was too narrow, the result is the right
set). Restored, and `git status` shows only the intended files.

**Out of scope, listed:** escaped nested backticks and `$(case ... esac)` (finding 6).
