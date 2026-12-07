# Audit: learn-compound

Change: `failures.on_PostToolUseFailure` picks the failed segment (`_failed_segment`): a segment the
error names wins (none guessed when the name points at a read-only or ambiguous one); else the one
segment that is not a skip word, `say-once` or read-only, unless a line of the error starts with the
word of another segment plus a colon (`ls:`, `bash: line 1: cd:`). `pwd` added to `_READ_ONLY`.
Single commands keep their behaviour. Two runners in one command now say nothing (ambiguous).

Exit seen: PostToolUseFailure payload for `ls app; python3 app/cli.py hello Ana` with the
ImportError, through `solution/bin/say-once hook PostToolUseFailure`, answered
"say-once: `python3 app/cli.py hello` failed here. If it does not work in this project at all ...".

Tests: `tests/test_s8_learn_compound.py` (7); 10 subtests/tests fail on main's failures.py
(`;`, `&&`, `||`, newline, `pwd` shapes; `cd nope && npm test`; naming; pwd read-only; two runners).
`cd app && python3 ...` is a regression guard (passes on main).

Mutation: prediction, only the four "failed read-only part" shapes fail (`rg` is covered by the
naming path). Disabled the error-line check; exactly those four failed. Reverted; diff shows no trace.

Conflict with the task/contract: none. Not confirmed: live Claude Code run.

## Landing review

Reviewer: Opus 5.5, a fresh context that wrote none of the slice, 2026-12-07. Read TASK.md
(Revision 1), the critique's "learn-compound" section, this audit and `git diff origin/main..HEAD`.
Compared main's and the branch's chosen segment on about 70 hand-made PostToolUseFailure payloads
(main's `failures.py` loaded from `git show origin/main`, scratch only, now removed). No live
Claude Code run.

**Verdict: fix round.** The slice fixes the graded defect and every critique shape, but "two
runners in one command say nothing" leaves silent a set of common failures that main nudged
about correctly, so the job "learn from what went wrong" gets weaker there.

1. **Regression, unambiguous: the same missing tool named twice.** `uv sync && uv run pytest`,
   `bun install && bun test`, `poetry install && poetry run pytest`, `make && make test`, each with
   "bash: line 1: <tool>: command not found": main nudged the first segment (right: the shell
   stopped there), the branch says nothing because the error names two segments. Every hit has
   the same command word, so nothing is ambiguous. Wanted: when all hits share the named command,
   take the first one.
2. **Regression: an `&&` chain of two runners with an error that names no segment.** Main was
   right, the branch is silent: `npm install && npm test` with npm install's "ENOENT ... no such
   file or directory, open package.json"; `pip install -r requirements.txt && python3 app.py`
   with "Could not open requirements file ... No such file or directory";
   `python3 manage.py migrate && python3 manage.py runserver` with "can't open file";
   `./gradlew build && ./gradlew test` with "./gradlew: No such file or directory";
   `python3 app.py && touch done`; and, under pipefail, `python3 app/cli.py hello | tee out.log`,
   `npm run build 2>&1 | tee build.log`, `python3 app.py | jq .` / `| sort | uniq -c` / `| cut` /
   `| xargs echo`. Answer to the brief's question: `npm install && npm test` is covered when npm
   test fails with a named "Missing script" (the branch nudges `npm test`, where main wrongly said
   `npm install`), and silent when npm install itself fails with an unnamed error. Main was right
   there only by its first-segment guess, which is also wrong in the same shape
   (`npm run build && node dist/index.js` with "Cannot find module dist/index.js";
   `./gradlew test || ./mvnw test`), so silence on true ambiguity is defensible. But the pipe
   filters and helpers are not ambiguous: `tee`, `jq`, `sort`, `uniq`, `cut`, `xargs`, `touch`,
   `mkdir`, `sleep`, `date`, `env` are neither read-only nor skip words, so each counts as a
   second runner. Wanted: those helpers stop counting as candidates (a list beside `_READ_ONLY`,
   for the fallback count only). Whether an unnamed `&&` chain of two real runners stays silent
   or keeps main's first-segment guess is a direction call for the author, not the executor.
3. **Confirmed better than main** (main wrong or silent, branch right): `ls app; python3 ...`,
   `ls app && ...`, `test -f ... || ...`, `pwd && ...`, newline form, `pwd; ls; npm test`,
   `git pull && npm test` (main said `git pull`), `git status && npm test`, `echo start; python3
   app.py`, `cat x || npm test` with both errors, `mkdir -p build && cmake ..` (cmake named), and
   no nudge for `ls nope && npm run build`, `cat missing.txt && make build`, `grep -q ... &&
   ./deploy.sh`, `rg foo src && npm test`, `cd nope && npm test` (bash `line 1:` form).
4. **Still false, not a regression (same as main):** `cd nope && npm test` with
   "/bin/bash: line 1: cd: ..." or "bash: cd: ..." (the `_LINE_WORD` prefix takes no `/` and needs
   `line N:`) and `source .venv/bin/activate && pytest` with the activate file missing nudge the
   runner. Small; worth folding into the fix round.
5. **Secrets: clean.** Eight shapes with a GitHub-style and an `sk-` token built at runtime, in a
   command word, an argument, an env assignment, a `--token` value, a curl header and the error
   text, through `on_PostToolUseFailure` and `main.build_output`: no token reached the output.
   The nudge prints only the signature, which still goes through `segment_signature`.
6. **Lists.** `pwd` added to `_READ_ONLY` (used only in `failures.py`); skip list unchanged;
   `say-once` segments excluded from the count (critique point 4). See finding 2 for the missing
   helpers.
7. **Tests can fail.** The new file against main's code: 10 failures, as the audit says; the
   `cd app && python3 ...` guard passes on main by design. Reviewer mutation (a different line
   from the executor's): dropped `and not is_read_only(hits[0])` from the named-hit return.
   Prediction written first: only the `rg foo src && npm test` subtest fails, all else green.
   Result: exactly that subtest failed (suite: 1 failure in 1346). Reverted with `git checkout`;
   `git diff HEAD --quiet` true and the line present again.
8. **Gates.** `python3 -B tests/run_parallel.py` on the clean branch: 59 modules, 1346 tests,
   0 failures, 2 skipped. (It also ran once under the mutation.) `./check` not run by the
   reviewer. The audit matches the diff; no conflict with the contract found.

## Fix round

Decision applied (Revision 2): never quieter than main. `_failed_segment` now (1) takes the first
of several named hits that run the same command word (`uv sync && uv run pytest`, `make && make
test`); (2) skips `_HELPERS` (`tee jq sort uniq cut xargs head tail wc touch mkdir sleep date env`)
when counting real commands; (3) with an unnamed error and several real commands, falls back to
main's first-segment guess; (4) reads error lines after a `/bin/bash:`, `bash:`, `sh:` prefix
(with or without `line N:`), so `cd`, `source` and `.` failures name that segment and the runner
is not nudged. Test file now holds 10 tests; the frozen reference
`tests/fixtures/failures_main_484691c.py` is main's `failures.py` (`git show origin/main:`), used by
`NeverQuieterThanMain` to compare picks for every shape in the review plus `npm test`.

Watched failing on the first-round code: 16 failures and 1 error (the main-parity shapes, the
two-runner test, the `cd`/`source`/`.` lines, the helper test). Mutation, prediction first:
dropping the first-segment fallback must fail only the unnamed multi-runner shapes (`npm install &&
npm test`, `pip install ... && python3`, `./gradlew build && ./gradlew test`, `npm run lint;
python3`) and leave the same-tool shapes green; result matched, 5 failures. Reverted; `git diff`
against the working copy shows nothing left. Replaced my own round-one test
`test_two_runners_stay_ambiguous` (it pinned the silence the decision removes); no existing test
changed. Gates (fix round, first commit): 1349 tests, 0 failures, `./check` All good.

## Re-review

Reviewer: Opus 5.5, a fresh context that wrote none of the slice or its fix, 2026-12-07. Read
TASK.md (Revision 2), the landing review, the fix round and `git diff d1ec173..HEAD`. Compared
main's and the branch's nudge through the real `on_PostToolUseFailure` and `main.build_output`
(fresh project and session per payload; main from the frozen fixture), scratch only, now removed.
No live Claude Code run.

**Verdict: not yet.** Every shape the landing review and Revision 2 list now nudges as main does or
better, but one common shape is still quieter than main: a fallback chain where both parts fail.

1. **Regression, still open: two different named failures.** When the error names segments that run
   different commands, `_failed_segment` returns None; main nudged its first segment, which did
   fail. Silent on the branch, main right: `uv run pytest || python3 -m pytest` (uv not found, no
   module pytest), `npm test || yarn test` (missing script, yarn not found), `python3 -m pytest ||
   pytest`, `pnpm test || npm test`; the same holds for `;`. Under `||` and `;` the first named hit
   always ran and failed. Wanted: with several named hits, take the first one that is not
   read-only (or main's first-segment guess when it is among the hits), not None. Revision 2's
   text speaks of the unnamed case only; its rule "never quieter than main" covers this one.
2. **Quieter, defensible:** `python3 app.py | tee out.log` with a traceback and a "tee: out.log:
   Permission denied" line is silent (a helper's line silences the runner that also failed);
   `mkdir -p out && touch out/x` with a touch error is silent where main wrongly blamed `mkdir`.
   The five `cd`/`source`/`.` shapes are silent as Revision 2 asks.
3. **Review shapes (38 payloads):** all of findings 1 to 3 of the landing review match main or
   beat it; the 17 parity shapes give the same signature as main.
4. **Own shapes (47 payloads):** build tools, package managers, test runners, pipes, `&&`/`;`/`||`,
   subshells, `cd` chains, env prefixes, `time`. 31 same as main; 6 quieter (findings 1 and 2); 9 differ, each naming the segment
   the error proves failed (`npm ci && npm run build` → `npm run build`, `sleep 5 && ./run.sh` →
   `./run.sh`, `date && python3 app.py`, `npm test && make deploy` → `make deploy`); 1 louder and
   correct (`which node && node index.js`). The branch never named a segment that did not fail.
   Pre-existing, same class as main: `(cd app && npm test)` gives the signature `npm test)` (main
   gave `(cd app`); parentheses are not split.
5. **Frozen reference:** `tests/fixtures/failures_main_484691c.py` is byte-identical to
   `git show 484691c:solution/lib/say_once/failures.py` (`cmp`), and `failures.py` is unchanged
   from 484691c to origin/main. Nothing under `solution/` names it; only the test loads it.
6. **Secrets: clean.** 18 payloads with a GitHub-style and an `sk-` token built at runtime (command
   word, argument, env assignment, `--token`, curl header, error text, through the new same-tool,
   fallback and `cd` paths): no token or its prefix reached the output.
7. **Replaced test:** `test_two_runners_stay_ambiguous` came from the round-one commit 98a6279;
   `tests/test_s8_learn_compound.py` does not exist on origin/main. No existing test was changed.
8. **Mutation (a different line from the executor's):** `_LINE_WORD.match(_SHELL_PREFIX.sub("",
   line))` to `_LINE_WORD.match(line)`. Prediction written first: 5 subtests fail (the four in
   `test_cd_and_source_lines_name_that_segment` and the `cd nope` one in
   `test_a_failed_read_only_part_gives_no_nudge_for_the_rest`), all else green. Result: 3 failed.
   With fresh state per payload all 5 shapes do nudge under the mutation, so two subtests were
   masked: the loop in `ShellBuiltinFailed` keeps one session, so once a subtest nudges `npm test`
   or `pytest`, the next one with the same signature is deduplicated and passes. Finding (too few
   failures): call `self.setUp()` per subtest, as `test_a_read_only_probe_before_the_runner_is_skipped`
   does. Reverted with `git checkout`; `git diff HEAD --quiet` true, the line present again.
9. **Gates.** `python3 -B tests/run_parallel.py` on the clean branch: 59 modules, 1349 tests,
   0 failures, 2 skipped. `./check` not run by the reviewer. The fix round says "Gates: see the
   commit", but the commit message records no gate results.

Revision 3: several different commands named by the error now give the first one that is not
read-only (never None), so `uv run pytest || python3 -m pytest`, `npm test || yarn test`,
`python3 -m pytest || pytest`, `pnpm test || npm test` match main (4 shapes added to the same-as-main
helper, failing on the previous commit); the `cd`/`source` test resets state per subtest (5 subtests)
and the shell-prefix-strip mutation fails all five. Gates: `run_parallel` 59 modules, 1349 tests, 0
failures, 2 skipped; `./check` All good.
