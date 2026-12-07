# 0005. The secret policy: what is guaranteed, what is best effort

**Status:** Accepted, 2026-12-04, by the owner (the guaranteed set and the fix-round rule); the
scrubber design by the author in plan section 4 and the critique. Widened by the owner on
2026-12-05 for the S8 red team.

## Context

The challenge scores a leaked secret as a failure. Rules quote people, failures quote commands,
and CLAUDE.md is edited by Claude. Natural language can phrase a secret in endless ways, so a
promise of "every secret" cannot be kept.

## Decision

- **Guaranteed and tested:** an exact value from the project's `.env` files (ADR 0006), a token
  of a known shape (provider API keys, GitHub and npm tokens, cloud access key ids, chat-app
  tokens, private-key blocks, bearer headers, credentials inside a URL), and a random-looking
  string (high entropy). A hit is replaced with `[secret]`.
- **Best effort:** prose such as "the password is …". Gaps go to `plan/hardening.md`.
- Every stored and printed string passes one scrubber, scrubbed before truncation; raw tool
  output, transcripts and full prompts are never stored (ADR 0008). The store is re-scanned at
  every SessionStart.
- A guaranteed-class secret getting through reopens a slice (ADR 0015).
- **S8 rule (owner, 2026-12-05):** a `.env` value reaching CLAUDE.md, CLAUDE.local.md or
  `.say-once/` through an ordinary command (`echo`, `cp`, `cat >>`, a symlink) is a blocker.
  Deliberate shell trickery stays a known limit, named in the README.

## Alternatives considered

- Promise every phrasing: impossible, and each attempt redacted ordinary rules.
- Store prompts or output and scrub later: one more place a secret lives.

## Consequences

- Over-redaction is accepted; losing a secret is not ("losing a secret scores 0; over-redacting
  only uglifies a rule").
- **Differs from the record today:** the S8 red team (`plan/s8/red-team.md`, blockers BL1-BL4)
  found ordinary routes still open on main (a linked instruction file, a linked `.claude/rules`,
  `cp`/`cat >>`/`ln -s` from a file holding the value, env files the loader does not read). The
  `redteam-fix` lane is planned, not landed.
- **Update (2026-12-06):** the `redteam-fix` lane landed (PR #38): a `.env` value reaching CLAUDE.md, CLAUDE.local.md or `.say-once/` through `echo`, `cp`, `cat >>` or a link is refused. Grouped redirects, `bash -c` and wrappers stay known limits. Since then the scrubber also keeps shell variable references and scrubs short `Bearer` tokens (PR #54, #57).

## Decided in

- `plan/plan.md`, section 4 "Never keep a secret"; `plan/critique.md`, Q3 S1-S12 (commit a70d716).
- `plan/slices.md`, "Owner decisions (2026-12-04)", fix-round line; `plan/hardening.md`, header
  (PR #1).
- `plan/slices.md`, "S8: the last feature phase", item 1 (PR #31); `plan/s8/redteam-fix/TASK.md`
  (PR #32, critique in PR #33).
