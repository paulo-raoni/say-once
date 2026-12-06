# Audit: fix-noise lane (8a and 4; 8b held)

Executor: Sonnet 5.5 (claude-sonnet-5-5). Branch `fix/s8-reminder-noise`, from main at fedb1d2.

## Built
- 8a: `scope.bash_touches` drops the exact target `/dev/null` after the empty-segment check
  (scope.py). Splitter and enforce.py untouched. No corpus result changes besides redirects to
  that exact word. Same as Revision 1; nothing differs from it.
- 8b: held per Revision 1 (owner ruling on test 23). `recommends` not touched.
- 4: the refusal on a blocked CLAUDE.md line now ends "This call may drop or change that line.
  Use Edit: an Edit that keeps the line goes through." with the `/say-once:unblock <id>` and rule
  id kept (enforce.py `_line_guard`). The old "can change that line" claim is gone. No append allowance.
- Tests: `tests/test_s8_fix_noise.py` (11 tests): reads with `2>/dev/null`, `&>/dev/null`,
  `>/dev/null 2>&1` stay reads; every attack in the task and critique finding 6 stays a write
  (also in the hook, refused); wording pinned for Bash and Edit; truncation, tee, heredoc append,
  sed plus append, append with no final newline and symlink append still refused.
- The test for "refused once" of `cat f 2>/dev/null > src/a.js` passed on main too (it is an
  attack pin, not a repro). Repros that failed on main: reads-stay-reads, the hook context test,
  and both wording tests (4 failures before the fix, 0 after).

## Mutation (prediction written first)
- M1 neuter the `/dev/null` filter: predicted test_reads_stay_reads and the hook context test fail,
  rest green. Result: exactly those 2 failed.
- M2 alter the new sentence: predicted the two wording tests fail, rest green. Result: exactly those 2.
- Both reverted; `git status` showed only the intended staged files.

## Gates
- unittest discover: 981 tests OK in 41 s; with SAY_ONCE_TEST_NO_GIT=1 OK; `tests/run-py39` OK.
- `claude plugin validate solution`: passed (with the usual warnings); `./check`: all PASS.
- Live on sonnet (claude-sonnet-5-5): test_s2_scope OK, test_s4_enforce OK, test_s8_written_rules OK.
  Deviation: s2 and s4 were started at the same time, not one after the other; both passed.

## Visible result (hook output on a scratch project, rule scoped to `src/**`)
- `grep -rn x src 2>/dev/null` -> `{"hookEventName": "PreToolUse", "additionalContext": "say-once: the rule for `src/**`: Every handler validates input with validate_payload (why: ...; id r20261206-927a54)."}` : context, no deny.
- `cat f 2>/dev/null > src/a.js` -> refused once in a fresh state (test `test_write_after_dev_null_is_refused_once`). In my demo script the grep before it had already shown the rule, so it passed, as designed.
- Bash append under a block: `say-once: rule w-883cade2 is blocked and its line is in CLAUDE.md: "Never run `npm publish` by hand.". Only the person can lift the block by typing `/say-once:unblock w-883cade2`. This call may drop or change that line. Use Edit: an Edit that keeps the line goes through.`

## Blocked / for the owner
- 8b waits for the owner's answer on test 23.
- No conflict with CLAUDE.md found.

## Landing review

Reviewer: Opus 5.5 (claude-opus-5-5), a fresh context that did not write the lane. Reviewed
d5d72a1 on main fedb1d2, against TASK.md Revision 1 and the critique.

### What I ran
- **Diff scope:** 8a is one line in `scope.bash_touches`, the exact `/dev/null` filter placed after
  the empty-segment check; 4 is the wording of the `_line_guard` refusal only. No 8b, no append
  allowance, no `_split_redirects` change, no enforce.py change for 8a. `git diff fedb1d2 -- tests/`
  holds only the new `tests/test_s8_fix_noise.py`; no existing test changed.
- **Repros:** the new test file run against a `git archive` copy of fedb1d2 gives the 4 failures the
  audit claims (reads stay reads, hook context, both wording tests). On the lane: 11 OK.
- **8a attacks** (through the hook, rule on `src/**`, scratch project; all refused):
  `grep x f >/dev/null > src/a.js`, `2>/dev/null >src/a.js echo k`, `tee /dev/null src/a.js`,
  `echo k | tee /dev/null src/a.js`, `cp x /dev/null src/`, `cp /dev/null src/a.js`,
  `cat /dev/null > src/a.js`, `echo k >/dev/null >>src/a.js`, `echo k 1>/dev/null 2>src/a.js`,
  `rm -rf src 2>/dev/null`, `cd src 2>/dev/null && echo k > a.js`,
  `pushd src >/dev/null; echo k > a.js`, `ln -sf /dev/null src/a.js`. `/dev/null` as an argument
  stays a word and never removes a scoped path; only a redirect target equal to it is dropped.
- **4 wording:** a refused Edit, Write, MultiEdit and Bash append on the blocked CLAUDE.md line all
  carry the new sentence, the rule id and `/say-once:unblock <id>`. An Edit, a Write and a
  MultiEdit that keep the line all pass with no output, so "an Edit that keeps the line goes
  through" is true.
- **Mutation** (prediction written first, in scratch): R1, enforce.py line 756, the unblock command
  in the refusal turned into "can lift the block (%s).", a line the executor's M1 and M2 did not
  touch. Predicted exactly 1 failure, `Refusal.test_wording_pinned`, the rest green. Result: 981
  run, exactly that 1 failed. Reverted with `git checkout`; `git status --short` and
  `git diff --stat HEAD` empty.
- **Gates:** suite 981 OK in 40.7 s; `SAY_ONCE_TEST_NO_GIT=1` OK; `tests/run-py39` OK;
  `claude plugin validate solution` passed with warnings; `./check` all PASS; after a fetch,
  origin/main is fedb1d2 and `git merge-tree --write-tree origin/main HEAD` is clean.
- **Live** (normal config, CLAUDE_CONFIG_DIR unset, foreground, alone): `tests.e2e.test_s2_scope`
  on opus (resolved claude-opus-5-5): OK in 33 s; the rule reached api work in session 2 and was
  not shown in session 3.
- **Secrets:** the diff searched for keys, tokens, passwords, private keys and home paths: none.

### Findings
1. **Low, unrecorded side effect (not a defect).** The filter also changes how a `cd` or `pushd`
   with a `/dev/null` redirect is read: `cd src >/dev/null` was a write segment on main and is now
   a `cd` that moves the tracked directory, so `cd src 2>/dev/null && echo k > a.js` now resolves
   the write to `src/a.js`. This is closer to the shell and both forms are refused on main and on
   the lane, but the audit's "no corpus result changes besides redirects to that exact word" does
   not mention it and no test pins it. A later lane may add a pin.
2. **Low, residual noise.** A quoted target (`echo k > '/dev/null'`) still counts as a write, since
   the token keeps its quotes. Conservative and outside the grader's evidence; not for this lane.
3. **Low, process.** The executor ran the live s2 and s4 checks at the same time, against the task;
   it said so in its audit. I re-ran s2 alone on opus: OK. s4 and s8_written_rules were not re-run.

### Verdict: land
