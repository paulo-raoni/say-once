# 0007. Commit hashes stay redacted unless git confirms a commit

**Status:** Accepted, 2026-12-05 (about 23:50 UTC), by the owner.

## Context

The random-looking-string rule (ADR 0005) redacts commit hashes and long ids in rule text, so a
rule such as "keep the fix from commit …" loses its hash. The S1 review raised it (finding 9);
loosening entropy weakens the guard, so the author parked it for the owner instead of deciding.

## Decision

Keep redacting, except a hash that `git cat-file -e <hash>^{commit}` confirms is a commit in this
project's repository. Everything else that is redacted today stays redacted.

## Alternatives considered

- Keep every hex run redacted: safe, but rules that name a commit become useless.
- Let every hex run of hash length through: a hex-shaped secret would pass.

## Consequences

- A hash survives only when it is provably a commit here, so a random hex secret is still caught.
- Needs git; without git every hash stays redacted.
- **Not built yet:** `secrets.py` has no such exception today. The S8 `decisions` lane
  (`plan/s8/decisions/TASK.md`, item B) builds it; it was planned, not landed, when this ADR was
  written.
- **Update (2026-12-06):** built in PR #41 (`secrets.py`, `_commit_check`): a hash that git confirms as a commit of this repository stays readable, and git is told never to fetch a missing object.

## Decided in

- `plan/slices.md`, "Owner decisions (2026-12-05, about 23:50 UTC)", "Commit hashes" (PR #31).
- `plan/slices.md`, S6, "Carried from the S1 review" (finding 9 parked for the owner).
- `plan/s8/decisions/TASK.md` and `critique.md` (PR #32, critique in PR #33).
