# Refusal wording: say a first-use refusal is a reminder, not a block (branch `fix/s8-refusal-wording`)

From `plan/s8/grading-4-triage.md` (main checkout, read-only), finding 1 and slice A. Sonnet read a
scoped rule's first-use refusal before `npm test` ("... Retry if your change follows it.") as a hard
block and never ran the suite. Behaviour stays exactly as it is (ADR 0009; the owner ruled on it):
only the end of the message changes so Claude knows the next identical call goes through.

- Change only the closing sentence of `scope.refusal_line` so it says plainly this is a one-time
  reminder, not a block, and that making the same call again is allowed if the change follows the
  rule. Keep it short; keep the rule text, why, who, date and id exactly as now.
- Update the test that pins that text (`tests/test_scope.py` around line 182) to the new wording, and
  any other test or doc that quotes the old closing sentence (grep for "Retry if your change follows
  it" in tests/, docs/, README.md, solution/, plan/look-windows.md excluded). The assertions stay as
  strict as now (exact text), only the expected string changes.
- Exit: `say-once hook PreToolUse` for `npm test` under a `--command "npm test"` rule prints a deny
  whose reason says it is a one-time reminder and to make the call again; the retry prints nothing.
  Show both outputs in the audit.
- Gates: the suite, `./check`. Commit `fix: say a first-use refusal is a reminder, not a block`.
  Audit at `plan/s8/refusal-wording/audit.md` in the worktree, committed. Clean tree; no push.

---

## Revision 1 (author, after `/home/raoni/projects/say-once/plan/s8/grading-4-critique.md`: accept with changes; this section wins)

Apply the critique's "refusal-wording" findings. The new closing sentence is exactly: "This is a
reminder, not a block: if your call follows the rule, make it again and it goes through." (every word
is already plugin wording; "one-time" is not, so do not use it). Also update
`tests/test_enforce.py` around line 164 (`assertNotIn("Retry")`) so it checks the new wording
("not a block") and stays a real check.
