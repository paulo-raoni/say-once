# Hardening backlog (handled in S7)

Edge cases found after a slice's single fix round, by the owner's rule in `plan/slices.md`.
Guaranteed and tested since S1: exact `.env` values, known token shapes, random-looking strings.
Natural-language phrasings are best effort and will never be complete.

| From | Item |
|---|---|
| S1 review of fixes, finding 10 | A short secret `.env` value glued to other letters or digits (`PINx7k` with `DB_PASS=x7k`) is not redacted; whole-word matching under 4 characters is the owner's accepted trade. |
| S1 review of fixes (carried by the S1 executor) | Phrasings still not caught: "api key (X)", `--password X`, `mysql -pX`, `Bearer X` with under 20 characters, `user:X@host` without a scheme. |
| S1 revision 5 | E2E flakiness: of three runs, one errored with no captured cause and one failed because haiku saved the rule without `--why`. The e2e test should record the failing session's last lines on failure, and the skill/protocol may need to insist on `--why`. |
