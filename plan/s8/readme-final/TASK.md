
---

## Step 2: the edit (author, from `audit-findings.md`; this section wins)

Executor: Sonnet. Branch `docs/s8-readme-final`, worktree `.worktrees/readme-final`, from main.
Apply every finding in `/home/raoni/projects/say-once/plan/s8/readme-final/audit-findings.md` (main
checkout, read-only) to `README.md`, `docs/limits.md` and `docs/design.md`: the 16 README findings
and the 4 in the linked docs. The README stays the same shape and length within about ten lines;
plain words, no new sections unless a finding needs one. Every changed or added sentence is checked
against the code or a test on this branch: write a table in the audit (sentence, file:line or test
that makes it true). Counts (tests) are read from a run of `python3 -B tests/run_parallel.py` on this
branch, not copied. Native Windows lines are not touched. Copy the findings file into the branch as
`plan/s8/readme-final/audit-findings.md` in the same commit as the audit.
Gates: `./check`; `python3 -B tests/run_parallel.py`; every relative link and `#anchor` in the three
files resolves (write a small check in scratch, run it, show its output in the audit, watch it fail
on a planted broken link). Commit `docs: bring the README up to date with main`; audit
`plan/s8/readme-final/audit.md`; clean tree; do not push. Visible result: the changed README
sections pasted as rendered text into the audit.

---

## Revision 1: the fix round (author, after the landing review in the audit; this section wins)

Read "## Landing review" in `plan/s8/readme-final/audit.md` and fix its six README findings:
README:123 (every refusal that names no rule, and plain words instead of "store guard" and "secret
check"); "anchored" and "stale" said plainly; the `[secret]` line says the rule then never applies;
README:101 says what the strike file holds; "see the table" points to the right place in
docs/verified.md; wrap the three long lines. In `docs/limits.md`, keep the D3 line and add `eval` and
`timeout 5 mv CLAUDE.md x` to it (the review checked both through the real hooks). Same gates;
add "## Fix round" to the audit; commit, clean tree, no push. Scratch only in
`/tmp/claude-1000/s/210135349012/scratchpad/readme-fix/`; remove only that subfolder.

---

## Revision 2 (author, after the re-review; this section wins)

From "## Re-review" in the audit: wrap README:103, 132 and 133 to the file's width (no wording
change); README:90-92 "is set aside" becomes "can be set aside" (a blocked rule, or one with a stored
check, stays active: `expire.py:752`); README:102 names `mode` among what the strike file holds.
Nothing else. `./check`, the link check; one line in "## Fix round"; commit
`docs: wrap and tighten three README lines`; clean tree; no push. No scratch needed.
