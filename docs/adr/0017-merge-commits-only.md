# 0017. Every slice lands by its own pull request with a merge commit

**Status:** Accepted, 2026-12-04, by the owner. This challenge rule wins over the owner's global
rules (which rebase branches and merge some pull requests by rebase).

## Context

The challenge brief (the starter kit's README, commit 2f0587b) says of the git history: "Keep it
as it is: don't squash, rebase or force-push." Squash or rebase merges also flatten or rewrite
which slice brought which change and when.

## Decision

- Never squash, rebase or force-push in this repository.
- Each slice lands through its own GitHub pull request against main, merged with "Create a merge
  commit" (`--no-ff`), in landing order.
- Commits follow Conventional Commits, the body says why, and no commit or pull request carries
  AI attribution.

## Alternatives considered

- Squash or rebase merges (the owner's default elsewhere): flatten or rewrite history.
- A local `integration` branch while `gh` was missing: decided briefly while the owner was away
  and withdrawn the same evening on the owner's word, once `gh` was installed; it was never
  created.

## Consequences

- Main's history is a chain of merge commits, one per pull request (#1 to #34 when this ADR was
  written), each with its lane's commits intact.
- Landing order is dispatch order (decided while the owner was away, PR #9).

## Decided in

- The challenge brief, "Git history" row (starter commit 2f0587b).
- `plan/slices.md`, "Owner decisions (2026-12-04)", "Git" (commit a70d716).
- `plan/workflow.md`, sections 5 "Git" and 6 "How a lane lands (decided)".
- `plan/slices.md`, "Decided while Paulo was away": "PRs blocked, then unblocked" (PR #1) and
  "Landing order is dispatch order" (PR #9).
