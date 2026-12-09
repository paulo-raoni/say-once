# save-seen: a rule saved inside a failing Bash call is still seen (main)

Author: the planning and landing session, Opus 5.5, 2026-12-07. Executor: Sonnet. Source: blind
grading 3, triaged in `/home/raoni/projects/say-once/plan/s8/grading-3-triage.md` (read-only; read "Slice B" and the findings it cites).
Branch `fix/s8-save-seen`, worktree `.worktrees/save-seen`, from main.

What: when `say-once add` runs inside a Bash call that fails overall (another part of it fails),
the plugin sees the save as it does after a successful call: the CLAUDE.md contradiction note is
printed, and the Stop hook does not claim "nothing was saved". Core only: the triage's two
"droppable extras" (first-use refusal of a rule saved this session; `src` vs `src/` duplicates) are
not in this slice. Files per the triage (`remember.py`, `tidy.py`, `expire.py`), nothing else.
Read where the save is detected today and what the PostToolUseFailure payload holds; if detection
depends on a field whose content only a live run shows (the triage names `error` holding stdout),
read the save from the store instead (what was written this session), not from that field, and say
which in the audit.
Exit (visible result): hook runs for a Bash call `say-once add ... ; false` (exit 1) print the
"may contradict line N" note, and Stop stays silent; outputs pasted in the audit.
Tests watched failing on main; existing tests unchanged; mutation with prediction first, revert,
prove nothing remains. Gates: `python3 -B tests/run_parallel.py`, `./check`. Commit
`fix(remember): see a rule saved inside a failing command`; audit `plan/s8/save-seen/audit.md`
committed; clean tree; no push. Scratch only in `/tmp/claude-1000/s/210135349012/scratchpad/save-seen/`.

---

## Revision 1 (author, after `/home/raoni/projects/say-once/plan/s8/grading-3-critique.md`, "save-seen": rework; this section wins over everything above)

Drop the "read the save from the store" fallback: it invents saves. The signal is the same as on the
success path, applied to the failure payload: the Bash command holds a `say-once` save command, AND the
payload's `error` holds the `saved r<id>` line, AND that id exists in the store; for the remember
check only, the stored rule's session id also equals this session's (the store keeps it). Nothing else
counts as a save. Exit, restated: for `say-once add ... ; false` (exit 1) whose output holds
`saved r<id>`, the hooks behave exactly as for the same save in a call that succeeded (the
contradiction note; Stop answers as on the success path, including tidy's "may replace" block when the
rule contradicts CLAUDE.md); and a failing call whose text merely contains "saved r<id>" with no such
rule in the store, or a rule from another session, changes nothing (tests for both spoofs). Read every
other finding for save-seen in the critique and apply it. Say in the audit that `error` holding the
command's stdout is confirmed only by a live run.
