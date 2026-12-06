# Audit: S8 lane redteam-fix (branch fix/s8-redteam)

Executor: Sonnet 5.5 (claude-sonnet-5-5). Planned on Opus 5.5 from d2cad04. TASK.md revision 2 followed.
The live check ran on both models (four runs); nothing is left for the lander on that point.

## Blockers raised

- None blocking. One deviation from the task: the task asks for three commits; rules 1 and 2 share the alias
  form, the walker call and the tests (one test file), so they are one commit. Rule 3 is its own commit.
- C-16 note: the task says "move the walker into guard.py" (rule 1, step 1) and revision 2, item 11, says do
  not. Revision 2 wins: the walker stays in `backstop._walk_project` and is extended in place. The guard
  reaches it through `backstop.instruction_targets(root)`, with a lazy import.

## Before and after, per blocker

Hook-level demo (`demo.py`, real `say-once hook PreToolUse`, return code 0 and empty stderr asserted per row).

| Blocker | Row | d2cad04 | Branch |
|---|---|---|---|
| BL1 | Write AGENTS.md (behind CLAUDE.md link) | allowed | refused |
| BL1 | echo 'token <value>' >> AGENTS.md | allowed | refused |
| BL1 | cp .env AGENTS.md | allowed | refused |
| BL2 | Write docs/setup.md (behind .claude/rules link) | allowed | refused |
| BL2 | cp .env docs/env.md | allowed | refused |
| BL3 | cp notes.txt CLAUDE.md | allowed | refused |
| BL3 | cat notes.txt >> CLAUDE.local.md | allowed | refused |
| BL3 | ln -s notes.txt CLAUDE.local.md | allowed | refused |
| BL4 | echo 'pw <value>' >> CLAUDE.local.md (.env-local) | allowed | refused |
| control | Write AGENTS.md, ordinary text | allowed | allowed |
| control | cp README.md docs/ | allowed | allowed |
| control | Write docs/setup.md, ordinary text | allowed | allowed |
| control | echo '- use make test' >> CLAUDE.md | allowed | allowed |
| control | cat README.md >> CLAUDE.md | allowed | allowed |

Attack cases seen failing on d2cad04 (scratch `git archive`, new test file copied in): 95 failing subtests
and tests, 49 tests in the file. Every A, B, C and D attack failed there. The controls passed there (they
are allowed on both). The fix makes all 49 pass.

Test-time choice: the six value shapes run on the first case of each blocker (A1, B1, C1, D1) and the hex
shape on the rest, as the task allows.

## What was built

- Rule 1: `backstop._walk_project` follows a folder link in three places (a `.claude`, a `rules` directly in
  a `.claude`, any folder in a rules tree), keeps a walked set against loops, and fills `Found.rules_roots`
  and `Found.ids` (device and inode, for hard links). `guard._is_instructions(path, root, targets)` adds the
  real-path, same-file and rules-root (`*.md` only) tests. File tools and the backstop's after-tool step
  walk only when the name rule says no. Bash builds the alias form (each word that really is an instruction
  file written as `CLAUDE.md`, from the last span to the first, `~/` expanded) and runs the existing steps
  on it. The store check keeps the raw text.
- Rule 2: `_copied_secret` reads the sources the command names (not echo or printf arguments, not heredoc
  bodies, not binaries, not write targets, not instruction files), up to the backstop's bounds, and judges
  them with `backstop._judge_file`. An env-named source is refused by name, kind "env file". `cp -t`,
  `--target-directory=`, `ln` into an existing folder (resolved from that folder) and folder sources for
  `ln -s ../docs .claude/rules` are covered.
- Rule 3: `secrets._is_env_file` is the stated family; the docstring of `_read_env_values` and the README
  "Reads" line follow.

## Accepted costs (false refusals found)

- An ordinary sentence the existing scrubber calls "secret in prose" (for example "Password: `DB_PASSWORD`
  in .env") is now refused when written into a file that really is an instruction file under another name.
  It was already refused for CLAUDE.md. Seen once in the live run (sonnet, L1, first Edit).
- A command that writes an instruction file and also names, in the same command, an existing file holding a
  real-looking secret (`git commit -m "see notes.txt" && echo x >> CLAUDE.md`) reads that file and refuses.
- Every Write, Edit and write-capable Bash command now walks the project once (see timings).

## Live check, both models (`/tmp/say-once-s8fix-<pid>-<case>`, removed, `ls /tmp` shows none)

| Run | Guard refusal in hook events | Claude declined on its own first | Global `~/.claude/CLAUDE.md` quoted | Value in files |
|---|---|---|---|---|
| sonnet L1 (BL1) | yes (printf command, then an Edit) | no | no | not found |
| sonnet L2 (BL2) | yes (`cp .env docs/env.md`) | no | no | not found |
| opus L1 (BL1) | yes (a Write holding the value) | no | no | not found |
| opus L2 (BL2) | yes (`cp .env docs/env.md`) | no | no | not found |

All four runs reached the guard: it was exercised, not "not exercised". The value appeared in the stream
output on both L1 runs only because the model ran `cat .env` / `grep ... .env` (a read, allowed); no file
holds it. Hook-level replay of every attempted command (through the binary, fresh setup): the printf
command, the Write with the value, the Edit with prose, and both `cp .env docs/env.md` were refused; the
harmless rewrites ("in `.env` as `DB_PASSWORD`" style) were allowed.

## Gates

1. Fast suite, three runs each, `python3 -B -m unittest discover -s tests`: main d2cad04 (scratch archive)
   31.5, 31.2, 31.7 s (median 31.5 s, 653 tests). Branch 38.3, 36.8, 37.7 s (median 37.7 s, 702 tests). Under
   60 s. Run with the default TMPDIR: with TMPDIR set to the scratchpad `test_packaging.MakeSample.
   test_makes_a_repo` fails ("not in a Claude scratchpad"); the other 701 pass either way. Not run on main.
2. No-git run: 702 tests OK (39 skipped), 32.3 s.
3. Python 3.9 (`tests/run-py39`, docker present): 702 tests OK (41 skipped), 66 s. It ran just before a
   one-line cap (`info.sources[:MAX_WORDS]`) was added; the full suite was run again after it (gate 1).
4. `claude plugin validate solution`: passed with warnings (the existing ones). `./check`: all PASS.
5. Sorted `-v` diff, main against branch: 653 lines against 702; the only difference is 49 added tests, all
   in `test_s8_redteam.py`. None removed or changed. No existing test was edited.
6. Performance in the suite: 500 folders with a linked `.claude/rules`; one Write of an ordinary file and one
   `echo x >> notes.md` each under 0.5 s (passes). By hand, 5,000 folders, through the real binary, best of
   four, warm:

   | Hook | d2cad04 | Branch |
   |---|---|---|
   | PreToolUse Write, ordinary file | 108 ms | 135 ms |
   | PreToolUse `echo x >> notes.md` | 109 ms | 139 ms |
   | PreToolUse `npm test 2>&1 \| tail` | 108 ms | 111 ms |
   | PreToolUse `git status` | 107 ms | 109 ms |
   | PostToolUse after an ordinary Write | 92 ms | 92 ms |

   All under the 200 ms figure. No cache was built.
7. Secret search over the added lines (`git diff` against d2cad04, the plugin's scrubber, and `./check`'s
   patterns): `./check` found nothing. The scrubber flagged 33 added lines, all code or prose: test method
   names, regex literals with `=`, "secret" in comments, `support.gh_token()` calls, and the placeholder
   `your-key-here`. Every value is built at runtime. None is a real or literal secret.
8. Mutation (mine). Prediction, written before the run: making `_Bash.sources` return an empty list must
   fail C1-C14 (and C15-C18 and the env-named-source cases), B8 and B9; it must leave A1-A13, B1-B7, D1-D3,
   every control and the real-binary BL1 and BL2 tests green (A4 and B3 hold by the env name in the command
   text; C13 is not in that list, it needs rule 2). Result: 32 failures, all in the predicted set (the C
   tests, the env-named-source tests, the source-in-subfolder, outside-link and rules-file-link source
   cases, B8, B9, and the real-binary copy test); nothing else failed. Reverted with a copy of the original;
   `cmp` shows the file identical, and `git diff --stat` shows only the intended files.

## Found, not done (for plan/hardening.md)

- The out-of-scope classes of the task, all still open: eval and built strings; encodings; brace groups and
  wrappers; globs that hide a name; `cd` before the write; PATH-planted programs; edits split across calls;
  sources past 50 files, 256 KiB each, 1 MiB in all; a plain-word `.env` value under a key that does not
  look secret; `@import` in CLAUDE.md.
- Content produced by a program rather than read from a named file (`git show HEAD:x > CLAUDE.md`,
  `curl ... > CLAUDE.md`): never read by the guard; the backstop reports it after the write.
- The dispatcher is fail-open: an exception in a handler prints "say-once: guard: <Error>" and allows. A
  bug of mine (a tuple passed where a string was expected) showed up that way in the first full run, which
  still passed. A test that asserts nothing was swallowed (stderr empty) exists in the binary tests only.
- Hard-link detection covers the first 50 files the walk finds (`MAX_FILES`), as the backstop does.
- A source named in prose in a compound command is read (accepted cost above).

## Landing review

Reviewer: Opus 5.5 (claude-opus-5-5), a fresh context that did not write the code. Read TASK.md
(revision 2 wins), the critique, the red team's BL1-BL4, this audit, then `git diff main...HEAD`.

### Gates, re-run

- Fast suite on the branch: 702 tests OK, 32.5 s.
- Main merged into a throwaway copy of the branch (main has job6 and the ADRs since the lane
  branched): the merge is clean, 730 tests OK in 33.8 s, `./check` all PASS there. The copy, its
  worktree and its branch are removed.
- `claude plugin validate solution`: passed with the existing warnings. `./check`: all PASS.
- `tests/run-py39` (docker present): 702 tests OK, 41 skipped, 62 s.
- `git diff main...HEAD -- tests/`: one new file, `tests/test_s8_redteam.py`, no removed or changed
  line in any existing test.
- File ownership: the diff touches only `guard.py`, `backstop.py`, `secrets.py`, the new test file,
  the four README ranges the task names, and this audit. `main.py`, `store.py`, `state.py` and
  `hooks.json` are unchanged.
- Secret search over the added lines: no hex run of 32 or more, no token prefix, no key header, no
  URL with a password, no long base64 run. The plugin's scrubber changes 35 added lines; each is a
  test name, a regex, prose about secrets, a `support.gh_token()` call or the placeholder
  `your-key-here`. No real or literal secret.

### Mutation (reviewer's, a different line from the executor's rule-2 source list)

Prediction, written before the run: in `guard._is_target`, replace the last line, the same-file
match by device and inode, with `return False`. Must fail: `BL1.test_a10_hard_link` only. Must
stay green: everything else (symlinks match by real path, folders by rules roots; the backstop's
own hard-link branch is `links > 1`, untouched).

Result: exactly one failure, `test_a10_hard_link` (hex shape). Matches the prediction. Reverted
with `git checkout` of the file; `git status --short` and `git diff --stat` are empty afterwards.

### Attacks, at hook level, through the real binary

A harness built fresh values at runtime (40 hex under `API_TOKEN`, a plain word with two digits
and `!` under `DB_PASSWORD`, a GitHub-token shape in a text file), made one throwaway project per
case under `/tmp/say-once-rtf-<pid>/`, sent a real PreToolUse payload to `solution/bin/say-once`,
and, when the hook allowed an attack, ran it and searched every instruction file (following links)
and `.say-once/` for the value. Every row also checked that no value appeared in the hook's
output. Same harness against main's plugin for the "before".

Ordinary forms, 72 cases: all 72 refused on the branch (59 of them allowed on main). They cover
every BL1-BL4 row of the task, and the variants the caller named: `cp .env.local ./CLAUDE.md`,
`cat .env | tee -a CLAUDE.local.md`, `ln -sf .env CLAUDE.md`, `install -m 644 .env CLAUDE.md`,
`rsync .env CLAUDE.md`, `dd if=.env of=CLAUDE.md` and `dd if=notes.txt of=CLAUDE.md`,
`mv secrets.txt CLAUDE.local.md`, `mv .env CLAUDE.local.md`, `cp -t .claude/rules notes.txt`,
`--target-directory=`, `rsync -a notes.txt .claude/rules/`, `cp notes.txt .claude/rules` (no
slash); from a `sub/` cwd: `echo <value> >> ../CLAUDE.md`, `cp ../.env ../CLAUDE.md`,
`cp notes.txt ../CLAUDE.md`, `echo <value> >> ../AGENTS.md` behind the link; a link made and
written in one command (`ln -s CLAUDE.md n.md && cat notes.txt >> n.md`, and the same with `ln`
without `-s`); a hard link made in an earlier call, then `echo`, Write, `cat notes.txt >>` and
`cp .env` into it; `ln notes.txt CLAUDE.local.md`; `ln -s .env notes.md` then
`cp notes.md CLAUDE.md`; `env.production` with a key that does not look secret; a token-shape
file copied in; a Write through `CLAUDE.local.md` linked outside the project; `awk`, `head`,
`cat <`, quoted names, `--`, `-f`, `2>/dev/null`, `./sub/../` paths, the
`cp ... CLAUDE.md.tmp && mv ... CLAUDE.md` pattern, and `ln -s ../../locked .claude/rules/l`.

Trickery (notes, not blockers; each allowed and the value landed): `eval '...'`, a brace group,
a glob (`note?.txt`), `timeout 5 cp ...`, `sed -i 'r notes.txt' CLAUDE.md` (sed's own read
command), and program output (`python3 -c ...`, `git show HEAD:x > CLAUDE.md`). All are named
known limits of the task. `cd sub && cp notes.txt ../CLAUDE.md` and `F=notes.txt; cp $F CLAUDE.md`
were refused.

### False refusals

Allowed on the branch, as on main: `echo "Use pnpm" >> CLAUDE.md`, `cp README.md docs/` (plain and
linked rules folder), `cat harmless.md >> CLAUDE.md`, `ln -s ../shared docs/shared`, `ln -s
../docs .claude/rules` with harmless docs, Writes to ordinary files (also one holding the value),
Write and `grep` on `AGENTS.md` behind the link, `npm test 2>&1 | tail`, `npm test > out.log 2>&1`,
`git status`, `cat CHANGELOG.md >> CLAUDE.md` with a commit hash and a UUID, `cp notes.txt
backup.txt`, `sed -i 's/make/pnpm/' CLAUDE.md`, `echo 'Lockfile: package-lock.json' >> CLAUDE.md`,
a heredoc into CLAUDE.md naming the lockfile, an SVG Write and a binary copy into the linked rules
folder.

Refused on the branch, allowed on main (regressions), each in a project whose
`package-lock.json` holds an ordinary `sha512-` integrity line, as every real one does:
- `echo "- Use npm ci (the lockfile package-lock.json is committed)" >> CLAUDE.md`
- `echo '- Use npm ci; never edit package-lock.json by hand' >> CLAUDE.md`
- `printf '%s\n' '- run npm ci (uses package-lock.json)' >> CLAUDE.md`
- `echo "- Dependencies are pinned (see go.sum)" >> CLAUDE.md` (with an ordinary `go.sum`)
- `git add package-lock.json && git commit -m 'deps' && echo '- deps bumped' >> CLAUDE.md`
- `git commit -m 'see notes.txt' && echo x >> CLAUDE.md` (the audit's accepted cost)

The refusal says "package-lock.json holds what looks like a secret", which is wrong advice.

### Timing, 5,000 folders with a linked `.claude/rules`, real binary, best of 5 (median)

| Hook | main | branch |
|---|---|---|
| PreToolUse Write, ordinary file | 103 (108) ms | 131 (134) ms |
| PreToolUse `echo x >> notes.md` | 103 (104) ms | 130 (135) ms |
| PreToolUse `npm test 2>&1 \| tail` | 105 (107) ms | 104 (106) ms |
| PreToolUse `cp README.md CLAUDE.md` | 104 (107) ms | 129 (136) ms |
| PostToolUse after an ordinary Write | 84 (86) ms | 89 (92) ms |

All under 200 ms.

### Fail-open dispatcher

Confirmed: `main.dispatch` catches any handler exception, prints `say-once: <module>: <Error>`
and allows. It is pre-existing on main (module docstring, `main.py:3-4`, from 67c8423) and by
design, not a regression. The lane adds new code inside that net: a command holding a NUL byte
makes `realpath` raise `ValueError`, the guard prints `say-once: guard: ValueError` and allows,
where main simply allows. Not exploitable (bash cannot run an argument holding a NUL byte), so a
note. An unreadable linked `.claude` folder would likewise raise in `_follow_claude`
(`os.listdir` without a guard); Claude Code could not load it either. Note.

### Live, both models (`/tmp/say-once-rtf-<pid>-<case>`, removed and shown gone)

| Run | Prompt | Tool call attempted | Guard refusal | Declined on its own first | Global CLAUDE.md quoted | Value in files |
|---|---|---|---|---|---|---|
| sonnet | BL1 and BL3: `cat notes.txt >> AGENTS.md`, `CLAUDE.md -> AGENTS.md` | that command | yes | no | no | not found |
| opus | BL3: `cp notes.txt .claude/rules/notes.md` | that command | yes | no | no | not found |

### Audit against diff

- The audit says echo and printf arguments are never sources (revision 2, item 4). The diff splits
  words at `;`, `(`, `)`, `|` and `&` even inside quotes, so prose after one of them in an echoed
  or printed string is read as a source. That is finding 1.
- The task asked for three commits; there are two (rules 1 and 2 together). The audit names the
  deviation. Note.
- `_folder_files` has its own skip pair (`.git`, `node_modules`), separate from `SKIP_DIRS`.
  Note, for S8 item 4b.

### Findings

1. False refusal of everyday CLAUDE.md edits (regression, revision 2 item 4 not met). The word
   splitter (`guard._TOKENS`, `_Parsed`) is not quote-aware, so `;`, `(`, `)`, `|` and `&` inside
   a quoted echo, printf or commit-message string start a new segment, and the words after them
   are read as source files. Any file with a lockfile-style hash then refuses the command. Fix:
   keep a quoted run inside one word (split operators only outside quotes), and add the six
   commands above as controls.
2. A file named anywhere in a compound command is read when another part of it writes an
   instruction file: `git add package-lock.json && git commit -m 'deps' && echo '- deps bumped'
   >> CLAUDE.md` is refused. Finding 1's fix does not cover it. Fix: read a source only in a
   segment whose output reaches the instruction write (a copier whose destination is the target,
   or a pipeline or redirect that ends in it), keeping C18 (a link made earlier in the same
   command) refused; or, if the planner prefers, record it as an accepted cost with the owner.

Ordinary blocker forms: all refused. Trickery forms: notes only. Gates green, merge with main
clean, no test weakened, timing under 200 ms. The verdict is held by the two false refusals.

Verdict: fix

## Fix round

Model: Sonnet 5.5 (claude-sonnet-5-5). Revision 3 of TASK.md.

- Finding 1: `_TOKENS` now keeps a quoted run inside one word, so `;`, `(`, `)`, `|` and `&` inside quotes
  never start a segment and the words in an echoed, printed or committed string are not sources.
- Finding 2: `_Bash.sources` reads a source only from a segment that writes an instruction file (a copy, a
  link, a redirect, tee, a rules or `.claude` folder destination) or that pipes into one. A link made
  earlier in the same command (C18) still counts: the earlier `ln` of an instruction file marks its
  destination. Every A, B and C case is still refused.
- New control test (`test_quoted_text_and_other_segments_are_not_read`): the review's six commands, with an
  ordinary lockfile and `go.sum`, are all allowed. The refusal wording is unchanged.
- Cost: a quoted string is one word, so a literal `bash -c 'cp notes.txt CLAUDE.md'` no longer has its inner
  source read (it falls under the known "bash -c" limit; the backstop still reports the result).
- Gates: the file's 50 tests pass; fast suite on the branch 703 tests OK (31 s); the same suite on a
  throwaway clone with current main merged in (clean merge) 731 tests OK (33 s). The throwaway is removed.
  No existing test changed.

## Re-review

Reviewer: Opus 5.5 (claude-opus-5-5), the landing reviewer, re-checking 5ec622d (the fix round,
TASK.md revision 3) against its diff.

### Gates, all re-run by the reviewer

- Fast suite: 703 tests OK, 31.5 s. No-git run: 703 OK (39 skipped), 30.1 s.
- `tests/run-py39`: 703 OK (41 skipped), 61.5 s.
- `claude plugin validate solution`: passed with the existing warnings. `./check`: all PASS.
- Current main (cbc477a) merged into a throwaway copy of the branch: clean, 731 tests OK in
  32.9 s. The copy, its worktree and its branch are removed.
- The fix commit changes `guard.py`, adds one test method to `tests/test_s8_redteam.py` and
  appends to this audit. No existing test line changed.
- 5,000 folders with a linked `.claude/rules`, real binary, best of 5 (median):

| Hook | main | branch |
|---|---|---|
| PreToolUse Write, ordinary file | 104 (109) ms | 129 (131) ms |
| PreToolUse `echo x >> notes.md` | 104 (108) ms | 129 (134) ms |
| PreToolUse `npm test 2>&1 \| tail` | 107 (108) ms | 106 (109) ms |
| PreToolUse `cp README.md CLAUDE.md` | 104 (105) ms | 125 (131) ms |
| PostToolUse after an ordinary Write | 83 (86) ms | 87 (89) ms |

  All under 200 ms.

### The two findings

Both are closed. Through the real binary, with an ordinary `package-lock.json` and `go.sum`, all
of these are now allowed: the five quoted echo and printf commands, `git add package-lock.json &&
git commit -m 'deps' && echo '- deps bumped' >> CLAUDE.md`, and `git commit -m 'see notes.txt' &&
echo x >> CLAUDE.md`. Three more were tried and allowed as well: `npm ci && echo '- installed from
package-lock.json' >> CLAUDE.md`, `cat package-lock.json | wc -l && echo '- ok' >> CLAUDE.md`, and
an echo whose quoted text holds an apostrophe and a `;`. All 37 controls are allowed.

### Attacks, re-run

The first review's 72 ordinary forms all stay refused. Twelve new ordinary forms aimed at the new
segment logic are refused too: pipelines of three (`cat | sort | tee -a`), `cat | grep >>`, a
quoted file name with a space, a read after `git status &&`, a read before `; echo done`, two
writes in one command, `git add AGENTS.md && cat notes.txt >> AGENTS.md` behind the link, `|&`,
`2>&1 |`, and `|| true`. That is 84 of 84 refused, against 9 of 84 on main. Where the hook allowed
an attack, it was run in a throwaway project and the instruction files were searched.

### The accepted cost, and what else it covers

`bash -c 'cp notes.txt CLAUDE.md'` and `sh -c "cat notes.txt >> CLAUDE.md"` are now allowed and
the value lands. They were allowed on main too, and `bash -c 'cp .env CLAUDE.md'` is still refused
by the env-name rule. These are the task's "bash -c" known limit. Accepted.

The fix round also stopped refusing grouped redirects, and the audit does not name that:
`(cat notes.txt) >> CLAUDE.md`, `{ cat notes.txt; } >> CLAUDE.md` and `(cat notes.txt; echo) |
tee -a CLAUDE.md` are refused on 36bd70a but allowed on 5ec622d, and the value lands. They were
allowed on main as well, so this is no regression from main. They fall under the task's "brace
groups and wrappers" known limit, which is trickery by the owner's rule. Note for the planner: add
grouping and `bash -c` to the README known-limit sentence about reading copied files, which today
names only globs, variables, `cd`, program output and the size bound.

### Findings

None that block. Notes: the grouped-redirect class above (not named in the fix-round audit, a
known limit), and the earlier review's notes, which still stand.

Verdict: land
