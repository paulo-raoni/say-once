# 0008. A failure keeps the command's signature, never its output

**Status:** Accepted, 2026-12-04, by the author (the planning session), taken from the planning
draft and required by the design critique.

## Context

Job 4 learns from failed commands. A failed command's error text often echoes a URL with
credentials or an auth header, and a command line can start with `NAME=value` assignments that
hold a secret. Plan v1 kept "the first error line".

## Decision

- On a failed command, only a signature is kept: leading `NAME=value` and `export …;` segments
  stripped, a literal prefix of the command, scrubbed. No error text, no output.
- The session state holds only signature hashes and rule ids.
- Claude is told to save how it really works (`say-once add --fails`); next session, the
  known-bad command is refused once with the lesson (ADR 0009).
- A piped test command that exits 0 is detected from its output, but only a signature is kept
  (S3 revision 3, decided by the author while the owner was away).

## Alternatives considered

- Keep the first error line (plan v1): echoes secrets (critique S5).
- Regexes written by Claude from the full command: escaping defeats the scrubber (critique S3).
- Success pairing and cross-session failure surfacing: cut as noisy and as one more place a
  secret could land.

## Consequences

- A lesson is matched by literal prefix: `/usr/local/bin/npm test` is not matched as `npm test`,
  and a plain-word password typed in a command cannot be told apart (both in
  `plan/hardening.md`; the plain word is a known limit by the owner, 2026-12-05).
- Matches the code (`failures.py`: `fails` prefixes, `failed` hashes, refused once).
- **Not complete today:** a piped failing test whose banner falls outside the `tail` window is not
  noticed; the S8 `jobs-2-3` lane closes it (planned, not landed).
- **Update (2026-12-06):** the piped-test gap was closed in PR #42 (`failures.py`): with no names, no runner result and a cut banner, the run's one non-read-only segment is attributed.

## Decided in

- `plan/plan.md`, section 7 ("failures keep the command signature only"), commit a70d716.
- `plan/critique.md`, Q2 (cuts), Q3 S3, S4, S5.
- `plan/slices.md`, S3 and "Decided while Paulo was away" ("S3 output scan brought in before
  review", PR #9); "Owner decisions (2026-12-05, about 23:50 UTC)", "A plain word in a failure
  signature" (PR #31).
