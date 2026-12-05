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
     guard: 2 were newly refused (corrected in Fix round 2: one is this lane's a038925, the other is main's
     05c0e4d, which quotes `rm -rf $(echo .say-once)`);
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

## Landing review, fix round

Reviewer: the same reviewer as above, on Opus 5.5 (claude-opus-5-5), on f50f6fe and f6f07ee. I
read the diff from ef6e6ad and probed `on_PreToolUse` on three trees side by side: main 8d2061b,
the reviewed ef6e6ad, and the branch. Scratch work lived in the scratchpad (`hardening-3-land2/`),
now deleted. No code changed.

**Verdict: rework.** The pipe rule (item 2) has an in-scope hole of the same kind as the last
round's finding 1. The new raw-text scan refuses everyday store reads that main allowed. It also
costs time that grows with the square of the command's length, on every Bash command.

### Findings

1. **In-scope hole, item 2: an apostrophe before a pipeline turns off the pipe rule.**
   - The cause: the fix moved substitutions to the raw text, but `_quote_aware_segments` still
     reads quote state. A `'` in a heredoc body or a comment opens a "quote" that swallows the
     rest of the line, so no pipe target and no `xargs` is judged.
   - Allowed on the branch (and on main and ef6e6ad):
     - `cat <<'EOF'` / `it's` / `EOF` / `find .say-once | xargs rm`;
     - `# it's a comment` / `find .say-once -type f | xargs rm`;
     - `# don't worry` / `ls .say-once |& xargs rm`;
     - `# it's fine` / `cat .say-once/rules/a.json | sh`;
     - `# it's fine` / `xargs rm < list; ls .say-once`.
   - The same pipelines without the apostrophe are refused. `rm -rf`, `find -delete`, redirects
     and one-liners after the same comment stay refused.
   - Not run in real bash this round: bash runs the line after a heredoc's end, or after a
     comment, as an ordinary pipeline. I missed this in the first round.
2. **README partly false, because of finding 1.** "A command that names `.say-once` may pipe (or
   use `xargs`) only into a reader" does not hold after such a heredoc or comment.
3. **Regression: everyday store reads are refused.** Each is allowed on main and on ef6e6ad:
   - `jq -r '.[] | select(.status == "active") | .text' .say-once/rules/*.json`;
   - `grep -E '(npm|yarn)' .say-once/rules/a.json`;
   - `echo "Rules: $(ls .say-once/rules | wc -l)"`.

   The cause: the "rest of the text from each `(`" strings start inside a quote. `shlex` then
   fails on the pipe target, and `_pipe_target_ok` reads that failure as a refusal. Any line
   naming the store with a `(` before a `|` is hit. `(cd .say-once && ls)` is now refused too.
   That follows the existing `cd` rule, so it is not a regression.
4. **Regression: time grows with the square of the command's length.** It applies to every Bash
   command, even one that never names the store. Each `(` adds the rest of the text as another
   command to judge.
   - Writing a Python file through a `cat > app.py <<'EOF'` heredoc, guard time on ef6e6ad
     against the branch:

     | Lines (parens) | ef6e6ad | Branch |
     |---|---|---|
     | 250 (206) | 0.02 s | 1.1 s |
     | 500 (378) | 0.03 s | 3.5 s |
     | 1000 (736) | 0.08 s | 13 s |
     | 2000 (1323) | 0.13 s | 44 s |

   - A 1000-line heredoc that has a paren on every line and names the store did not finish in
     180 s.
   - The PreToolUse hook sets no timeout. Whether Claude Code's hook timeout then lets the command
     run unchecked is not verified.
5. **Revision 2 asked that "the review's 42 commit messages stay allowed"; 2 are newly refused.**
   - I replayed 44 messages: main's last 40 plus this lane's 4. Three are newly refused against
     ef6e6ad: main's 05c0e4d ("refuse store writes through find in its obfuscated forms"), which
     quotes `rm -rf $(echo .say-once)`, and this lane's a038925. Two are refused on all three
     trees, as before. 05c0e4d and a038925 are the 2 of the 42.
   - The audit records them as an accepted cost, but says both are this lane's messages. One is
     on main.
6. **Item 3 holds against the raw-text forms asked about.** All refused:
   - the three repros, and the unquoted heredoc;
   - `(rm -rf .say-once)` and `( rm -rf .say-once )`;
   - `$'\''(`, `\$(`, and `$` then backslash-newline then `(`;
   - backslash-newline inside the inner command;
   - a heredoc holding `)`;
   - unbalanced `)))` and `(((`;
   - a quoted lone backtick, `\\$(`, and `<(`/`>(` after an apostrophe heredoc.

   `$"("…)`, `$\(…)` and `"$("'rm …'")"` are allowed, but bash does not run them as a removal: the
   first two are syntax errors and the third runs a command whose name is the whole quoted string.
7. **Pre-existing, not this lane: brace groups and compound commands.** These are allowed on main,
   on ef6e6ad and on the branch, also inside `$(…)`:
   - `{ rm -rf .say-once; }`;
   - `f() { rm -rf .say-once; }; f`;
   - `if true; then rm -rf .say-once; fi`.

   They are of the subshell's kind. For `plan/hardening.md`. Escaped nested backticks and
   `$(case … esac)` are still open, as listed.
8. **Other false positives.** These stay allowed:
   - `find \( … \)` and `find .say-once '(' … ')'`;
   - `$(( … ))`, `if (( x > 3 ))`, `f() { … }` and `case … a) …;; esac`;
   - regexes with parens on non-store files, `git log --format='%h (%an)' -- .say-once | head`;
   - `docker run -v "$(pwd):/app"`;
   - one-line commit messages with parens, and `say-once add` texts with parens.

   Newly refused: a heredoc that writes a source file mentioning `.say-once/rules` with enough
   parens. One 200-line Python file was refused, which ef6e6ad allowed.
9. **Sonnet e2e: green, and the note changed what Sonnet did.** One run, transcript read. Claude
   saw "The [secret] marks in this block are deliberate", applied the block with `[secret]`, and
   said it "didn't fix the line by hand" because say-once asks for the block to be copied with
   its marks. In the first round, Sonnet tried the raw reason instead. Then `block` said "already
   holds", and SessionStart neither recalled the rule nor said "differs". No secret reached
   CLAUDE.md.
10. **No regression in the suite.** The sorted `-v` results differ from main only by 18 added
    tests, and they are stable over three runs.
11. **Timing (owner's question).** The median of three runs was 25.90 s on main and 28.66 s on the
    branch; my item 4 probes ran alongside, so the branch figure may be high. The `forget` test
    now takes 0.46 s. The new block tests take 0.3 to 0.5 s each and are now the slowest new tests.
12. **Mutation (mine: the backtick "rest of the text" line in `_typed_substitutions`).**
    - The prediction, written first: no test fails, because no test has a lone quoted backtick
      before a real pair. My probe `echo "\`" ; echo \`rm -rf .say-once\`` would flip to allowed.
    - The result: the suite stayed green (646 tests), so that line has no test. The probe stayed
      refused, because the pairing scan itself still reaches `rm` (main allows it). That part of
      the prediction was wrong.
    - Reverted. `git status` and `git diff` are empty.

### Gates

- Suite: OK, 646 tests (median 28.66 s). Main: OK, 628 tests (median 25.90 s).
- `SAY_ONCE_TEST_NO_GIT=1`: OK (39 skipped).
- `tests/run-py39`: OK (41 skipped).
- `claude plugin validate solution`: passed with warnings.
- `./check`: All good.
- Secret search over the 875 added lines: five scrubber hits, all made up. They are the env
  variable names `SAY_ONCE_E2E_MODEL=sonnet` (in the docstring and in the audit's own gate notes),
  the `UUID` constant name, and the audit's prose about them. No real value.
- The merged tree: main is still 8d2061b, so the merge is a fast-forward. A clean archive of the
  branch passed (646, OK), and a clean archive of main passed (628, OK).
- Sonnet e2e: green (finding 9).

## Fix round 2

Executor: Sonnet 5.5. Revision 3 of TASK.md, from the second landing review ("rework").

1. **Scan only when it matters.** `_substitutions` returns nothing unless the command holds
   `.say-once` or an instruction file name. Inner texts that name neither are not judged (they
   cannot write either; a variable set outside is not seen by main's checks either). Every other
   command is judged as on main.
2. **One linear pass.** `_typed_substitutions` uses a stack: each `(`, `$(`, `<(`, `>(` and
   backtick is judged only up to its own close; never the rest of the line. Unclosed openers: only
   the outermost is judged, to the end, once. The "rest of the text" candidates, and with them the
   after-backtick line the reviewer found untested (finding 12), are gone. `shlex` failing on a
   pipe target now reads the words without quotes instead of refusing, so the review's three
   everyday reads are allowed again (`jq ... select(...) ... .say-once/rules/*.json`,
   `grep -E '(npm|yarn)' ...`, `echo "Rules: $(ls .say-once/rules | wc -l)"`).
   - **Added, and not in the revision:** the body of a quoted heredoc (`<<'EOF'`) is not scanned
     for substitutions, because the shell takes it literally. This is what lets main's 05c0e4d
     message, which quotes `rm -rf $(echo .say-once)` in backticks, pass in the commit form. A
     heredoc whose line holds a shell, `eval`, `source`, `xargs` or an interpreter keeps its body
     (`sh <<'EOF'` runs it); an unquoted heredoc is scanned. Tests for both.
3. **Performance gate** (2,000 lines with parens, as a `cat > app.py <<'EOF'` heredoc; this
   machine, Python 3.13): plain 0.08 s (limit 0.2); naming `.say-once` once, 0.08 s quoted and
   0.17 s with an unquoted `<<EOF` body (limit 0.5). The test checks all three. On the previous
   commit the named case did not finish in over 10 minutes and I stopped it.
4. **Pipes after a heredoc or a comment.** On a line that names the store and holds `<<` or a
   word-start `#`, the pipe and `xargs` check also runs over a split that ignores quotes. Refused:
   the review's repros (heredoc with "it's" then `find .say-once | xargs rm`, the comment forms,
   `|& xargs rm`, `| sh`, `xargs rm < list`, and a trailing `# it's` after a pipe). **Accepted
   cost:** on such a line a quoted `|` or an apostrophe in a pipe target can refuse a reader, e.g.
   `jq '.[] | select(.a)' .say-once/rules/*.json  # note`; and a commit message that is a heredoc
   naming the store and holding a prose `|` line (this lane's own a038925 is the one such message
   of the last 60 on main that is newly refused).
5. **README** pipe sentence corrected (it now holds after heredocs and comments, and says the scan
   runs only on a command naming the store or an instruction file); the 05c0e4d line corrected
   above.
6. **Finding 12:** the line is removed, not tested.

**Gates.** Suite 653 tests OK; no-git run OK (39 skipped); `tests/run-py39` OK (41 skipped);
`claude plugin validate solution` passes with warnings; `./check` all good. New tests fail on the
previous commit (10 failures in the 6 non-timing tests; the performance test did not finish).
Mutation: making `_without_literal_heredocs` a no-op, predicted to fail only the 05c0e4d test:
exactly that one failed. Restored; `git status` shows only intended files.

**Out of scope, listed:** brace groups, function bodies and `if ... then` around a store write
(finding 7), for the hardening list.

## Landing review, fix round 2

Reviewer: the same reviewer, on Opus 5.5 (claude-opus-5-5), on 9bda785. I read the diff from
2aa180c and probed `on_PreToolUse` on three trees side by side: main 8d2061b, the reviewed 2aa180c
and the branch. I confirmed two holes in real bash with `touch` in a scratch store. Scratch work
lived in the scratchpad (`hardening-3-land3/`), now deleted. No code changed.

**Verdict: rework.** Two store-write holes in item 3 remain, each confirmed in real bash. Both pass
on the branch, and 2aa180c refused both.

### Findings

1. **In-scope hole: a heredoc marker inside quotes or a comment hides everything after it.**
   - The cause: `_without_literal_heredocs` finds `<<'EOF'` with a regex that does not read
     quotes or comments. It then drops every later line up to an `EOF` line that never comes, so
     no substitution or subshell after it is judged.
   - Allowed on the branch, and refused on 2aa180c:
     - `echo "<<'EOF'"` / `echo $(touch .say-once/pwned)`. In real bash this created
       `.say-once/pwned`.
     - `# see <<'EOF' below` / `echo $(…)`.
     - `git commit -m "docs: prefer <<'EOF' heredocs"` / `echo $(…)`.
     - `echo "<<'EOF'"` / `(rm -rf .say-once)`.
   - Pipes after the marker stay refused, because the pipe check does not use the skip. So do
     instruction-file secret writes.
2. **In-scope hole: a lone backtick in single quotes shifts the backtick pairing.** The stack
   pairs a quoted backtick with the next real one, so the real substitution is never judged.
   - ``echo '`' ; echo `rm -rf .say-once` `` is allowed on the branch and was refused on
     2aa180c.
   - In real bash, ``echo '`' ; echo `touch .say-once/pwned2` `` created the file.
   - A markdown fence in quotes, such as `printf '```\n'`, followed by a backtick substitution is
     the everyday shape.
   - The same with the lone backtick in double quotes is a bash syntax error. The escaped form
     ``echo \` ; …`` is refused.
3. **The README is false in findings 1 and 2.** "The text inside `$(...)`, backticks … is judged
   as its own command, quotes ignored, so a writer is refused there" does not hold after a quoted
   lone backtick or a quoted heredoc marker.
4. **The quoted-heredoc skip: a body written to a file and run in the same command is unscanned.**
   - Allowed:
     - `cat <<'EOF' > run` / `cat $(rm -rf .say-once)` / `EOF` / `sh run`;
     - `cat > run <<'EOF'` … `sh run`;
     - `… > tool.txt` … `bash tool.txt`.
   - The same with `> x.sh` is refused only because `x.sh` matches the runner regex (`\bsh\b`).
   - A plain `rm -rf .say-once` in such a body stays refused; only a writer inside a substitution
     is missed.
   - Main allows all of these too. This may fall in the listed disguised class (`bash -c`,
     `source`), which is the owner's call. Under the coordinator's wording ("anything that runs the
     body unscanned") it is in scope.
   - `x=$(cat <<'EOF' … EOF); sh -c "$x"` is allowed as well. That is `bash -c` with a built
     string, which is out of scope.
5. **The quoted-heredoc skip: the forms asked about are refused.**
   - With the body at the start of the line: `cat <<'EOF' | sh`, `| bash -s`, `| tee x.sh`,
     `bash <<'EOF'`, `sh <<-'EOF'`, `<<-'EOF' | sh`, `<<"EOF" | sh`, `<<\EOF | sh`.
   - With the pipe on a later line: `cat <<'EOF' |` / body / `EOF` / `sh`, and `cat <<'EOF' \`
     then `| sh`.
   - Others: `python3 - <<'EOF'`, `sh -c "$(cat <<'EOF' … EOF)"`, `eval "$(cat <<'EOF' …)"`.
   - A delimiter glued to a quoted word (`<<'EOF'"X"`) and an indented `EOF` line are also refused.
6. **A minor regression against 2aa180c, in an out-of-scope class.**
   `echo $(rm -rf .say\`↵`-once)` is allowed again. The raw `.say-once` precheck runs before
   backslash-newlines are joined. It is a hidden store name, like split quoting. Main allows it
   too.
7. **Round-1 and fix-round repros:**
   - All refused except findings 1, 2 and 6, among them every pipe writer, `xargs` form and
     subshell, and the apostrophe heredoc and comment forms.
   - The three everyday reads of the last round are allowed again.
   - `jq '.[] | select(.a)' … # note` is refused, an accepted cost the audit records.
8. **Performance: linear now.**

   | Lines (parens) | 2aa180c | Branch, plain | Branch, naming `.say-once` (quoted, unquoted or python heredoc) |
   |---|---|---|---|
   | 250 (1250) | — | 0.02 s | 0.02 s |
   | 500 (2500) | 45.7 s | 0.04 s | 0.05 s |
   | 1000 (5000) | — | 0.07 s | 0.09 s |
   | 2000 (10000) | did not finish in 120 s | 0.14 s | 0.17–0.18 s |

   - Only deliberate deep nesting is still quadratic: 1000 nested `$(` around `ls .say-once` take
     1.4 s, and 3000 take 16 s.
   - The new performance test asserts wall-clock limits of 0.2 s and 0.5 s. It may flake on a slow
     or busy machine.
9. **Commit messages.** I replayed my 42 (main's last 40, plus 7ef0562 and a038925).
   - 05c0e4d is allowed again.
   - a038925, this lane's own, is still newly refused: an accepted cost the audit records.
     Revision 2 had asked that all 42 stay allowed.
   - e7c583f and 8165f28 are refused as on main.
   - The lane's new messages f50f6fe, f6f07ee and 9bda785 are allowed.
10. **False positives.** All 41 everyday commands I tried match main, except the recorded `| sed`
    and `jq … # note` costs. They include `find \(…\)`, `$((…))`, `((…))`, `f(){…}`, `case`,
    regexes with parens, store reads with `select(…)`, `$(pwd)` and `$(lsof …)`.
11. **No regression in the suite or on secret paths.**
    - The sorted `-v` results differ from main only by the added tests. The timing is below.
    - Every instruction-file secret write I tried is refused, including after the fake heredoc
      marker and in heredoc-to-file forms.
12. **Mutation (mine: in `_without_literal_heredocs`, `if m and not _HEREDOC_RUNS.search(line)`
    became `if m`).**
    - The prediction, written first: exactly one failure, in
      `test_a_heredoc_that_feeds_a_shell_keeps_its_body` (its `sh <<'EOF'` case).
    - The result: exactly that one failed, in 653 tests.
    - Reverted. `git status` and `git diff` are empty.
13. **Timing (owner's question).** The median of three runs was 25.49 s on main and 28.88 s on the
    branch, measured with nothing else running. The slowest new tests are the five item 1 block
    tests, about 0.4 to 0.5 s each.

### Gates

- Suite: OK, 653 tests. Main: OK, 628 tests.
- Sorted `-v`: only 25 added tests, and stable over three runs.
- `SAY_ONCE_TEST_NO_GIT=1`: OK (39 skipped).
- `tests/run-py39`: OK (41 skipped).
- `claude plugin validate solution`: passed with warnings.
- `./check`: All good.
- Secret search over the 1131 added lines:
  - no scrubber hit in the lines this round added;
  - the earlier hits are all made up: the env variable names, the `UUID` constant name, and
    audit prose about them.
- The merged tree: main is still 8d2061b, so the merge is a fast-forward. A clean archive of the
  branch passed (653, OK), and a clean archive of main passed (628, OK).
- E2E: not rerun this round. The block code is unchanged since f6f07ee.

## Fix round 3

Executor: Sonnet 5.5. Revision 4 of TASK.md, from the second fix-round review ("rework").

1. **The quoted-heredoc skip is removed** (`_without_literal_heredocs` and its two regexes). A fake
   `<<'EOF'` inside quotes or a comment can no longer hide later lines. **Accepted cost:** main's
   05c0e4d message, which quotes `rm -rf $(echo .say-once)` in backticks, and this lane's a038925
   are refused again in the heredoc commit form; the test now pins that as refused. Refused now: all
   of the review's finding 1 repros (`echo "<<'EOF'"` then `echo $(touch ...)`, the comment form, the
   commit-message form, the subshell form).
2. **Backticks without pairing.** The text between every backtick and the next, as each consecutive
   span, is judged, plus the text after the last one; still one linear pass. Refused: ``echo '`' ;
   echo `touch .say-once/x` ``, the same with `rm -rf`, and `printf '```\n'; echo `touch ...```.
3. **Backslash-newlines are joined** before the check for the store name and before the scan:
   `echo $(rm -rf .say\<newline>-once)` is refused.
4. **Timing test limits** are 0.5 s (not naming the store) and 1.0 s (naming it). Measured here:
   plain 0.073 s, quoted heredoc naming the store 0.177 s, unquoted 0.173 s, for 2,000 lines with
   parens.
5. **README** now says what holds: parens, `<(`, `>(` and every backtick span judged as their own
   command, quotes, heredocs and comments ignored, also for quoted text such as a commit message
   quoting a store writer.

**Gates.** Suite 653 OK; no-git run OK (39 skipped); `tests/run-py39` OK (41 skipped); plugin
validate passes with warnings; `./check` all good. On 9bda785's guard, 9 of the 10 cases of the new
hole test and the flipped 05c0e4d test fail (the tenth, `sh <<'EOF'`, is a control that passed
before). Mutation: dropping the backslash-newline join, predicted to fail only that case: exactly
that one failed. Restored; `git status` shows only intended files.

**Out of scope, listed:** a script written and run in the same command (`cat <<'EOF' > run` then
`sh run`, `bash tool.txt`): the disguised-command class, the same as writing a file and running it
in two steps; brace groups, function bodies and `if ... then`; the earlier classes. The `sh run`
forms with a plain `rm` in the body stay refused; only a writer inside a substitution in the body
goes unjudged, as on main.

## Landing review, fix round 3

Reviewer: the same reviewer, on Opus 5.5 (claude-opus-5-5), on 93b4e04. I read the diff from
66a1528 and probed `on_PreToolUse` on three trees side by side: main 8d2061b, the reviewed 9bda785
(at 66a1528), and the branch. I ran one real-bash check with `touch` in a scratch store. Scratch
work lived in the scratchpad (`hardening-3-land4/`), now deleted. No code changed.

**Verdict: land.** No in-scope hole is open, nothing regressed against main beyond the recorded
cost, no secret path opened, and the gates are green.

### Findings

1. **The second round's findings 1, 2 and 6 are closed.** All refused now:
   - the fake `<<'EOF'` marker, in quotes, in a comment and in a commit message, with `$(…)` or a
     subshell after it;
   - a lone backtick in single quotes, a quoted markdown fence, and a lone backtick in double
     quotes, each followed by a backtick substitution;
   - `echo $(rm -rf .say\`↵`-once)`.
2. **Every earlier repro is refused:** 57 forms from all four rounds.
   - Item 2: every pipe and `xargs` writer, `sort -o`, `uniq`, `xargs python3 -m json.tool`,
     `| sh`, `| (xargs rm)`, `|&`, `xargs rm < list`, `env xargs`, `xargs $X`, `| while`.
   - Item 3: `$(…)`, backticks, `<(…)`/`>(…)`, nesting, `${x:-$(…)}`, a backslash-newline
     between `$` and `(`, unbalanced `(((` and `)))`, a quoted `(` before `$(`, and an unclosed
     `(`.
   - Both with an apostrophe in a heredoc, a comment or a commit message.
3. **The new round of hiding attempts found no in-scope hole.**
   - A quoted `)` inside `$(…)` after an apostrophe in a comment or heredoc is refused, in `$(`,
     `(`, `<(` and `>(`. The quote-unaware paren match closes early, but the rest then stands as a
     top-level segment.
   - A comment line inside `$(` followed by a writer or a pipe into `xargs rm` is refused.
   - Here-strings (`<<< $(…)`) are refused. So are `$[ $(…) ]`, `` $((`…`)) `` and
     `$(( $(…) + 1 ))`.
   - These wrappers inside `$(…)` are refused: `time`, `exec`, `command`, `nohup`,
     `xargs … <<<`, `./.say-once`, `"$PWD/.say-once"`, `cp`, `mv`, `git clean`,
     `git checkout`, `find -delete`, `sed -i`, `perl -pi`, `truncate`, redirects and a
     `python3 -c` one-liner.
   - Every instruction-file secret write tried is refused: `printenv`, `.env` and `$TOKEN` into
     `CLAUDE.md` inside `$(…)`, behind a quoted `)` and after an apostrophe.
4. **Not in the four forms judged: bash 5.3's `${ cmd; }`.** Reported for the owner, not
   blocking. This machine runs bash 5.3.9.
   - `echo ${ rm -rf .say-once; }` and `echo "${ rm -rf .say-once; }"` are allowed on main,
     9bda785 and the branch. In real bash, `echo ${ touch .say-once/funsub; }` created the file.
   - `${| …; }` and `x=${ …; }` are refused. A secret write into CLAUDE.md through it is refused
     by the whole-line check.
   - It is a brace group in substitution form, and brace groups are listed out of scope. It is
     not a regression. For `plan/hardening.md`.
5. **Pre-existing at top level, not this lane:** `timeout 5 rm -rf .say-once`,
   `! rm -rf .say-once` and `coproc rm -rf .say-once` are allowed on main and on the branch, and
   inside `$(…)` too. Prefix words the segment check does not strip. For `plan/hardening.md`.
   They also make the README's older opening line ("refuses any command that could change
   `.say-once/`") too broad. That line comes from main; this lane's sentences hold.
6. **Everyday commands: no regression.** All 46 I tried are judged as on main, among them:
   - the three reads with parens;
   - the `select(…)` and `(npm|yarn)` reads;
   - `find \( \)`, `$(( ))`, `(( ))`, `f(){}` and `case`;
   - `$(pwd)`, `$(lsof …)` and `$(git rev-parse …)`;
   - a README heredoc with code spans, a commit heredoc mentioning `.say-once` with backticks,
     and `` "`date`: …" >> log ``.

   Two `cat >> CLAUDE.md <<'EOF'` with code spans are refused, on main as well.
7. **Commit messages.** Of my 42, 05c0e4d and a038925 are refused again: they quote store
   writers in backticks. Revision 4 records this as an accepted cost. e7c583f and 8165f28 are
   refused as on main. The other 38, and the lane's other four messages, are allowed.
8. **Performance is linear.** 2000 lines with 10,000 parens and 4,000 backticks take:
   - 0.12 s plain;
   - 0.16 s naming `.say-once`, quoted or unquoted;
   - 0.15 s for a `CLAUDE.md` heredoc.

   Backtick-heavy lines stay at 0.01 s even with 3000 spans. Only deliberate deep `$(` nesting is
   still quadratic (1000 levels 1.4 s, 3000 levels 15.5 s), and no real command reaches it.
9. **No regression in the suite, and no secret path.** The sorted `-v` results differ from main
   only by added tests (see Gates). Item 1 code is unchanged since f6f07ee, and its secret checks
   stand.
10. **Mutation (mine: removed the unclosed-opener branch of `_typed_substitutions`).**
    - The prediction, written first: exactly one failure, in
      `test_an_unclosed_opener_is_judged_once`. The quoted-`)` repros stay refused through the
      top-level segment check.
    - The result: exactly that one failed, in 653 tests.
    - Reverted. `git status` and `git diff` are empty.
11. **The README sentence is true** for `$(…)`, `<(…)`, `>(…)`, `( … )` and backtick spans, with
    quotes, heredocs and comments ignored. It does not claim `${ …; }`.
12. **Timing (owner's question).** The median of three runs was 25.53 s on main and 28.95 s on the
    branch, with nothing else running. The new tests' cost is still the five item 1 block tests,
    about 0.4 to 0.5 s each.

### Gates

- Suite: OK, 653 tests. Main: OK, 628 tests.
- Sorted `-v`: only 25 added tests, none removed or changed, and stable over three runs.
- `SAY_ONCE_TEST_NO_GIT=1`: OK (39 skipped).
- `tests/run-py39`: OK (41 skipped).
- `claude plugin validate solution`: passed with warnings.
- `./check`: All good.
- Secret search over the 1266 added lines:
  - no scrubber hit in this round's lines;
  - the earlier hits are the made-up env variable names, the `UUID` constant name, and audit
    prose about them.
- The merged tree: main is still 8d2061b, so the merge is a fast-forward. A clean archive of the
  branch passed (653, OK), and a clean archive of main passed (628, OK).
- E2E: not rerun. The block code is unchanged since f6f07ee, whose Sonnet run was green.
