# Seen and dupes: flag a rule saved twice; no refusal right after saving (branch `fix/s8-seen-and-dupes`)

From `plan/s8/grading-4-triage.md` (main checkout, read-only), findings 5 and 10 and slice B; they
are grading-3 items 3 and 4 (`plan/s8/grading-3-triage.md`), which #103 left out.

1. Duplicates across scope spellings: `src` vs `src/` vs `src/**`, and the same text saved with a
   keyword scope and then a path scope. `add` names the older rule as overlapping or nearly the same,
   and `tidy` reports the repeat. Normalise paths with `scope.normalize_pattern(p, root)` (read it;
   do not edit scope.py) where scopes are compared (`tidy._scope_key` and the overlap check `add`
   uses). Do not merge or delete anything automatically.
2. Same session, no first-use refusal: when the session that saved a scoped rule then works in its
   scope, the rule counts as already shown in that session (the save is seen by the save watcher in
   `remember.py`, including the failure path #103 added). Another session is refused once as before.
   Read how "shown" marks are kept (`scope.SHOWN`, the session file) and reuse that; do not edit
   scope.py. Keep this part in its own commit (the owner may drop it).
- Exit: (i) `add --path src` after the same text with `--path src/` prints the older rule under
  overlapping scope, and `tidy` reports the repeat; (ii) `add --path src/` after a `--keyword export`
  rule with the same text names the older rule; (iii) in the session that saved a `src/utils/**`
  rule, a PreToolUse Edit in `src/utils` is not denied, while another session is denied once. New
  tests for each, made to fail first (show the failure in the audit).
- Files: `remember.py`, `store.py`, `tidy.py`, a new test file. Not scope.py, cli.py, guard.py,
  enforce.py.
- Gates: the suite, `./check`. Commits `fix: flag a rule saved twice under another scope spelling`
  and `fix: no first-use refusal in the session that saved the rule`. Audit at
  `plan/s8/seen-and-dupes/audit.md` in the worktree, committed. Clean tree; no push.

---

## Revision 1 (author, after `/home/raoni/projects/say-once/plan/s8/grading-4-critique.md`: accept with changes; this section wins over the task above)

Apply every "seen-and-dupes" finding in the critique:
- No `store -> scope` import (a cycle `test_s8_cli_and_cycles` catches). Add a public path-key helper
  in `store.py` and use it in both `store.overlapping` and `tidy._scope_key`.
- Exit (ii) comes from `tidy.new_rule_hits` (the hook after every `say-once add`), not from `add`
  (`remember -> tidy` is a cycle) and not by widening `tidy.compare` (`test_tidy.py:103` must stay
  as it is). Test it with the grader's real near pair from `plan/s8/blind-grading-4.md` (B13), not
  identical text.
- Part 2: write the success path in `remember.on_PostToolUse` to read the saved id (today only the
  failure path does); set the existing "shown" key with the session check; do not call
  `usage.record`. Add a test that after a compaction (`COMPACT_RESETS`) the first in-scope edit in
  that session is refused once again.
- State in the audit the side effect: a check-backed rule broken right after its save gets a strike
  instead of a refusal.
- Files: `remember.py`, `store.py`, `tidy.py`, `docs/how-it-works.md` (one line where it describes
  the first-use refusal), a new test file. The ADR 0009 line is the author's.
