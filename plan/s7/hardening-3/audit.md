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
