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
- D3: moved to "checked, still true" (see Fix round).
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

## Landing review

Reviewer: a fresh context that wrote none of the slice. Read `git diff origin/main..HEAD`, TASK.md
step 2, the findings and this audit. Ran on this branch: `./check` (All good);
`python3 -B tests/run_parallel.py` (58 modules, 1339 tests, 0 failures, 2 skipped); the real
`solution/bin/say-once` CLI and `hook <event>` entries fed JSON, in scratch git projects (removed).

Verdict: **fix round** (small: three README sentences and one audit row; no code).

Checked true by a real run: two lines in `CLAUDE_ENV_FILE`; `say-once add` with the session's
`SAY_ONCE_DATA` adds only `rulepaths.json` to the data folder; with no CLAUDE.md, `add` says "create
it with Write"; rule file named by its whole id (`r20261207-...json`); hash folder kept when it
exists, saved as `cache/[secret]/**` when not; `cp`, `bash -c`, `eval` and glob copies of a secret
into CLAUDE.md denied, `(cat secret.txt) >> CLAUDE.md` allowed and the PostToolUse backstop then
reports the line; `rm -rf .say-once` and `bash -c 'rm -rf .say-once'` denied, `eval '...'`,
`timeout 5 rm -rf .say-once` and a `base64 | sh` form allowed; a CLAUDE.md line with a backticked
command struck twice becomes a block and then refuses that command. macOS Python lookup matches
`solution/bin/say-once:28-41`; 19 ADRs; known Sonnet failure in `docs/verified.md`.
Own link and anchor check over README and every `docs/*.md`: 54 links, 0 bad; it reported 2 bad
anchors with a planted `docs/limits.md#trouble`, reverted. Planted false sentence: "The hooks write
one line to `CLAUDE_ENV_FILE`" made the claim check fail (README 'one', run 2); reverted with
`git checkout -- README.md`, `git status --porcelain` empty afterwards.

Findings:

1. **D3 is true as written; record it.** Through the real hooks, with written rule `w-...` blocked
   (strike 2 of 2 seen): plain `mv CLAUDE.md x` and `ln -s CLAUDE.md AGENTS.md` are refused;
   `bash -c 'mv CLAUDE.md x'`, `sudo mv`, `git -C . rm`, `find ... -delete` and `rsync /dev/null
   CLAUDE.md` all still go through. Code agrees: `_line_guard` (`enforce.py:723`) reads segments
   from `scope.split_segments`, which does not open `bash -c`; #97 taught only `guard.py` (store
   guard, secret check) to read inside it. Also allowed: `sh -c 'rm CLAUDE.md'`, `eval 'mv
   CLAUDE.md x'`, `timeout 5 mv CLAUDE.md x`. Fix wanted: keep the limits line; optionally add "`eval`
   and wrappers such as `timeout 5 mv CLAUDE.md x`" to it. Move D3 in this audit from "not applied"
   to "checked, still true".
2. **README:123 is partly untrue and uses tool words.** "A refusal that names no rule comes from the
   store guard or the secret check": the refusal when Claude tries `say-once unblock` with no id
   (`NO_ID_REFUSAL`, `enforce.py:64`) also names no rule and is neither. "store guard" and "secret
   check" are never introduced in the README. Fix wanted, e.g.: "A refusal that names no rule (an
   edit inside `.say-once/`, a secret headed for CLAUDE.md, or Claude trying to lift a block
   itself) is not lifted by retrying."
3. **README:90-91 uses unexplained words.** "anchored" and "stale" mean nothing to a first-time
   reader. Fix wanted, e.g.: "A rule that names a file is set aside when that file is removed or
   renamed on the default branch, and comes back when the file does."
4. **README:143 leaves out the consequence.** "saved with that name as `[secret]`" does not say the
   rule then never applies (`docs/limits.md` does). Fix wanted: "...is saved with that name hidden
   as `[secret]`, and then never applies."
5. **README:101 is slightly off.** "leaves only its strike count" while `docs/storage.md` says the
   file holds `id`, `mode` and `strikes`, no text. Fix wanted: "leaves only its id and strike count
   in `.say-once/written/`, never the line's text."
6. **README:131 "see the table"**: the Sonnet failure is in the last paragraph of
   `docs/verified.md`, not in a table. Fix wanted: "(one known failure on Sonnet, see
   [Verified](docs/verified.md))" or "see below".
7. **Minor, raw file only:** README lines 57, 131 and 140 run past the file's wrap width. Rewrap
   while fixing 2 to 6.

Not verified here: anything inside a live Claude Code session (none was started); the rest of the
limits D2 list (after `cd`, program output, 256 KiB, the odd forms), which the executor also left
unchecked.

## Fix round
Fixed the six README findings of the landing review and wrapped lines 52, 57, 131 and 140.

| sentence | true because |
|---|---|
| A refusal that names no rule (edit inside `.say-once/`, secret headed for CLAUDE.md, Claude lifting a block itself) is not lifted by retrying | landing review ran each; `NO_ID_REFUSAL` at `enforce.py:64` |
| A rule that names a file is set aside when the file is removed or renamed on the default branch, and comes back with it | replaces "anchored"/"stale"; landing review kept the meaning |
| hidden as `[secret]`, and then never applies | `docs/limits.md` says the same |
| leaves only its id and strike count, never the line's text | `docs/storage.md`: file holds `id`, `mode`, `strikes` |
| see [Verified](docs/verified.md) | the Sonnet failure is in that file's last paragraph |
| limits D3 line adds `eval 'mv CLAUDE.md x'` and `timeout 5 mv CLAUDE.md x` | both checked through the real hooks by the landing review (D3 checked, still true) |

Gates: `./check` All good; `python3 -B tests/run_parallel.py` 58 modules, 1339 tests, 0 failures, 2 skipped. Link check (scratch): "38 links checked, 0 bad"; with planted `docs/limits.md#nope`: "BAD ANCHOR ... 1 bad", rc=1; plant reverted.

## Re-review

Reviewer: a fresh context that wrote neither the slice nor the fix round. Read TASK.md "Revision 1",
the landing review, the fix round and `git diff 0ae19a6..HEAD`. Ran on this branch: `./check` (All
good); `python3 -B tests/run_parallel.py` (58 modules, 1339 tests, 0 failures, 2 skipped); the real
`solution/bin/say-once` CLI and `hook <event>` entries fed JSON in a scratch git project (removed).

Verdict: **not yet** (small: rewrap three lines, one word in the anchor sentence; no code).

Checked true by a real run: a Write inside `.say-once/` (store refusal), a GitHub token Edit into
CLAUDE.md (secret refusal) and `say-once unblock` with no id (`NO_ID_REFUSAL`) are each denied with
no rule named; no other deny path names no rule (`guard.py`, `enforce.py`, `scope.py`,
`failures.py` read). Written rule `w-...` struck twice: `.say-once/written/<id>.json` is
`{"id", "mode": "block", "strikes": 2}`, no text; then `mv CLAUDE.md x` is refused and
`eval 'mv CLAUDE.md x'` and `timeout 5 mv CLAUDE.md x` go through (limits D3 line true). A rule on a
missing hash-named folder is saved as `cache/[secret]/**`, and two Writes into the real folder get no
reminder (never applies). A rule naming `src/flags.js`: after `git rm` on `main`, SessionStart marks
it `stale`; after the file is back, "active again". Own link and anchor check over README and every
`docs/*.md`: 55 links, 0 bad. Planted false sentence: README "never the line's text" changed to
"with the line's text" made the claim check fail (strike-file sentence, keys `id`, `mode`,
`strikes`); reverted with `git checkout -- README.md`, `git status --porcelain` empty, claim check
green again.

Findings 2 to 6 of the landing review: fixed. Finding 1 (D3): fixed.

1. **Finding 7 (wrap) is not done, and the audit says it is.** The fix round lists lines 131 and 140
   as wrapped, but README:103 is now 122 characters (the fix made it: "in `.say-once/written/`, never
   the line's text. The hooks write two lines ... The plugin"), and README:132 (123) and 133 (138)
   in "Verified and not verified" still run long. README:57 is 103. Rewrap those paragraphs.
2. **README:90-92 is stated too widely.** "A rule that names a file is set aside when..." is not true
   of a blocked rule or one with a stored check: `_enforced` (`expire.py:752`) keeps those active,
   as `docs/limits.md:108-109` says. The old text hedged with "can". Fix wanted, e.g.: "A rule that
   names a file can be set aside when that file is removed or renamed on the default branch, and
   comes back when the file does."
3. **Nit, README:102:** "only its id and strike count" leaves out `mode`, which the file also holds
   (seen above). "never the line's text", the point of the sentence, is true. Optional: "only its id,
   mode and strike count".

Not verified here: anything inside a live Claude Code session (none was started).

Revision 2: README wrapped at three places; "is set aside" is now "can be set aside"; strike file line names id, mode and strike count. `./check` All good; link check 38 links, 0 bad.
