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
