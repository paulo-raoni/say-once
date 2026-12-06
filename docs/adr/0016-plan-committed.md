# 0016. `plan/` is committed, task and audit files included

**Status:** Accepted, 2026-12-04, by the owner. It overrides the owner's own global rule that task
and audit files stay out of git, for this repository only.

## Context

The owner's standing workflow keeps task and audit files gitignored and deletes an audit once it
is reviewed. For a hackathon entry the process is part of what is judged: how the plugin was
designed, critiqued, built and reviewed.

## Decision

- `plan/` is committed: the plan, the critiques, every task file (`plan/sN/TASK.md`), every audit
  and its review.
- An audit is kept, not deleted; the reviewer appends a `## Review` section, which is the receipt.
- Task files are named `TASK.md`, because "task-" followed by a long name matches `./check`'s
  API-key pattern.
- Every plan file and work-log entry is checked against `./check`'s secret patterns before it
  lands.

## Alternatives considered

- The global rule (gitignored, audit deleted on review): leaves no trace of the process.

## Consequences

- The whole decision trail is in git, which is what these ADRs point to.
- Plan text must never quote a secret-shaped example; secret shapes are described in words.

## Decided in

- `plan/slices.md`, "Owner decisions (2026-12-04)", "`plan/` is committed" and the `./check`
  line (commit a70d716).
- `plan/slices.md`, "Process for this repo".
