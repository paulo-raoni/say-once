# S8 lane "readme-3": bring the README up to what landed this evening

Read this file first; it is the only source of truth. Planner: Opus 5.5, on main (read `git log -1`).
Source: `plan/slices.md`, "Owner answers and the order to the freeze": whatever has not landed by
the freeze is listed in the known limits. Plus the README nit from the readme-2 review
(`storewatch.json`).

## Setup
- Branch `docs/s8-readme-3`, worktree `.worktrees/readme-3`, from main. This file is copied to the
  worktree root. Audit: `plan/s8/readme-3/audit.md`, committed, with the model recorded.
- Owns: `README.md` only, with no code and no tests. Never use `git stash`. Another lane
  (auto-anchor) may land while you work. Before finishing, merge origin/main in (never rebase) and
  re-check what it changed.

## What changed on main since the README landed (PRs #59-#60)

Read each PR's diff and audit before writing anything about it:
- #65: the nested-secret fix. `config: DB_PASSWORD=...`, `env:GITHUB_TOKEN=...` and URL query
  tokens are now scrubbed. Remove that known limit, and add the lane's own limits from its audit.
- #64: `add --said-by` (credit another person).
- #67: a failed relative import gets the "does not work here" nudge.
- #68: the git-tag end (a text condition naming a tag ends the rule when the tag exists), with its
  known limits from its audit.
- #69 and #70: `say-once status` and `/say-once:status`, already in the README; check every line
  that mentions them.
- Cut and still a limit: a rule's own exact command is still refused once on first use, even when
  the rule recommends it (part B of #67 was cut). Check that the README says this truly.
- The status lane's follow-ups, as limits:
  - the screen does not flag a missing root or unreadable rule files;
  - a short `.env` value equal to a phrase of the plugin's own text can show unredacted in non-rule
    output.
- The nit: the data-folder sentence reads as if session state held `storewatch.json`.

## Claim table and gates
- In the audit, a table ties every changed sentence to code, a test or an audit line.
- `./check` passes.
- Every `say-once` example you add runs in a scratch project; record its output.
- Relative links resolve.
- Conventional Commit, no attribution, a clean tree, and no push.
- Aim for 40 minutes: the freeze is 22:00 UTC.
