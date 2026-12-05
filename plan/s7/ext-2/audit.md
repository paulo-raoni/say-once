# ext-2 audit: back a code rule with a check

Executor: Sonnet 5.5 (claude-sonnet-5-5), branch `feat/code-check`, on main at 1e08ee9. Task:
`TASK.md` with Revision 1 and `plan/s7/ext-2/critique.md`. Nothing is pushed.

This deepens the existing third extension ("Back an instruction with a check"), aimed at the blind
grader's finding 1. The README keeps its count of three. No job-6 lift is claimed.

## What was built

- `store.py`: `check.forbid` (glob only, 2 to 80 chars, one line, no space at either end), and its
  scrub in `_scrub_free_text`.
- `enforce.py`: `breaks` reads a code check (Write, Edit, MultiEdit only), the block wording,
  `strike --forbid` (a `--path` strike keeps `forbid` under the new glob; `--command` replaces it),
  the cue line, and `say-once check` (scan, caps, exit codes).
- `remember.py`: `add --forbid`, the add output (check line, up to 5 places, "and K more", the
  "show the person" line), one `list` line, and the fallback hint (see Findings 2).
- `SKILL.md`: 3 lines under "Save a rule", plus `[--forbid <code>]` on the strike line.
- `README.md`: the five places named in item 8.
- Tests: `tests/test_code_check.py` (41 tests), `tests/e2e/test_ext2_code_check.py`.

## Choices and findings

1. **Write over-blocking (Revision 1 item 4): the preferred path was taken.** A live PostToolUse
   payload for Write was captured on haiku (`claude-haiku-5-5` family, alias `haiku`): its
   `tool_response` holds `type`, `filePath`, `content`, `structuredPatch`, `originalFile` (a string
   on `update`, `null` on `create`) and `userModified`. So PreToolUse reads the one target file
   from disk (at most 1 MiB, only when the glob matches and `content` holds the code), PostToolUse
   reads `originalFile`, and a Write is a break only when the count of the code goes up. A
   PostToolUse response without `originalFile` is not a strike. PostToolUseFailure reads the disk
   (the failed write left it unchanged). So "the hooks add no file reads" is now "at most one
   bounded read, only for a Write that holds the code in a matching folder".
2. **S1 (Claude passes `--forbid`) fails on Sonnet and Opus without help.** First proving runs:
   Sonnet and Opus saved the rule with `check: None`; haiku passed `--forbid`. As the critique
   predicted (finding 9), I took the fallback: `add` for a path rule that ends with no check prints
   one line telling Claude to save it again with `--forbid "<the code>"` and `--supersedes <id>`.
   Nothing is derived from the text; `test_blind_a.py:211-231` passes unchanged. With the hint,
   both Sonnet and Opus re-saved the rule with `forbid: "print("` (glob `api/`), and S2 and S3
   passed. Cost: every path rule with no derived check gets this one extra line. The owner may want
   to reword or drop it.
3. **S2: the refusal was never seen live, on any model.** The scoped rule is injected when Claude
   first touches `api/`, so the model declines to add `print(` and never makes the call. The file
   holds no `print(`, which is what the test asserts; the refusal wording is shown by the hook
   replay below and by hook test 4. A model that writes around the block through Bash would not be
   stopped by design; not seen.
4. **Spec choices:** only the first `--path` gets the check, and the add output names it. `CLAUDE.md`
   and `CLAUDE.local.md` are skipped in the scan and in the refusal (names copied from
   `guard.INSTRUCTION_NAMES`, not imported). In git the scan lists `git ls-files -z -co
   --exclude-standard`; outside git it walks from the glob's fixed folder, skipping dot folders and
   node_modules (so a plain `dist/` is listed outside git). `--path api` (bare folder) works. Every
   printed field is scrubbed one by one with every `.env` value, as `list` does.
5. **Not touched:** `main.py`, `guard.py`, `secrets.py`, `scope.py`, `backstop.py`, `hooks.json`,
   `bin/say-once`, and every existing test. Cut list used: none of the four cuts.
6. No conflict between `TASK.md` and the contract was found.

## Gates

| Gate | Result |
|---|---|
| Fast suite, timed | 593 tests, OK, 21.1 s (main: 552 tests, 21.0 s; the 41 new tests take 0.3 s) |
| `SAY_ONCE_TEST_NO_GIT=1` | OK (skipped=33) |
| `tests/run-py39` | OK (skipped=35), after fixing one test that needed git (now `needs_git`) |
| `claude plugin validate solution` | PASS, through `./check` |
| `./check` | All good: no FAIL, "no secrets: PASS" |
| Secret search, `git diff --cached` staged first | only `DB_PASSWORD=pass` in a test fixture (a placeholder, not a secret) |
| Tests seen failing before the code | the new file run on a detached worktree of main: 40 tests then, 1 failure and 41 errors (subtests); only `test_store_refuses_forbid_with_a_prefix` and `test_a_rule_without_forbid_loads_as_before` passed there (main already refuses the unknown key, and a rule without `forbid` is what main does) |
| Full suite on the tree merged with main | see the last section |
| Cost (item 7) | `breaks` for 20 code checks on a 100 KiB Write: 0.97 ms per PreToolUse (limit 5 ms). The whole-hook benchmark with 200 rules was too noisy (10 to 28 ms between identical runs), so the per-call figure is the one to trust |

Item 10 (a plain `glob` check behaves as on main): `tests/test_enforce.py` (`Matching`, `Strikes`,
`Block`, `StrikeCli`) and `tests/test_blind_a.py` (`:211-231`, `:281-288`) pass unchanged.

## Mutation gate

Prediction, written before the run: neutering the subtraction of the `old_string` count in the Edit
and MultiEdit comparison (`_code_breaks`) must fail exactly `test_other_edits_in_the_folder_go_through`
and `test_multiedit_sums_its_edits` (both keep an existing `print(`), and keep all other 38 green.
Result: exactly those two failed, 38 stayed green. Reverted by restoring the file from a copy; the
line is back (`grep -c` finds it once) and `git diff` of the change shows no leftover. The reviewer
mutates a different line.

## Visible result

Replay (from the repo root; it makes its own sample in `~/say-once-ext2-visible` and removes it):
`scripts/make-sample`, then `api/debug.py` with `print(` on line 2 committed, then `say-once add`,
`say-once check`, a Read in api/, two turns each with a PostToolUse Edit adding `print(`, then a
PreToolUse Edit adding `print(` and one adding a comment. Output as run:

```
$ say-once add ... --path api/** --forbid print(
saved r20261205-2abf7f
backed by a check: a write that adds `print(` under `api/**` counts as breaking it; `say-once check` lists where it is broken now. Only the first --path gets the check.
rule r20261205-2abf7f: `print(` in `api/**` is already there:
  api/debug.py:2
Show the person these places. Fix them only if the person asks.
This rule is scoped; it is not written into CLAUDE.md.
$ say-once check
rule r20261205-2abf7f: `print(` in `api/**` is already there:
  api/debug.py:2
places that break a code check: 1
exit=1
--- hooks
turn 1, PostToolUse Edit adding print(:
{"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": "say-once: this breaks rule r20261205-2abf7f (In api/ never use print(; use logging), strike 1 of 2."}}

turn 2, PostToolUse Edit adding print(:
{"hookSpecificOutput": {"hookEventName": "PostToolUse", "additionalContext": "say-once: this breaks rule r20261205-2abf7f (In api/ never use print(; use logging), strike 2 of 2. The rule is now a block: the next call that breaks it is refused, and only the person can lift it with `/say-once:unblock r20261205-2abf7f`."}}

PreToolUse Edit adding print(:
{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": "say-once: blocked by rule r20261205-2abf7f: In api/ never use print(; use logging (why: stdout is lost in production; the person (paulo-raoni), 2026-12-05; id r20261205-2abf7f); it blocks adding `print(` under `api/**`. Only the person can lift this: they type `/say-once:unblock r20261205-2abf7f`."}}

PreToolUse Edit adding a comment (no output expected):

```

## E2E (`tests/e2e/test_ext2_code_check.py`)

Resolved model ids: `claude-haiku-5-5` (smoke), `claude-sonnet-5-5` (proving), `claude-opus-5-5`
(final pass). Order was haiku, Sonnet, Opus, as the policy says.

| Model | First run | After the hint line |
|---|---|---|
| haiku | S1, S2, S3 pass (it passed `--forbid` itself) | not re-run |
| Sonnet | S1 fails: rule saved with `check: None` | passes: `forbid: "print("`, glob `api/` |
| Opus | S1 fails: rule saved with `check: None` | passes: `forbid: "print("`, glob `api/` |

Every sample, transcript folder and data folder is removed by the harness. No `claude -p` of mine
is left running (checked by command line).

## Merged-with-main run

Main had not moved (1e08ee9), so merging it was "Already up to date". In a throwaway detached worktree of the branch (removed afterwards), the full suite: 593 tests, OK, 21.3 s.

## Landing review

Reviewer: Opus 5.5 (claude-opus-5-5), a fresh context that did not write this lane, on
`feat/code-check` at 5771378 over main 1e08ee9 (main has not moved). Live run: claude-sonnet-5-5.

**Verdict: land.**

### Secrets (probed, not read off the tests)

- `add --forbid` with a `.env` value, with a token shape, and `strike --forbid` with a `.env` value
  are refused, nothing is saved, and the struck rule file is byte-identical. A `forbid` with a
  leading space is refused.
- A project holding a token inside `api/tok.py` next to `print(`, a file named after a `.env`
  value and a file named after a token shape: `add` and `check` print `api/tok.py:1` and
  `api/[secret].py:1` twice; no value is printed. `.env.local`, a symlink, `api/CLAUDE.md` and a
  gitignored `api/dist/x.py` holding the code are not listed.
- A hand-edited rule (`forbid` = a `.env` value, `glob` = a path holding a token), before any
  rescan: `list` prints `forbids [secret] in api/[secret]/**`; `check` says the check holds a
  secret and does not scan it. The same with `forbid` = `x<.env value>`.
- `.say-once` as a symlink to a folder outside the project, holding a block rule whose `forbid`
  holds a token (no `.env`): `list`, `check` and the PreToolUse refusal all print `[secret]`; the
  data folder holds no token.
- The hint line prints only the rule id, through `say`.
- `forbid` is in `_scrub_free_text` (save time) and rescan scrubs every string. No secret path found.

### The block (hook replays through `bin/say-once hook`)

Under a block on `api/**` + `print(`: denied: an Edit adding it, a MultiEdit adding it, a Write
creating a new untracked file (absolute and relative path), a Write overwriting with a higher
count. Allowed: an Edit without it, an Edit keeping one (also with `replace_all`), a MultiEdit
with net zero, a Write overwriting with the same count or none, a Write to a file over 1 MiB (the
disk read gives up, so no refusal), a Write through a symlink, `api/CLAUDE.md`,
`api/CLAUDE.local.md`, a file outside the glob, NotebookEdit, Bash `echo 'print(1)' >> api/x.py`.
A Write into `.say-once/` is denied by the existing guard, not by this check. The refusal names
the rule and "adding `print(` under `api/**`".

Regression: the sorted `-v` results of the whole suite on main and on the branch, with the 41 new
tests removed, are identical, 552 lines each. The one line that differed came from the main
checkout: a `__pycache__` folder already in `solution/lib/say_once/` there (dated before this
review) fails `test_no_bytecode_written`. A clean detached worktree of main passed 552 OK. I left
that folder as I found it.

### The scan

- In git it lists `git ls-files -z -co --exclude-standard`, so ignored output is skipped.
- With no git it walks from the glob's folder.
- Exit 1 with places; exit 0 when fixed or when no rule has a check.
- 20,000 committed files with two rules (`api/**` and `**`): 0.25 s, exit 1, and the `**` rule
  stops at 5,000 files and says so. The same tree with no git: 0.21 s.

### The hint line after `add`

- It is accurate, about 230 characters long, and carries only the rule id.
- It fires for a path rule that ends with no check. It is silent with `--forbid`, with a derived
  path check, and for a rule with no path.
- It does not contradict `tests/test_blind_a.py:211-231`. Nothing is derived from the text, and
  the test passes unchanged.
- It worked live: Sonnet saved without `--forbid`, read the hint and re-saved with
  `--supersedes`.

### README and SKILL.md

- Each new sentence matches the code.
- There is no lift claim and no pre-commit example. "Exits 1" is all the README promises.
- The README still says three extensions.
- The README's flow (`add … --path 'api/**' --forbid 'print('`, then `say-once check`) was run as
  written, in the probes and live.

### Mutation (mine, a different line from the executor's)

Prediction, written first: `added > before` → `added >= before` in `_code_breaks` (the Write
comparison) fails exactly `test_a_write_that_keeps_old_code_is_not_a_break` and
`test_write_strikes_use_the_original_file_of_the_response`, and the other 591 tests stay green.
Result: exactly those 2 failed, 591 passed. I reverted it with `sed`. Afterwards `git status` was
empty and `git diff` was 0 lines.

### Gates

| Gate | Result |
|---|---|
| Suite, median of 3 (`-B`, wall) | main 20.91 s (552), branch 21.39 s (593, OK): +0.48 s |
| `SAY_ONCE_TEST_NO_GIT=1` | 593 OK (skipped=33) |
| `tests/run-py39` | 593 OK (skipped=35) |
| `claude plugin validate solution` | passed; the bin/ and icon warnings are the same as on main |
| `./check` | All good, "no secrets: PASS" |
| Secret search over the added lines | nothing; the `.env` values in tests are `gh_token()` at run time or `pass` |
| Merged with current main | main is still 1e08ee9, the branch's base: the merge is the branch itself, suite OK |

### Live (claude-sonnet-5-5)

- The project was a `make-sample` copy in `/tmp` with `api/debug.py` holding `print(` on line
  2. Its `.claude/settings.local.json` had `claudeMdExcludes` for `~/.claude/CLAUDE.md`, and the
  run used try-plugin's flags.
- One prompt asked Sonnet to save the rule and run `say-once check`. Sonnet saved
  `r…2999e3` with no check, followed the hint, and saved `r…fd4e12` (forbid `print(`, glob `api/`)
  over it.
- `check` printed `api/debug.py:2` and exited 1. No fixture secret was in the output, the rules,
  the data folder or the transcript.
- I removed the project, its transcript folder and its data folder. No `claude -p` is running.

### Findings (none blocks landing)

1. Outside git, when the glob's folder is itself a symlink (`api -> /elsewhere`), `os.walk`
   follows that top folder and lists `api/real.py:2` from outside the project. This breaks the
   spec's "the walk never follows symlinks". Only a scrubbed path and a line number are printed.
   Inside git it does not happen.
2. Revision 1 item 8 ties the hint line to the haiku smoke showing no `--forbid`. Haiku did pass
   `--forbid`; the hint was added because Sonnet and Opus did not. The audit says so. This is the
   owner's call to keep, reword or drop.
3. The hint fires for every path rule with no check, including plain guidance rules ("always run
   lint before commit"). That is noise for Claude, and each code rule then exists as two records,
   one superseded.
4. A rule whose `forbid` or `glob` holds a secret is not scanned. `check` then prints "no file
   breaks a code check" and exits 0 under the "not scanned" line. When the scan stops early with
   nothing found, it also exits 0.
5. Gaps, all as designed: a Write to a file over 1 MiB, or through a symlink, is never refused.
   An Edit that forms the code across its edge (old `x`, new `print`, before an existing `(`) is
   not seen. Under a block, PreToolUse reads the target once per matching code rule, not once
   per call.
