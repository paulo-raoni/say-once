# S8 lane "adr": audit

Model: Opus 5.5 (claude-opus-5-5). Branch `docs/adr`, from main at 121e21e. Documentation only;
no code changed, nothing new decided. Not pushed.

## What was written

`docs/adr/README.md` (index) and 17 ADRs:

| ADR | Decision | Decided by |
|---|---|---|
| 0001 | No model calls, no network calls | author (design); owner kept it in the S8 README item |
| 0002 | Python 3.9 stdlib runtime over Node, bash, perl | author (design, after the planning draft) |
| 0003 | One JSON file per rule in `.say-once/`, committed | author (layout); owner (committed) |
| 0004 | Hooks notice, Claude writes, one guarded write path | author (design and critique) |
| 0005 | Secret policy: guaranteed classes, prose best effort, S8 blocker rule | owner, with the author's scrubber design |
| 0006 | `.env` value rules and harmless exceptions | owner; one narrowing by the author while away |
| 0007 | Commit hashes redacted unless git confirms a commit | owner, 2026-12-05 |
| 0008 | Failures keep the signature only, never output | author (design and critique) |
| 0009 | Refuse once, narrowly; "use X" amendment | owner, 2026-12-04 and 2026-12-05 |
| 0010 | Remind, two strikes block, only the person lifts | author (design, S4); owner extended in S8 |
| 0011 | Stop backstop at most once per turn | owner, 2026-12-04; confirmed 2026-12-05 |
| 0012 | The plugin never rewrites CLAUDE.md itself; never leads to the global one | author; confirmed and extended by owner 2026-12-05 |
| 0013 | Scoped rules only in `.say-once/`, not `.claude/rules` | author (plan section 8); recorded as owner decision |
| 0014 | Allow-list guard over deny patterns (the hardening lesson) | author while the owner was away; PATH limit by owner |
| 0015 | One fix round per slice | owner, 2026-12-04 |
| 0016 | `plan/` committed, task and audit files included | owner, 2026-12-04 |
| 0017 | Merge commits only; never squash, rebase or force-push | owner (and the challenge brief) |

Each ADR's "Decided in" names files, sections, and the commit or pull request found with
`git blame` and `git log --merges`. Lines from commit a70d716 landed on main directly, before the
first pull request, so they carry a commit, not a PR number.

## Where the code disagrees with a recorded decision (checked against main at 121e21e)

1. ADR 0002: the S7 item "without Python, CLI calls print one line and exit 1" is not built;
   `bin/say-once` exits 0 silently for CLI calls too.
2. ADR 0005: the S8 red team's blockers BL1-BL4 (ordinary routes for a `.env` value into an
   instruction file) are open on main; the `redteam-fix` lane is planned, not landed.
3. ADR 0006: the code narrows the owner's rule: short suffix words (PW, PIN, PAT, SEED and others)
   mark a key secret only as its last part, and a letters-only value under 6 characters under such
   a key is not matched. Recorded as an author decision while the owner was away (secrets-instr
   revision 3), but it differs from the owner's line "always redacted under a key that looks
   secret". "Short letters-only word" is up to 16 letters in the code.
4. ADR 0007: the commit-hash exception is not built; the S8 `decisions` lane (item B) builds it.
5. ADR 0009: the "use X, not Y allows X" amendment is not built; a command that follows the rule
   is still refused once (S8 `decisions` lane, item A).
6. ADR 0010: command rules get no check at `add`, so the hook never strikes them by itself, against
   the owner's S8 "strikes without a complaint" (S8 `job6` lane).
7. ADR 0012: `remember.py` still prints "This rule is global, so it belongs in CLAUDE.md", which can
   read as the person's global file (S8 `job6` lane).

## Not traced to a source

- Rust as a runtime alternative: no record discusses it. ADR 0002 lists only the alternatives the
  records name (Node, bash without jq, perl) and says so.
- The owner's request also named "Python stdlib over Node or Rust"; that phrasing is the owner's
  message to this lane, not a record.

## Gates

- `./check`: all PASS, no FAIL, run with the ADRs staged and again after this audit.
- Every ADR describes secret shapes in words; no literal token prefix or private-key header.
