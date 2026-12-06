# S8 lane "readme-4": the README after auto-anchor (PR #73)

Read this file first; it is the only source of truth. Planner: Opus 5.5, on main (read `git log -1`).
Spared the critique under C-74 (one file, no outside tool); the code review still applies.

## Setup
- Branch `docs/s8-readme-4`, worktree `.worktrees/readme-4`, from main. Audit:
  `plan/s8/readme-4/audit.md`, committed, model recorded. Owns `README.md` only. Never `git stash`.

## Change
PR #73 landed auto anchoring: `add` without `--anchor` anchors up to 3 existing files its text names,
except for rules that carry a check; a rename or removal on the default branch then gives the stale
line with a likely new place. Read the PR's diff and `plan/s8/auto-anchor/audit.md`, then:
- fix the "Not built" list (README about line 634): stale detection for learned rules is now partly
  built; say exactly what is and is not (rules with a check are not anchored; learning from other
  failures is still not built);
- describe the behaviour where `--anchor` and stale rules are described (job 3 or its limits), and
  the extra "anchored to ..." line of `add` if the README shows `add` output;
- add its limits from the audit (rules with a check never auto-anchored; a stale rule stops being
  shown; one line per moved file at SessionStart, no cap; bare file names only at the root; no git
  gives no new-place hint).
Check every changed sentence against the code and run any example in a scratch project. A claim table
in the audit. `./check` green. Conventional Commit, no attribution, clean tree, no push. Aim for 20
minutes.

---

## Revision 1: the fix round (author, after the landing review in the audit; this section wins)

PR #75 (fix/s8-anchor-block) has landed on main since this lane started. Bring the branch up to date by
merging `origin/main` in (this project never rebases), then fix the README to the landing review and
to PR #75:
1. Rules with a check: auto anchors skip a rule only when a check can be derived when it is saved. A
   rule that later gets a check (a strike) or is in block mode, or one given `--anchor` with
   `--forbid`, keeps its anchor. Since PR #75 such a rule is never marked stale by a rename: it stays
   active and enforced, and the stale line says so. Replace the two sentences the review names
   (finding 2) with this.
2. Add the accepted limit: a rule whose only check is derived from its text, given an explicit
   `--anchor`, with no strikes yet, still goes stale when the file is renamed on the default branch.
   It then stops being shown, and its command check stops.
3. One stale line per rule (naming its first missing file), not per moved file. Reword the 30-file
   figure accordingly, or drop it.
4. Without git a likely new place can still be suggested (a unique file of the same name); the rule
   is not marked stale.
5. A rule comes back to active only when every anchored file exists again.
Check each changed sentence against main's code (after the merge), running what you can in a scratch
project. Update the claim table, run `./check`, append "## Fix round" to the audit, commit, do not
push. This is the one fix round. Aim for 20 minutes.

---

## Revision 2 (author, after the re-review; this section wins)

One word, exactly as the re-review's finding 2 gives it: in the accepted-limit sentence, "whose only
check is derived from its text" becomes "whose only check is a command check derived from its text".
Nothing else. `./check`, one line under "## Fix round" in the audit, commit, no push. The author takes
this beyond the one fix round because landing a false sentence is worse; it is reported to the owner.
