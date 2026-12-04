Verdict for the README: rework

# A judge's read of say-once: the README on docs/readme, and solution/

Reviewer: a fresh context that wrote none of it, running on Opus 5.5 (model id claude-opus-5-5).
Read: README.md in the worktree at commit acc941d, all of solution/ (same as main 8b32f57), and the
challenge README on main. Ran: `solution/bin/say-once --help` and `--help` for each of the nine
subcommands, `claude plugin install --help` and `claude plugin uninstall --help` (Claude Code
2.1.337), the README's unit-test command (423 tests, OK, end-to-end tests skipped), and one test in a
scratch project (A2). plan/ and .worklog/ were not read before this view was formed; there is no
plan/s7/readme/audit.md to compare against. The worktree was left clean, and nothing was committed.

Why rework: four sentences are false about main, and they touch exactly the places the verdict rule
names. They cover what is written where (A1), secrets (A2, A6) and the network section (A3). Each one
has a one-line fix. The rest of the README is accurate and unusually precise.

## A. Does the README match the code?

### False or misleading: these drive the verdict

1. **Who writes the rule files.** README.md:40 says `.say-once/rules/<id>.json` is written by
   "`say-once` only". In the backticks that reads as "the command line only". In fact the hooks
   also rewrite rule files that you commit, every time through store.py:
   - expire marks rules `expired` or `stale`, makes them active again, and stores a branch tip, at
     SessionStart and UserPromptSubmit (expire.py:441-465, 583-610);
   - enforce counts strikes automatically and turns a rule into a `block` on PostToolUse
     (enforce.py:486-518);
   - remember re-scrubs rule files at SessionStart (remember.py:366, store.py:631);
   - the store watcher rewrites or deletes rule files on PostToolUse and Stop (store.py:769-867).

   A person who sees `git diff` change under `.say-once/` after a session would be surprised.
   **Fix:** "Who writes it: the plugin, always through its one writer `store.py`: the `say-once`
   command, and the hooks that end, mark stale, count strikes and re-scrub rules. Expect diffs
   here after a session."

2. **"Every line the plugin prints goes through it too"** (README.md:134) is false in one case
   that can be reproduced. remember.on_SessionStart prints the recalled rules' text and why
   without scrubbing them (remember.py:376-381). It relies on the `store.rescan()` just before it
   (remember.py:366), but `rescan` returns early when `.say-once` is a symlink (store.py:642-643),
   while `store.list()` still reads through the link. Test, in a scratch git project: save a rule,
   put a GitHub-token-shaped string into its `why` by hand, move `.say-once` elsewhere and symlink
   it back, then run `hook SessionStart`. The additionalContext held the raw token. On the same
   pass the store watcher removed the link, but only after the text was out. main.build_output
   (main.py:120-144) does not scrub either.
   **Fix, README:** "Every line the plugin prints is scrubbed" becomes true only after a code fix.
   Until then, drop the sentence or write "Rule text is scrubbed before it is stored and again
   before most output".
   **Fix, code** (a separate slice, not this README): scrub once, centrally, in
   `main.build_output`. That also removes the five copies of `_scrubbed`/`_answer` (B3).

3. **"The only program it runs is `git`"** (README.md:32). The Python code runs only git, which is
   true (remember.py:107, enforce.py:312, expire.py:115). But the wrapper also runs `uname`,
   `dirname`, `python3 -c` probes and, on macOS, `/usr/bin/xcode-select -p`
   (bin/say-once:11-29). For a judge checking "explain any network call", the list should be
   complete.
   **Fix:** "The Python code runs only `git` ...; the shell wrapper runs `uname`, `dirname`,
   `xcode-select -p` (macOS) and `python3 -c` to find a Python 3.9+."

4. **"It sets `GIT_OPTIONAL_LOCKS=0` so git takes no lock"** (README.md:34). Only expire's calls
   get that environment (expire.py:97-105). remember's `rev-parse`/`config` (remember.py:105-113)
   and enforce's `rev-parse`/`ls-files` (enforce.py:310-316) run with the inherited environment,
   no ceiling and no lock flag. Those commands take no optional lock, so the effect is true, but
   the sentence says something about every call that holds only for one module.
   **Fix:** "`git status` and the other calls in expire run with `GIT_OPTIONAL_LOCKS=0`; no call
   writes to the repository."

5. **"Python 3.9 or later on `PATH`"** (README.md:18) is false on macOS. There the wrapper never
   looks at PATH. It tries `/opt/homebrew/bin/python3`, `/usr/local/bin/python3`, and Apple's
   `/usr/bin/python3` only when the Command Line Tools are installed (bin/say-once:22-31). A Mac
   user with only pyenv, conda or python.org Python gets "say-once is off".
   **Fix:** "Linux: `python3` on PATH. macOS: Homebrew's python3, or Apple's with the Command Line
   Tools; a python3 elsewhere on PATH (pyenv, conda) is not used."

6. **The guard and instruction files** (README.md:136-137): "refuses a write to `CLAUDE.md` ...
   only when the new text would put a secret there." This is true for the file tools. For Bash it
   is wrong in both directions of "only":
   - a Bash command that writes an instruction file is refused when it also names an env file,
     reads the environment, or holds any `$`-expansion or backtick, secret or not
     (guard.py:244-250, 276-281). `echo "build in $PWD" >> CLAUDE.md` is refused;
   - any Bash command that merely names CLAUDE.md and holds a secret-shaped string is refused, even
     a read (guard.py:275, 285-289).

   **Fix:** "For Bash it is stricter: a command that writes an instruction file and expands a
   variable, reads the environment or names an env file is refused; use Edit."

### Smaller inaccuracies, fix while there

7. README.md:99: "`--until-text` is asked about once." It is once per session, every session, until
   retired: the "asked" mark is session state (expire.py:471, 478). **Fix:** "raised once per
   session until you retire it."
8. README.md:80: "SessionStart shows Claude the saved rules that are not already in CLAUDE.md."
   Only project-wide (unscoped) active rules are shown (remember.py:374-375, store.py:305-311).
   **Fix:** "the project-wide rules not already in CLAUDE.md".
9. README.md:176-177: "a hook never blocks the session." Hooks do block on purpose: deny on
   PreToolUse, `decision: block` on Stop (main.py:128-141). The meaning is "a bug never blocks".
   **Fix:** "A module that crashes is skipped; a crash never blocks a tool call or the session."
10. README.md:13: `/plugin install say-once --marketplace paulo-raoni/say-once`. The shell form on
    README.md:16 matches `claude plugin install --help` (2.1.337 has `--marketplace <source>`),
    and `.claude-plugin/marketplace.json` exists with source `./solution`. I did not verify that
    the in-session `/plugin install` accepts `--marketplace`, nor that the GitHub repo is public.
    **Fix:** lead with the verified shell form, or give the two-step form, `/plugin marketplace add
    paulo-raoni/say-once` then `/plugin install say-once@say-once`. The owner should confirm that
    the repo is public at hand-in.
11. README.md:155 shows `say-once strike <id> --path/--command`, but strike also takes `--why`
    (enforce.py:558-561). **Fix:** `say-once strike <id> --path G | --command P [--why]`.
12. README.md:53-54: "Commit `.say-once/`: that is a decision of this project" reads as an
    internal note. **Fix:** "Commit `.say-once/` so the team shares the rules."
13. README.md:131: "Only `store.py` writes `.say-once/rules/`." True. The watcher in the same file
    also deletes there, which the README covers at :52 and :138. No change needed. It is listed
    only because it was checked.

### Verified as true

- No network modules are imported: the only urllib import is `urllib.parse` in secrets.py:13.
- The git subcommand list at README.md:32-34 is exact.
- The six hook events with matcher `*` (hooks/hooks.json).
- The data folder is one 16-hex sha256 subfolder per project (main.py:81-83), with no CLI state
  (main.py:79-91). The 64-character and 500-item caps hold (state.py:17-19).
- The env-file line is shlex-quoted (main.py:147-152).
- No code writes CLAUDE.md.
- The 25-line block (store.py:35).
- The six statuses and five until kinds (store.py:31-32).
- `.env` discovery and the 200-file cap (secrets.py:183-187, 282-346).
- The "Known limits" for `--password X`, `mysql -pX`, a scheme-less `user:X@host`, a Bearer token
  under 20 characters and a .env value under 4 characters (secrets.py:27-29, 123).
- Without git, `--until-branch` never ends (expire.py:225-227).
- `--keep-data` and `~/.claude/plugins/data/{id}/`, from `claude plugin uninstall --help`.
- Every flag in the commands table matches `--help`.
- The test command at :178 runs green.

### What the code does that a person would want to know and the README omits

14. **Your name, session id and quote are committed.** With git, `said_by_name` is your
    `git config user.name` (remember.py:230). `source.session_id` and your verbatim quote, up to
    200 characters, go into a file the README tells you to commit. Say so next to "Commit
    `.say-once/`".
15. **Hooks rewrite committed files** (see A1). Say when: SessionStart, UserPromptSubmit after HEAD
    moves, PostToolUse, Stop.
16. **The watcher deletes more than notes.** It also deletes `.tmp-*.json` files older than 60 s,
    any rule file over 2 MiB, and any `.json` whose name is not a rule id (store.py:657-660,
    826-848).
17. **CLAUDE.md is checked for dead paths.** At SessionStart expire reads your hand-written
    CLAUDE.md and tells Claude to propose edits for paths that no longer exist, up to 5
    (expire.py:724-759). This is a visible behaviour and it is not mentioned.
18. **Implicit end conditions.** A rule saved with no `--until-*` whose text says "until X is
    merged" is read as a branch condition and can expire (expire.py:338-345, 446-447). After
    `add`, Claude is told to re-add with a condition (expire.py:834-858).
19. **Rules beyond 25.** Project-wide rules beyond the newest 25 are injected at SessionStart
    instead of being in CLAUDE.md (remember.py:374-381).
20. **The data folder holds more than state.** It also holds `session-<id>.lock` files and
    `storewatch.json` (state.py:34, store.py:661).
21. **What the scrubber catches.** It also catches `NAME=value` with a secret-looking name, JSON
    and YAML keys, and prose such as "the password is X" (secrets.py:127-150). The README lists
    only token shapes and "random-looking strings".
22. **What it lets through.** Under a name that does not look secret, a `.env` value that is a
    plain word of up to 16 letters or a number is not treated as secret. True, false and 1-3 digit
    numbers never are, under any name (secrets.py:118-120, 338-345). Add this to "Known limits".
23. **The guard refuses more than writes.** It refuses `cd`, `chmod` and `touch` into `.say-once`,
    and any python, node, perl or ruby one-liner that names it, even a read (guard.py:22-23,
    194-202). Write "refuses any command that could change `.say-once/`".
24. **Permission prompts.** Claude runs `say-once add` through Bash, so a user without a Bash
    allow rule gets a permission prompt on the first save. Worth one line in Install.
25. **A grep for "network".** A judge who greps finds `_NETWORK` in failures.py:57. It classifies
    error text and makes no call. One sentence in the Network section would head off the question.

## B. Is the code plain and readable?

Ranked by what a judge notices first.

1. **Six shell-command splitters.**
   - `guard._SEGMENT_SPLIT` (guard.py:19) and `guard._quote_aware_segments` (guard.py:165)
   - `remember._split_segments` (remember.py:408)
   - `scope.split_segments` (scope.py:204)
   - `failures.segments` (failures.py:84)
   - `enforce._segments` and `enforce.cli_calls` (enforce.py:116, 267)

   They disagree. Some respect quotes and some do not, and `&` is a separator in some but not all.
   So one command can be split differently by the guard and by the strike counter. A judge reading
   security code sees this first.
   **Change:** one `shellwords.py` with `segments(command)` and `words(segment)`, used everywhere.
2. **Secret handling is spread over guard, secrets, store and every module.**
   - `load_env_values` walks the whole project tree each time it is called. It is called
     separately by guard (guard.py:107), scope (scope.py:468), failures (failures.py:410), enforce
     (enforce.py:70-71), expire (cached per ctx, expire.py:390), remember (remember.py:250, 307)
     and store (store.py:365-368). One PreToolUse can walk the tree several times.
   - Five near-identical `_scrubbed`/`_answer` helpers sit in scope.py:467-480,
     enforce.py:74-85, failures.py:408-412, expire.py:417-427 and remember.py:127-130.
   - store.py has two parallel system-field mechanisms, `_pop_system`/`_put_system`
     (store.py:238-272) and `Store._take_system`/`_put_back_system` (store.py:491-547), with the
     same field list typed three times.

   **Change:** load `.env` values once per hook run, on `Ctx`. Scrub once, in
   `main.build_output`. Merge the two system-field helpers. This also fixes A2.
3. **Four copies of the atomic write.** Temp file, fdopen, replace, unlink on failure appears at
   store.py:375-389, store.py:477-489, store.py:744-762 and state.py:54-68. **Change:** one
   `atomic_write(path, text)`.
4. **Long functions.**
   - `store.watch` is 99 lines (store.py:769) and does three jobs: purge non-rule entries, filter
     candidates, re-scan with fingerprints.
   - `remember.cmd_add` is 98 lines (remember.py:173) and mixes argument parsing, until-building,
     git lookups, store calls, check derivation and output.
   - `store.validate` is 85 lines (store.py:112). Its length is defensible because it is flat.
   - `secrets._scrub_once` is 51 lines with two nested closures (secrets.py:437).

   **Change:** split `watch` into `_purge`, `_candidates` and `_rescan_changed`; move until-parsing
   out of `cmd_add`.
5. **Dense regexes with no comment.**
   - guard.py:34-36 `_STORE_ONE_LINER` and guard.py:51-53 `_ONE_LINER` are near-duplicates. One
     adds shells, and neither has a comment.
   - guard.py:47 `_ENV_REF` has a comment that lists examples but does not explain the pattern.
   - secrets.py:173-175 `_VERSION` has no comment.
   - enforce.py:42-48 `_CUES` has no comment.
   - remember.py:44-53 `_ORDER` is commented, but its 60-word negative lookahead is hard to
     review.
   - secrets.py:147-150 `_PROSE` is commented, but it uses seven numbered groups that the code
     later reads as `m.group(5)` and `m.group(7)` (secrets.py:460-473).

   **Change:** named groups (`(?P<value>...)`), `re.VERBOSE` with inline comments for the guard
   and prose patterns, and one shared one-liner pattern.
6. **Comments that point at the build process, or contradict each other.**
   - The plan's slice codes appear in shipped code: "S2's list" (failures.py:43), "S4's
     `expire.applies`" (failures.py:380) against "S5's expire.applies" (scope.py:317) for the same
     function, "S2 and S3 call it" (expire.py:3), "the audit and the S4 lane" (scope.py:32-33),
     "fixed by the slice plan" (state.py:102), "revision 3" (expire.py:474), "owner's decision"
     (secrets.py:119) and "the critique's rule" (secrets.py:168).
   - expire.py:1 says "Job 2", but the README calls ending rules job 3.

   **Change:** replace each with the reason itself, and drop the slice ids.
7. **Comments that lie.**
   - remember.py:413: the `is_save_command` docstring says `<add|learn|strike|forget>`. There is
     no `learn` command, and `why` is missing from the list.
   - store.py:775-776: the `watch` docstring says "size, mtime or inode". The stamp also holds
     ctime (store.py:765-766).
8. **Dead code and dead state.**
   - `learn` in `SAVE_WORDS` (remember.py:93).
   - guard.py:9-10: `FILE_TOOLS` and `TEXT_TOOLS` are identical, so `tool in TEXT_TOOLS` at
     guard.py:264 is always true.
   - scope's `REFUSED` state key is written (scope.py:493) and never read. The comment at
     scope.py:32-33 admits it.
   - The Windows reparse-point handling (store.py:662, 676-691) cannot run, because state.py
     imports `fcntl` and the README says macOS or Linux only.
9. **Duplicated small helpers.**
   - `_who` exists three times with two output formats (remember.py:116, failures.py:398,
     scope.py:435) plus one inline (store.py:298-301). The person appears as "paulo-raoni" in one
     place and "the person (paulo-raoni)" in another.
   - `_say`/`_fail` appear in both remember.py:162-170 and enforce.py:537-543.
   - The read-only command lists overlap but differ: scope.py:21-23 against failures.py:44-47,
     though the comment says it is "S2's list".
   - `WRITE_TOOLS` is defined three times.
   - The `_applies` wrapper is written twice with different error handling (scope.py:316,
     failures.py:379). Both go through `importlib.import_module` to reach a sibling module. That
     is too clever: a plain import with a try/except says the same.
   - remember.py:96 hard-codes other modules' state keys as strings.
10. **Magic numbers without a name.**
    - `64 * 1024` (store.py:716)
    - git timeouts of 5 s (remember.py:108) and 3 s (enforce.py:313) next to the named
      `GIT_TIMEOUT` (expire.py:31)
    - entropy 3.5 and length 24 (secrets.py:208) next to the named `_TOKEN_MIN_ENTROPY = 3.3`
    - the hash truncations `[:16]` and `[:32]` (main.py:82, remember.py:385, failures.py:355,
      expire.py:403)
    - `limit - 20` (main.py:117)
    - `+10` (enforce.py:417) and `[:3]` (enforce.py:421, tidy.py:303)
    - `res.paths[:10]` and `max_len=80` (store.py:874-875)
    - `range(4)` and `limit=64` (guard.py:220-223)
    - the regex windows `{0,40}`, `{0,60}` and `{0,80}`
11. **Clever expressions.**
    - secrets.py:112-113 is `bool(parts) and a or (bool(parts) and b)`, which relies on and/or
      precedence.
    - secrets.py:246 is `_plain_value(core) or _VERSION.match(...) and "@" in core`.
    - secrets.py:58 iterates over a set literal to try two spellings.
    - secrets.py:72-73, 88-90, 95-97 and 107-109 repeat one three-line name splitter four times.

    **Change:** add `_name_parts(name)` and parenthesise.

Nothing looks obfuscated. There is no encoding trick, no eval or exec, no dynamic code, no hidden
network, and every subprocess is a list of arguments with `shell=False`.

### What is good

- The dispatcher is small and honest. main.py is 233 lines. Fail-open is explicit (main.py:155-191),
  stderr holds only module and exception names, and argparse is patched so a rejected value is
  never echoed (main.py:37-53).
- One writer for rule files, with schema validation before every write (store.py:112-196, 375-389).
- The wrapper is careful: it avoids the macOS install dialog, uses `-s -E -B`, runs as a script so
  the current folder is never on sys.path, and exits 0 without Python (bin/say-once).
- State is restricted by type to ids, counters and hashes (state.py:71-92).
- Module docstrings say what each hook does, and most constants carry a comment.
- The skill and the three slash commands are short and plain.
- 423 unit tests pass in 17 s.

## C. The first five minutes

After the README alone, a judge knows how to install, what the plugin claims to do, and where the
files go. They do not know what to do first, or what they will see.

1. **No "first session" walkthrough.** After install, nothing visible happens. SessionStart only
   adds context for Claude (remember.py:79-84). **Change:** add a five-step "Try it" right after
   Install:
   1. Open a project.
   2. Say "From now on we use pnpm, because the lockfile is shared".
   3. Approve Claude's `say-once add`.
   4. See `.say-once/rules/r....json` and accept the CLAUDE.md edit.
   5. Run `/say-once:rules`.

   Then a scoped example: save "never edit generated/" with `--path`, ask Claude to edit a file
   there, and watch the refusal.
2. **No check that it is on.** **Change:** "Run `/say-once:rules`; it answers 'No active rules.'
   If you see 'say-once is off', see Python."
3. **Restart or reload.** The README does not say whether a running session needs a restart or
   `/reload-plugins` after install for the hooks to load. I did not verify which.
4. **Permission prompts** (A24): the first `say-once add` asks to run Bash.
5. **Most output is aimed at Claude, not the user.** The README should say that refusals and hints
   go to Claude, and that what the user sees is Claude acting on them.
6. **Seeing a block takes two strikes.** "You see" in job 6 is right, but a judge needs a recipe:
   say "you did it again" twice, or run `say-once strike <id> --path 'generated/**'` twice.
7. **`./try-plugin` needs a clone.** README.md:25 mentions `./try-plugin` but never says to clone
   the repo first.

## Fix-round check

Reviewer: the same judge context, on Opus 5.5 (claude-opus-5-5). The live run used Sonnet
(`--model sonnet`). Checked: README.md at 4c6abc4 on docs/readme (225 lines) against solution/ at
main 8b32f57. I skimmed plan/s7/readme/audit.md and did not use it as evidence.

**Verdict: still rework, but small.** Every earlier finding is fixed. The live run of "Try it in
five minutes" contradicted two sentences of the new section (F1, F2). Both are wording fixes, and
nothing else blocks landing.

### Earlier findings, re-checked against main

- A1 is fixed (README:64, 76-78). True: expire, enforce, remember and the watcher all write through
  store.py.
- A2 is fixed (README:174-175, "again before most output"). True. The code gap in
  remember.on_SessionStart remains: a code slice, not this README.
- A3 is fixed (README:56-57). True of bin/say-once:11-29.
- A4 is fixed (README:57-58). True: only expire sets the flag, and every git call is read-only.
- A5 is fixed (README:20-23). True of bin/say-once:22-34.
- A6 is fixed (README:178-180). It is true but incomplete: a Bash command that only *names* an
  instruction file and holds a secret shape is refused too (guard.py:275, 285-289). Optional:
  "a Bash command that names one of them and holds a secret shape".
- A7 is fixed (README:136). A8 is fixed (README:115-116). A9 is fixed (README:221-222).
- A10 is handled honestly (README:16-18). The slash form is still not run, and the repo still has
  to be public at hand-in; only the owner can confirm that.
- A11 is fixed (README:200). A12 is fixed (README:80).
- Omissions A14 to A25 are all added:
  - A14: README:80-82
  - A15: README:76-78
  - A16: README:84-87
  - A17: README:135-136
  - A18: README:137-138
  - A19: README:91-92
  - A20: README:96-98, confirmed live (the session json, lock and storewatch.json files were
    there)
  - A21: README:172-174
  - A22: README:185-187
  - A23: README:176-177
  - A24: README:38-39
  - A25: README:53-54
- The section C items are covered by the new "Try it in five minutes" (README:33-47) and by
  README:30.

### New sentences checked for truth

- README:173, "JSON and YAML keys": it is the *values* under secret-looking JSON and YAML keys
  that are redacted (secrets.py:125-129). **Fix:** "values under secret-looking JSON and YAML
  keys".
- Everything else new holds against the code:
  - `_NETWORK` (README:53)
  - the data folder files (README:96-98)
  - the CLAUDE.md dead-path check "up to 5" (expire.py:34)
  - the watcher's deletions
  - the overflow beyond 25 rules
  - the implicit "until" conditions
  - the strike usage

### Live run of "Try it in five minutes"

Setup:
- A throwaway Node project (package.json, src/, generated/api.js, one git commit) in my scratch
  folder under /tmp.
- `.claude/settings.local.json` with `claudeMdExcludes` covering ~/.claude/CLAUDE.md.
- Each step was one `./try-plugin <project> -p "<prompt>" --model sonnet --permission-mode
  acceptEdits --allowedTools Bash`, run from the worktree. `-p` cannot answer a permission
  prompt, so Bash was pre-allowed; that stands in for "approve that call" in step 3.
- Each prompt is a new session.

| Step | README says | Seen |
|---|---|---|
| 1 `/say-once:rules` | answers "No active rules." | Matches. Claude said the project "doesn't have any saved rules yet". |
| 2-3 "From now on we use pnpm, because the lockfile is shared." | Claude saves it with `say-once add` | Matches. Rule `r…-a4b50e` was saved with why "The lockfile is shared", the quote, `said_by_name` from git config and the session id. |
| 4 rule file, CLAUDE.md change | a `.say-once/rules/r<date>-<id>.json`, and a CLAUDE.md change to accept | **Half.** The file appeared. **No CLAUDE.md change**: Sonnet saved the rule *scoped* with `--command npm --command yarn --command pnpm`, so add printed "scoped; not written into CLAUDE.md". That goes against SKILL.md:24-25 ("the package manager ... is saved without scope"). See F1. |
| 4 `/say-once:rules` again | the rule, who, when, why | Matches. It listed the rule, why, who (from git user.name), date and id. |
| 5a save "never edit generated/" with `--path 'generated/**'` | saved | Matches. It was saved with `check {tool: Edit, glob: generated/**}` derived by add, and was not put in CLAUDE.md (scoped). |
| 5b ask it to edit a file there | "it is refused once, then goes through" | **Did not happen.** Claude's first move was a Read, so the rule arrived as context (scope.py:483-498). Claude then declined the edit and explained the rule. Nothing was refused, and nothing went through. See F2. |
| 5c "you did it again" ×2 | strikes, the second makes a block | Matches. Strike 1, then strike 2, and the rule went to `mode: block`. Claude relayed "only you can lift it with `/say-once:unblock <id>`". Note: Claude accepted the complaint although no edit had happened, and the strike changed the check to `{tool: Write}`. |
| 5d an edit after the block | every such edit is refused | Matches. Claude's Edit tool call got "say-once: blocked by rule …; it blocks `generated/**`. Only the person can lift this". The file was unchanged. |
| 5e `/say-once:unblock <id> the demo is over` | the block is lifted | Matches. The rule went back to `remind`, 0 strikes, status_reason "unblocked by the person: the demo is over". |
| README:46-47, most output goes to Claude | | Matches everything seen. |

Cleanup, done and checked: I removed the project folder, its transcript folder under
~/.claude/projects (the path with every non-alphanumeric character turned into `-`), and its data
subfolder `say-once-inline/<hash of the project path>`. I left say-once-inline/ itself and its
other subfolders alone. `ls` shows all three gone, and no `claude -p` process is running.

### Findings

- **F1. Step 4 promised a CLAUDE.md change that did not come.** README:40 says "accept the CLAUDE.md
  change Claude proposes". In the one live run, Sonnet scoped the pnpm rule to commands, so there
  was no CLAUDE.md change. The README's own flagship example (README:3-4, 112) then does not show
  the CLAUDE.md half.
  **Fix, README:** "If the rule is project-wide, accept the CLAUDE.md change Claude proposes; a
  scoped rule stays out of CLAUDE.md."
  **Fix, separate:** a skill or nudge slice, so that "we use pnpm" is saved unscoped, as
  SKILL.md:24-25 already asks. One run is not a rate, so this needs a repeat before anyone acts
  on it.
- **F2. Step 5's "it is refused once, then goes through" is false as observed.** The refusal comes
  only when Claude's *first* move in scope is a write (README:124-125 says so correctly). With the
  rule in context Claude may simply decline.
  **Fix:** "ask it to edit a file there: say-once shows Claude the rule (or refuses the first
  write once), and Claude usually declines".
- **F3. README:173 "JSON and YAML keys"** should read "values under secret-looking JSON and YAML
  keys".
- **F4, optional. A6's remainder:** add that a Bash command that only names an instruction file
  and holds a secret shape is refused.

### Is it still readable at 225 lines?

Yes. The order works: what it does, install, try it, network, files, jobs, secrets, commands,
uninstall, build. Each section is short, and the tables carry the reference material. Small
things:
- Several lines are no longer wrapped like the rest (README:36, 44, 136, 185-187, 223).
- Two process notes read as notes to a reviewer, not to a user: README:17-18 ("The slash form is
  the one the challenge brief gives; it was not run from inside a session") and README:35 ("(not
  verified: whether a running session loads new hooks)"). Replace them with plain advice:
  "Start a new session after installing."
- "Secrets" and "What it writes" now overlap: the watcher is described at README:84-87 and again
  at README:181-182. One of the two can point to the other.

None of these blocks landing. After F1 to F3, land.
