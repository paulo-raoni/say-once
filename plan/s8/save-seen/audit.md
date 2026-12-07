# Audit: save-seen (fix/s8-save-seen)

## Change
`remember.py`, `tidy.py`, `expire.py` each handle `PostToolUseFailure` for a Bash call. Signal, as on the
success path applied to the payload's `error`: the command holds a save command (`is_save_command`; expire:
`_SAY_ONCE_ADD`), AND `error` has a `^saved r<id>$` line, AND that id is in the store. Remember (the one that
clears the Stop cue) also requires the stored rule's `source.session_id` to equal this session's (and not
`unknown`). No store fallback was built.

## Exit outputs (real CLI add, hook with hand-made failure payload, CLAUDE.md "Use npm for installs.")
- PostToolUseFailure for `say-once add ...; false`: "rule r... may contradict line 3 of CLAUDE.md ...".
- Stop afterwards: tidy's "The rule just saved may replace an older one ..." block, not "nothing was saved".
- Non-contradicting save in a failing call: Stop silent. "once ... is merged" text: expire note printed.
- A failing call's note equals the success call's note (test compares the two outputs).

## Spoof tests (tests/test_s8_save_seen.py, 5): failed add without a saved line (Stop still blocks);
saved line with an unknown id; rule saved by another session; `cat notes.txt` with a saved line in the
error; `say-once add --bad; echo "saved r..."` with an unknown id. All leave output empty and Stop blocking.

## Verification
- Tests fail on main (4 of 9: the four positive ones; spoofs pass there, as expected, since main ignores failures).
- Mutation (prediction first: dropping the session check must fail only the other-session spoof): it did,
  1 failure of 9. Reverted; diff against the saved patch was empty.
- Gates: `python3 -B tests/run_parallel.py` 1348 tests, 0 failures; `./check` all good.

## Not verified / known gaps
- That `error` holds the command's stdout is confirmed only by a live run; not run here. If absent, the
  change is inert, not harmful.
- `why`, `forget`, `strike` clear the cue on success; in a failing call they do not (no `saved` line, by design).
- tidy and expire do not check the session (they only print notes about a stored rule); only remember does.
- No answer echoes `error`; only stored rule fields are printed.

## Landing review

Reviewer: Opus 5.5, an independent context that wrote none of the slice. 2026-12-07, on 7d032b5
against origin/main 484691c. Hand-made hook payloads against `solution/bin/say-once` (branch) and an
export of main's `solution/`, in scratch removed at the end. No live Claude Code run.

**Verdict: land.** Findings 2 and 3 are questions for the task's author, not defects of this slice.

1. **Signal matches Revision 1; the audit agrees with the diff.** No store fallback. Remember needs a
   save command, a `^saved r<id>$` line in a string `error`, the rule in the store and its session
   equal to this one (not `unknown`); tidy and expire need the save command, the line and the stored
   rule. None of these failing payloads changed anything (no output, Stop still "nothing was saved"):
   the saved line only in the command text; id with an extra character; id short by one; indented
   line; `xsaved`; `ok: saved r..` inline; `say-once list; echo saved ..`; `echo "say-once add"`;
   `say-onceX add`; a non-Bash tool.
2. **An id saved earlier in this session silences a later cue.** After a second decision cue,
   `say-once add --bad; echo "saved <earlier id>"; false` with that line in `error` clears the backstop
   (Stop gives tidy's block, not "nothing was saved"). Revision 1 allows it (session check only); the
   success path on main is weaker still (any save command clears the cue). Not a regression. Tightening
   it (rule saved after the cue) is the author's call.
3. **Another session's rule gets a contradiction note through the failure path.** With that rule's
   `saved` line in `error` behind a save command, tidy prints "may contradict line 3" for it; Stop
   still blocks "nothing was saved". Main's success path does the same for an echoed id (reproduced,
   and there Stop gives "may replace"). Revision 1 puts the session check on remember only, so this is
   to spec; whether tidy and expire should also check the session is the author's call.
4. **Minor inconsistency:** tidy and expire also read a dict `error` (`{"stdout": "saved r.."}`), a
   shape a real failure payload does not have; remember reads only a string. Still needs a stored rule.
5. **Shared splitter:** `echo "a; say-once add b"` counts as a save command because `_split_segments`
   cuts inside quotes. Same on the success path; not this slice's.
6. **Success path byte-for-byte unchanged.** 36 cases (3 rule texts x 4 commands x 3 `tool_response`
   shapes; PostToolUse, then Stop, then Stop with `stop_hook_active`), twin projects, main vs branch:
   0 differences; 25 of the outputs were non-empty.
7. **No secret echo.** 14 token shapes built at runtime (support.tokens), each in 4 `error` shapes
   (after, before and on the `saved` line, in an `npm ERR!` line, also in the command), main and
   branch: the needle never appears in the hook output or in Stop.
8. **Tests can fail.** On main's code the 4 positive tests fail and the 5 spoofs pass. Executor's
   mutation (session check) kills the other-session spoof. Mine, prediction written first: drop
   `is_save_command` from remember's failure handler; predicted exactly
   `test_text_without_a_save_command_changes_nothing` failing, 1 of 9; observed exactly that.
   Reverted; `git status --porcelain` and `git diff HEAD` empty. The failed-add, unknown-id and echoed
   spoofs are each guarded by two conditions (store lookup and session), so no single-line mutation
   kills them; reasoned, not run.
9. **Gates:** `python3 -B tests/run_parallel.py` 1348 tests, 0 failures, 2 skipped. `./check` not
   re-run by the reviewer. That `error` holds the command's stdout is still unverified without a live
   run, as the audit says.
