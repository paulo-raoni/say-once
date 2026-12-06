# S8 lane "random-path-line": the README limit for random-looking folder names

Read this file first; it is the only source of truth. Planner: Opus 5.5. Spared the critique under
C-74 (one file, README.md); the review still applies. Must land before 22:00 UTC.

Source, the owner's answer of 2026-12-06 (about 20:40 UTC), quoted: "README line: yes, before 23:00
CET. Word it so a user recognises the case: 'a rule about a path with a long random-looking folder
name (a content hash or UUID) is saved with that folder as [secret] and never matches'."

Facts (investigation, `plan/s8/redact-paths/investigation.md` on main; inlined because a worktree is
a clean checkout): every path field of a saved rule (`--path` scope, `--anchor`, until-path, check
glob, command) is scrubbed before it is stored (`store._scrub_free_text`, store.py:219-246). A path
segment of 24+ characters from `[A-Za-z0-9+_=-]` with a letter and a digit, high entropy, not plain
words joined by `-` or `_`, and not a commit of this repo, is stored as `[secret]`. Scoped rules and
forbid checks about such a folder then never fire; an until-path-gone rule ends at once; an anchor
with `[secret]` is skipped, so a rename is never noticed. Auto anchors on such a path are dropped.
If the random segment is only in the project's own location and the rule's paths are relative, only
the display is affected.

## Setup
Branch `docs/s8-random-path-line`, worktree `.worktrees/random-path-line`, from main. Owns
`README.md` only, plus the audit `plan/s8/random-path-line/audit.md` (model recorded, committed).
Never `git stash`. Do not push.

## Change
In the known limits near the other secret-scrubbing limits (or the existing "[secret]" folder-name
limit added by PR #66, which says it is shown as `[secret]`: extend or replace that one so the two do
not contradict), one item in the owner's wording, adapted only for grammar: a rule about a path with
a long random-looking folder name (a content hash or UUID) is saved with that folder as `[secret]`
and never matches. Add in a few words what "never matches" means (not shown, not enforced, never
marked stale). Check it in a scratch project (a UUID without dashes or a 32-character hash folder; a
dashed UUID's 8-4-4-4-12 parts may be too short to be scrubbed: say which forms are, by running
them). Keep it short. `./check` green, a short claim table, Conventional Commit, no attribution,
clean tree. Aim for 15 minutes.

---

## Revision 1: the fix round (author, after the landing review; this section wins)

Add exactly this sentence before the last sentence of the new limit: "A long name that mixes words and
digits, such as `build-output-folder-2024-final-v2`, can be caught too." Nothing else. `./check`, one
line in the audit, commit, no push.
