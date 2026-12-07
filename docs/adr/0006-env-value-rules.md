# 0006. Which `.env` values are redacted

**Status:** Accepted, 2026-12-04, by the owner. One narrowing (key parts as suffixes) by the
author while the owner was away, same day.

## Context

Redacting every `.env` value would turn `true`, `3000` or a database name into `[secret]` all
over the rules. Skipping short values would let a short real password through. Values are read
in memory at write time and never stored.

## Decision

- Under a key that looks secret (KEY, SECRET, TOKEN, PASS, PWD, AUTH, CREDENTIAL, PRIVATE, SALT,
  COOKIE, SESSION, DSN), or when the value is a URL with credentials: always redacted.
- Under any other key: kept only when clearly harmless (true/false, a number, a port, a short
  letters-only word); otherwise redacted.
- `true`/`false` and numbers of 1-3 digits are harmless even under a secret-looking key.
- Values under 4 characters are matched as whole words only.
- Matching is exact, in raw, URL-quoted, base64 and hex forms.

## Alternatives considered

- A length cut-off for every key (critique S6): lets a short password through.
- Redact every value: the S8 red team raises this for plain words; it is an open question to the
  owner (`plan/waiting-for-paulo.md`), not decided.

## Consequences

- A short value glued to other letters (`DB_PASS=x7k` inside `PINx7k`) is not redacted: the
  owner's accepted trade (`plan/hardening.md`).
- Matches the code (`secrets.py`: `_HARMLESS_VALUE`, `_ALWAYS_HARMLESS`, `_SHORT_VALUE = 4`) with
  two narrowings the record lists elsewhere: short suffix words (PW, PIN, PAT, SEED and others)
  mark a key secret only as its last part, and a letters-only value under 6 characters under such
  a suffix-only key is not matched ("secrets-instr fix round: false positives (revision 3)"). A
  "short letters-only word" is up to 16 letters in the code.

## Decided in

- `plan/slices.md`, "Owner decisions (2026-12-04)", the `.env` values line and its two
  follow-ups (commits f44024e and 8a33718, PR #1).
- `plan/critique.md`, Q3 S6.
- `plan/slices.md`, "Decided while Paulo was away", "secrets-instr fix round" (PR #18).
