# Audit: README final pass, step 2

Branch `docs/s8-readme-final`. README 154 to 163 lines. Findings applied from `audit-findings.md`.

## Gates
- `./check`: All good. `python3 -B tests/run_parallel.py`: 58 modules, 1339 tests, 0 failures, 0 errors, 2 skipped (the 1,339 in the README comes from this run).
- Link check (scratch script, every relative link and `#anchor` in README, limits, design): "37 links checked, 0 bad". With a planted `docs/limits.md#nope` in README: "BAD ANCHOR README.md docs/limits.md#nope ... 1 bad", exit 1. Plant reverted.

## Sentence table
| Sentence | Made true by |
|---|---|
| Troubleshooting link now `docs/limits.md#troubleshooting` (M1) | docs/limits.md "Troubleshooting" section; link check |
| `.say-once/rules/<id>.json` (such as `r20261207-b47703.json`) (C1) | id form seen in the findings run; storage.md rule file name |
| "Run `/say-once:rules` to see" (C2) | step 1 ran `/say-once:status` |
| anchored rule "can go stale when that file leaves the default branch" (S3) | docs/limits.md Anchors (lines ~97-110); "can", because a rule with a check or strike is never marked stale |
| written lines in CLAUDE.md enforced without saving (M2) | docs/how-it-works.md:65-70 |
| hooks keep state in the data folder; `say-once` adds `rulepaths.json` (U3) | docs/storage.md:12 table row |
| struck written line leaves only its strike count in `.say-once/written/` | docs/storage.md:10 table row. Added by me: the finding said keep "Nothing else is written", which is untrue next to this file |
| two lines to `CLAUDE_ENV_FILE` (U2) | solution/lib/say_once/main.py:190-197; storage.md:13 |
| Edit (or Write, if there is no CLAUDE.md yet) (C3) | finding's run ("create it with Write"); not re-run |
| shell copy of a secret into CLAUDE.md refused before it runs, disguised one reported after (S1) | re-run in scratch: `cp secret.txt CLAUDE.md`, `cp secr*.txt`, `bash -c '...'`, `eval '...'` denied; `(cat secret.txt) >> CLAUDE.md` allowed; docs/secrets.md guard bullet |
| a found `python3` that crashes shows its own error (M3) | docs/limits.md Troubleshooting, ADR 0019 title; not re-run |
| macOS uses only Homebrew's or Apple's `python3`, not pyenv or conda (M1) | solution/bin/say-once:28-40 (fixed paths on Darwin, PATH lookup only elsewhere) |
| refusal text (U4) | a block needs unblock: README step 4 and verified in findings; store guard and secret check name no rule: re-run, denial messages "rules change only through `say-once`..." and "secret.txt holds what looks like a secret..." |
| "one known failure on Sonnet, see the table" (C4) | docs/verified.md last paragraph (`test_s3_failures`) |
| 1,339 tests (U1) | run above |
| disguised command list with `timeout 5 rm -rf .say-once` (S2) | re-run: `timeout 5 rm -rf .say-once` allowed, `bash -c 'rm -rf .say-once'` denied, `eval 'rm -rf .say-once'` allowed. I dropped "or a variable" from the finding's text; not run |
| nonexistent hash/UUID folder saved as `[secret]` (M4); limits D1 | docs/secrets.md:14-18; findings run |
| Nineteen records (D4) | `ls docs/adr` shows 0001-0019 |
| limits D2: glob and `bash -c` dropped from the not-read list | re-run: `cp secr*.txt CLAUDE.md` and `bash -c 'cp secret.txt CLAUDE.md'` denied; grouping still allowed |
| hero GIF comment removed (C5) | `docs/img/` holds only `.gitkeep` |

## Findings not applied
- D3 (`bash -c 'mv CLAUDE.md x'` in limits "Written rules"): not verified. My scratch attempt could not make a blocked written rule, so that line is left as it is. Needs a real check against #97.
- D2: the rest of that list (after `cd`, program output, 256 KiB, the odd forms) was kept, not re-checked against `plan/status.md`.
- Nothing in the README was found wrong in the findings except the "keep Nothing else is written" point above.

## Visible result: changed README sections as text
```

1. You state a decision, and Claude saves it with who, when and why.
2. say-once brings it back where it applies: at session start for project-wide rules, near the
   files or commands it names for scoped ones.
3. A call that breaks it is a strike; the second strike makes the rule a block.
4. A block refuses every matching call until you type `/say-once:unblock`.
5. The rule ends when its condition is met, or when you forget or supersede it. A rule anchored to a
   file can go stale when that file leaves the default branch.

The diagram is in [How it works](docs/how-it-works.md#a-rules-life).
Lines you already wrote in CLAUDE.md that forbid a backticked command or path are enforced too,
without saving them again.

## What it writes, and where

Rule files go to `.say-once/rules/<id>.json` in the project, one per file, meant to be committed.
The hooks keep their state in the plugin data folder; the `say-once` command adds only

never writes `CLAUDE.md`: it prints a block and Claude applies it with Edit (or Write, if there is no
CLAUDE.md yet). Nothing else is written. Everything, with the rule file fields, is in
[What it writes](docs/storage.md#what-it-writes-and-where).

say-once makes no network calls and no model calls
([Network](docs/storage.md#network)). Secrets are scrubbed before anything is stored or printed. A shell
command that would copy a secret into CLAUDE.md is refused before it runs; a disguised one is
reported right after ([Secrets](docs/secrets.md)).

## Troubleshooting

- **Without Python 3.9+:** hooks and `say-once` do nothing and exit 0 (`say-once status` alone prints
  one line saying so, "say-once is off: Python 3.9+ not found. See Troubleshooting in the README");
  Claude is told "say-once is off" at SessionStart. Install Python 3.9 or later, then start a new
  session. A `python3` that is found but crashes shows its own error; fix or remove it. On macOS only
  Homebrew's or Apple's `python3` is used, not pyenv or conda.
- **`/say-once:rules` never runs:** the plugin may not be enabled; run `claude plugin list`, then
  start a new session.
- **A refusal you did not expect:** the message names the rule and its why. For a first-time
  reminder, if the change follows the rule, retry; the retry goes through. A block stays until
  `/say-once:unblock`. A refusal that names no rule comes from the store guard or the secret check,
  and retrying does not lift it.

All cases are in [Known limits and troubleshooting](docs/limits.md#troubleshooting).

## Verified and not verified

Verified: the shell install forms on Claude Code 2.1.336 and 2.1.337; live end-to-end tests on
Sonnet 5.5 and Opus 5.5 (one known failure on Sonnet, see the table); the fast suite (1,339 tests) in CI on Ubuntu and macOS, Python 3.9 to 3.13;
Linux in WSL2. Not verified: the in-session `/plugin` install forms, an interactive session, live
tests on macOS, native Windows. The full table is in [Verified and not verified](docs/verified.md).

## Limits you will likely hit
```
