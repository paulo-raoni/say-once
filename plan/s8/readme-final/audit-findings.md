# Final README pass, step 1: audit findings

Auditor: a fresh context that wrote none of the README. Read against main at 484691c.
Method: every README sentence checked against `solution/`, the tests, `docs/verified.md`,
`docs/limits.md`, CI (`.github/workflows/tests.yml`) and the merged PR descriptions (#88 to #97).
Claims about behaviour were run for real: the CLI and the hooks (`bin/say-once hook <event>` fed
JSON on stdin, `CLAUDE_PLUGIN_DATA` pointed at a scratch folder) in a scratch git project, removed
afterwards. The fast suite was run (`python3 -B tests/run_parallel.py`). No Claude Code session was
started, so nothing here verifies behaviour inside a live session. Native Windows lines skipped.

Kinds: untrue 4, stale 3, missing 4, unclear 5, broken link or anchor 0. Plus 4 stale lines in the
linked docs (outside README, listed last because the README sends readers there).

## Untrue

### U1. Test count (README:123)
- Line: "the fast suite (1,171 tests) in CI".
- Wrong: the suite is now 1,339 tests. The 1,171 figure is from before the S8 slices (the only
  other place it appears is `plan/s8/test-runner/critique.md`).
- Evidence: `python3 -B tests/run_parallel.py` on main: "58 modules, 1339 tests, 0 failures, 0
  errors, 2 skipped".
- Change: give the current number, or drop the number ("the fast suite") so it cannot go stale.

### U2. What the SessionStart hook writes to `CLAUDE_ENV_FILE` (README:98)
- Line: "write one line to `CLAUDE_ENV_FILE` at SessionStart".
- Wrong since #92 (redaction b): two lines, `SAY_ONCE_PROJECT` and `SAY_ONCE_DATA`.
- Evidence: `solution/lib/say_once/main.py:190-197`; `docs/storage.md:13` already says "Two lines".
- Change: "two lines".

### U3. "Hooks keep their own state ... Nothing else is written" (README:98-100)
- Wrong since #92: the `say-once` command (`add`, `update`) also writes `rulepaths.json` in the
  project's data folder; not only the hooks write there.
- Evidence: `docs/storage.md:12` and `:57-61`; PR #92 body.
- Change: "The hooks keep their state in the plugin data folder; the `say-once` command adds only
  `rulepaths.json` there." Keep "Nothing else is written".

### U4. "A refusal you did not expect: the message names the rule and its why ... retry; the retry goes through" (README:115-116)
- Wrong for three kinds of refusal a user will meet:
  1. a block: the retry is refused again until `/say-once:unblock` (README:90 says so itself);
  2. the store guard ("rules change only through `say-once` ... never by editing .say-once/
     directly"): names no rule, and a retry is refused again;
  3. the secret check before a Bash command (#96, #97): "secret.txt holds what looks like a secret
     (.env value), and this command would put it into an instruction file ..." names no rule and
     the retry is refused again.
- Evidence: run in the scratch project: hook PreToolUse with `rm -rf .say-once` and with
  `cp secret.txt CLAUDE.md` (secret.txt holding a `.env` value) both denied with the messages
  above; a blocked `generated/**` rule denied on every call. Code: `solution/lib/say_once/guard.py`.
- Change: say the retry passes only for a first-time reminder; a block needs `/say-once:unblock`;
  a refusal that names no rule comes from the store guard or the secret check and is not lifted by
  retrying.

## Stale

### S1. Nothing on the secret check before a Bash command (README:103-105, 127-140)
- Missing since #96 and #97: say-once refuses, before it runs, a Bash command that would copy a
  file holding a secret into CLAUDE.md or another instruction file (including through `bash -c`,
  `sh -c`, `eval` with a literal string, globs in `cp`/`mv`/`install`/`rsync`/`ln` sources,
  `$'...'` quoting). README:104 says only "Secrets are scrubbed before anything is stored or
  printed", which reads as passive scrubbing.
- Evidence: scratch runs: `cp secret.txt CLAUDE.md`, `bash -c 'cp secret.txt CLAUDE.md'`,
  `eval 'cp secret.txt CLAUDE.md'`, `sh -c 'cat secret.txt >> CLAUDE.md'`, `cp secr*.txt
  CLAUDE.md` all denied; `(cat secret.txt) >> CLAUDE.md` allowed (the backstop reports after).
  PR #96 and #97 bodies; `docs/secrets.md:21-41`.
- Change: one sentence after README:104: "A shell command that would copy a secret into CLAUDE.md
  is refused before it runs; a disguised one is reported right after ([Secrets](docs/secrets.md))."

### S2. The guard limit example list (README:132-133)
- Line: "a disguised command (`eval`, `bash -c` with a built string, `base64 | sh`) can get past
  it."
- Not false, but stale in emphasis after #97: a literal `bash -c '...'` is read by both checks,
  and a literal `eval '...'` is read by the secret check (not by the store guard: `eval 'rm -rf
  .say-once'` was allowed in the scratch run, `bash -c 'rm -rf .say-once'` was denied). A reader
  takes "`eval`" as "any eval".
- Evidence: scratch runs above; `docs/limits.md` "The guard and the shell" says "`eval` with any
  string" for the store guard.
- Change: "a disguised command (`eval`, a command built from a string or a variable, `base64 |
  sh`, a wrapper such as `timeout 5 rm -rf .say-once`) can get past it". The `timeout` form was
  allowed in the scratch run and is the most likely-looking bypass a reader would try.

### S3. A rule's end list (README:91)
- Line: "The rule ends when its condition is met, or when you forget or supersede it."
- Missing the anchor end: a rule anchored to a file goes `stale` and stops being shown when the
  file leaves the default branch (`docs/limits.md`, "Anchors"; `say-once add` prints "anchored to
  ... if a file is renamed or removed, the rule is flagged stale"). A user who renames a file and
  loses a rule has no hint from the README.
- Change: add "or goes stale when a file it names is removed".

## Missing (a user would need it)

### M1. Requirements pointer points at a section that does not hold them (README:44-45)
- Line: "details and the other requirements are in [Troubleshooting](#troubleshooting)".
- README's own Troubleshooting has no requirements. The details (on macOS only Homebrew's
  `python3` or Apple's `/usr/bin/python3` with Command Line Tools; a pyenv or conda `python3` is
  not used; on Linux `python3` must be on PATH) are in `docs/limits.md#troubleshooting`, first
  bullet. A macOS user with pyenv only will see "say-once is off" with no README clue.
- Evidence: `solution/bin/say-once:28-40`; `docs/limits.md` Troubleshooting "Needs".
- Change: point to `docs/limits.md#troubleshooting`, or add one Troubleshooting bullet: "On macOS,
  only Homebrew's or Apple's `python3` is used; pyenv and conda are not."

### M2. Written rules: existing CLAUDE.md lines are enforced (nowhere in README)
- say-once reads lines already in CLAUDE.md, `.claude/CLAUDE.md`, CLAUDE.local.md and
  `.claude/rules/*.md` that forbid a backticked command or path ("never", "don't", "avoid", "use
  X, not Y") and strikes and blocks them like saved rules (`w-` ids), with no `say-once add`. A
  first-time user will be refused on a line they never saved through say-once.
- Evidence: `docs/how-it-works.md:65-70`; `solution/lib/say_once/written.py`; the skill
  (`solution/skills/say-once/SKILL.md:81`) tells Claude not to save such lines again.
- Change: one line in "A rule's life" or the six jobs: "Lines you already wrote in CLAUDE.md that
  forbid a backticked command or path are enforced too, without saving them again."

### M3. A python3 that crashes on start (README:109-112)
- Since #91, an executable `python3` that crashes before the entry runs shows its own error
  instead of "say-once is off", and is not skipped for the next candidate (hooks still exit 0).
  README Troubleshooting implies every Python problem gives "say-once is off".
- Evidence: PR #91 body ("Changed, on purpose"); `docs/limits.md` Troubleshooting; ADR 0019.
- Change: add to the Python bullet: "A `python3` that is found but crashes shows its own error;
  fix or remove it."

### M4. Hash-named folders (redaction a and b), README silent
- #88 and #92: a rule path with a long random-looking folder name (hash, UUID) is kept when the
  folder exists in the project, or when say-once wrote that path itself on this machine; otherwise
  it is saved or rescanned as `[secret]` and never matches. A teammate on another machine with the
  folder gone sees it redacted. Low priority for the README; it matters more that
  `docs/limits.md` is right (D1).
- Evidence: scratch run: `--path 'build/3f25.../**'` with the folder present kept as written;
  `--path 'cache/9a8b.../**'` with no folder saved as `cache/[secret]/**`. `docs/secrets.md:14-18`.
- Change: optional one line under Limits: "A rule about a hash- or UUID-named folder that does not
  exist is saved with that name as `[secret]`."

## Unclear for a first-time reader

### C1. Rule file name written two ways (README:58 vs README:97)
- README:58 `.say-once/rules/r<date>-<id>.json`; README:97 `.say-once/rules/<id>.json`. The real
  name is the whole id, e.g. `r20261207-b47703.json` (scratch run), so README:58 reads as if the
  id were only the last part.
- Change: one form, e.g. `.say-once/rules/<id>.json` (such as `r20261207-b47703.json`) in both.

### C2. "Run `/say-once:rules` again" (README:59-60)
- Step 1 ran `/say-once:status`, not `/say-once:rules`; "again" has no antecedent.
- Change: drop "again".

### C3. "Claude applies it with Edit" (README:99)
- When CLAUDE.md does not exist, `say-once add` tells Claude to create it with Write ("CLAUDE.md
  does not exist: create it with Write at the project root"). Seen in the scratch run.
- Change: "Claude applies it with Edit (or Write, if there is no CLAUDE.md yet)".

### C4. Verified live tests without the known failure (README:122-123)
- "Verified: ... live end-to-end tests on Sonnet 5.5 and Opus 5.5" reads as all passing;
  `docs/verified.md` (last paragraph) says `tests.e2e.test_s3_failures` fails on Sonnet on main.
- Change: "live end-to-end tests on Sonnet 5.5 and Opus 5.5 (one known failure on Sonnet, see the
  table)".

### C5. Hero GIF placeholder comment (README:13)
- An HTML comment announcing a GIF that "a later lane records"; `docs/img/` holds only
  `.gitkeep`. Invisible when rendered, but it is session vocabulary in the raw file and a
  placeholder in the hand-in.
- Change: add the GIF, or remove the comment before hand-in.

## Checked and true (no change)

Badges (Python 3.9+, no network: no socket/http import in `solution/`, no git fetch/pull), the
install lines (marketplace `.claude-plugin/marketplace.json` names `say-once` with source
`./solution`), the off message text (`solution/bin/say-once:45-49`, matches README:110 exactly),
the `/say-once:status` lines (`remember.py:512`), the slash commands named exist
(`solution/commands/`), step 4 end to end (first edit refused once, second allowed, a strike per
turn after the rule was shown, "strike 2 of 2 ... now a block", then refused with the unblock
line), `say-once strike <id> --path` exists, the `--fails` lesson refuses `npm run lint`, the store
watcher silently deletes a stray `.say-once/notes.txt` at Stop, CI matrix Ubuntu and macOS 3.9 to
3.13, the skill quoting of `--path` (#94) is already reflected at README:61 and :65. All relative
links and anchors in README resolve (scripted check over every `](...)`).

## Outside README: stale lines in the linked docs

### D1. `docs/limits.md`, "Reminders and blocks", the random-looking folder line
- Says such a rule "is saved with that folder as `[secret]` and never matches". Untrue since #88
  and #92 for a folder that exists, or that say-once wrote itself. PR #88 changed no file under
  `docs/`. Scratch run confirms the existing folder is kept.
- Change: limit it to a folder that does not exist (and is not one say-once wrote on this machine).

### D2. `docs/limits.md`, "The guard and the shell", the instruction-file copy line
- Says the check does not read a file "through a glob" or "through ... `bash -c`
  (`bash -c 'cp notes.txt CLAUDE.md'`)". Untrue since #97: both are refused (scratch runs). The
  grouping example `(cat notes.txt) >> CLAUDE.md` is still allowed. #96 and #97 changed no docs.
- Change: drop glob and `bash -c` from that list; keep grouping, `cd`, a program's output, 256 KiB,
  and check the rest against `plan/status.md`'s open forms.

### D3. `docs/limits.md`, "Written rules", blocked-line list
- Lists `bash -c 'mv CLAUDE.md x'` as let through by the line guard. Not run here (needs a blocked
  written rule); worth re-checking against #97, which reads `bash -c`.

### D4. `docs/design.md:7`
- "Eighteen records"; `docs/adr/` holds 19 since ADR 0019 (#91).
- Change: "Nineteen", or no number.
