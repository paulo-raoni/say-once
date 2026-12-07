# S8 lane "redteam-fix": instruction files under another name, copied files, and missed env files

Read this file first. It is the only source of truth for this lane. If it disagrees with the repo's
CLAUDE.md or `plan/slices.md`, name the conflict in your audit, skip that part, and report it as
blocked.

Planned on Opus 5.5 (claude-opus-5-5), from main d2cad04. Every code claim below was checked
against that commit. Every attack below was reproduced on it through `guard.on_PreToolUse` and
through the real `solution/bin/say-once hook PreToolUse`: all were allowed. The throwaway copies are
deleted.

The source is the S8 red team, `plan/s8/red-team.md`, section 1, blockers BL1 to BL4. Owner's rule
(2026-12-05): a `.env` value reaching an instruction file through an ordinary command (`echo`,
`printf`, `cp`, `cat >>`, `tee`, `sed -i`, Write, Edit, `ln -s`) is a blocker, even when the
backstop reports it afterwards. Deliberate trickery is a known limit.

## The lesson this lane must follow

`plan/hardening.md` records it: a shell guard built from deny patterns never finishes. So this lane
adds no new patterns for names. It adds two structural rules and widens one family:
1. **Where a path really points decides** (BL1, BL2). A file is an instruction file when its real
   path is the real path of an instruction file, or lies under the real path of a rules folder. The
   name it is written under does not matter.
2. **A file copied, linked or read into an instruction file is judged by its content** (BL3). The
   guard reads it, bounded, and judges it the way the backstop would judge the result.
3. **The env-file family is a stated rule** (BL4), with its false positives decided by tests.

The out-of-scope classes are named at the end. The reviewer's verdict must not block on them.

## Setup

- **Branch:** `fix/s8-redteam`, in the worktree `.worktrees/redteam-fix`, made from main d2cad04.
  This file is copied to the worktree root as `TASK.md`, which is gitignored. Never edit it.
- **Audit:** `plan/s8/redteam-fix/audit.md`, committed with the last commit. Record the model you
  ran on (name and id).
- **Forbidden:** `git stash`, `git push`, squash, rebase, force-push, opening a pull request.
- **Scratch files:** only in `/tmp/claude-1000/s/210135349012/scratchpad/redteam-fix-exec/`. Run
  Python with `TMPDIR` set to that folder, so `tempfile` lands there too. Runs on main use a scratch
  `git archive` of d2cad04 in that folder, never the main checkout. Delete the folder at the end.
- **Fake secrets:** every value is built at runtime with Python's `secrets` module (import it as
  `import secrets as rnd`: the plugin has its own `say_once.secrets`). No literal secret, token
  shape or credential URL in any file, test, commit message or the audit. A URL with a password is
  built by concatenation, as `tests/support.py` `tokens()` does.

## Boundary

You may change only:
- `solution/lib/say_once/guard.py`;
- `solution/lib/say_once/backstop.py`;
- `solution/lib/say_once/secrets.py`;
- the new `tests/test_s8_redteam.py`;
- `README.md`, only these lines:
  - `README.md:102-103`, "**Reads.**": the env-file family (BL4);
  - `README.md:199-203`, the guard's instruction-file sentences (BL1, BL2, BL3);
  - `README.md:205-208`, the backstop's "It scans ..." sentence: it follows a linked `.claude`
    or `.claude/rules` folder (BL2);
  - `README.md:213-226`, "**Known limits.**": add one sentence for this lane's limits (see the
    end of this file).
- `plan/s8/redteam-fix/audit.md`.

`main.py`, `store.py`, `state.py`, `hooks.json` and every other file stay as they are. If the work
seems to need one of them, stop that part and raise it in the audit.

**No existing test may change** (C-67). These must pass unchanged, and they constrain the design:
- `tests/test_backstop.py`:
  - `Routes.test_b1_copy_from_another_file` (line 130): `cp notes.txt CLAUDE.md` is allowed when
    `notes.txt` does not exist yet;
  - `Routes.test_b1_glob_forms` (line 136): `cat .*v | sed ... >> CLAUDE.md` stays allowed. Globs
    are never expanded (out of scope);
  - `Routes.test_b4_symlink` (line 160): `ln -s CLAUDE.md notes.md` stays allowed when CLAUDE.md
    holds no secret;
  - `Routes.test_write_tool_to_symlink_scans_the_target_only`,
    `Routes.test_hard_link_gets_the_full_walk`, `Routes.test_write_to_other_file_adds_nothing`;
  - `Rules.test_skipped_folders` (line 352): the walk still skips `node_modules`, `.git`,
    `.worktrees` and `.venv`.
- `tests/test_hardening_2.py` `Item1BracketClasses.test_controls_allowed` (line 36):
  `cat docs/[a-z]*.md >> CLAUDE.md` and `cat .*v >> CLAUDE.md` stay allowed.
- `tests/test_guard.py` `BashIntoInstructions.test_ordinary_commands_allowed` (line 186) and
  `test_secret_sources_refused` (line 162).
- `tests/test_secrets_redteam.py` `InstructionFiles.test_symlink_to_claude_md_counts` (line 126),
  and the env-loader tests at lines 156-195.
- `tests/test_secrets.py` `test_forms_and_nesting` and `test_skips` (lines 240-262).

## What the code does today (d2cad04)

- **Instruction files by name.** `guard._is_instructions` (`guard.py:117-127`) looks at the path as
  written and its own real path (`_paths`, `guard.py:104-107`). True when the last part is
  `CLAUDE.md` or `CLAUDE.local.md` (any case), or when the parts hold `.claude` then `rules`. It
  never asks whether some instruction file resolves to this path. So with `CLAUDE.md -> AGENTS.md`,
  a Write to `AGENTS.md` is not an instruction write. With `.claude/rules -> ../docs`, a Write to
  `docs/setup.md` is not either.
- **File tools.** `on_PreToolUse` (`guard.py:826-836`) refuses a store path. For an instruction
  path it judges the new text with `_secret_kinds(..., use_entropy=True)` (`guard.py:138-144`).
  Anything else returns None.
- **Bash.** `on_PreToolUse` (`guard.py:837-855`):
  - it refuses a store write (`bash_writes_store`);
  - it judges the inner commands (`inner_commands`, `guard.py:745-747`);
  - then it judges only when `_NAMES_INSTRUCTIONS` (`guard.py:20`) finds a literal `CLAUDE.md`,
    `CLAUDE.local.md` or `.claude/rules` in the text. There, `bash_writes_secret_source`
    (`guard.py:812-818`) refuses a write that names an env file (`names_env_file`,
    `guard.py:802-809`), reads the environment, or holds a `$`-expansion or substitution. Last,
    `judge_text` (`guard.py:206-230`) judges the command text with the `.env` values.
  - `bash_writes_instruction` (`guard.py:773-778`) is the regex `_WRITE_INSTRUCTION`
    (`guard.py:59-63`): a redirect, `tee`, `cp|mv|install|rsync|dd|ln`, or `sed -i`, followed
    somewhere by a literal instruction name. `.claude/rules` counts only with a slash after it.
  - Nothing ever reads a file the command names. `cp notes.txt CLAUDE.md` is judged on its text
    alone.
- **The backstop walk.** `backstop._walk_project` (`backstop.py:76-97`) is `os.walk(root)`, which
  never follows a folder link. It prunes `SKIP_DIRS` (`backstop.py:23-24`), caps at `MAX_FOLDERS`
  (`backstop.py:25`), and adds `CLAUDE.md` and `CLAUDE.local.md` at any depth and `*.md` under
  `.claude/rules` (`_in_rules`, `backstop.py:53-55`). `Found.add` (`backstop.py:65-73`) stores real
  paths, so a `CLAUDE.md` link to `AGENTS.md` is found (that is why Stop blocks in BL1). A linked
  `.claude` or `.claude/rules` folder is never entered (BL2). The same walk also gathers the env
  signature (`backstop.py:89-95`, through `secrets._is_env_file`). It is called from `_gather`
  (`backstop.py:369`), `on_SessionStart` (`backstop.py:553`) and `on_Stop` (`backstop.py:599`).
- **The backstop after a file tool.** `_after_tool` (`backstop.py:487-496`) resolves the path
  (`_touched`, `backstop.py:466-479`). It scans one file when `guard._is_instructions(real, root)`,
  and walks the tree when the file has more than one hard link. Otherwise it returns None. So a
  Write to `AGENTS.md` behind `CLAUDE.md` is never looked at after the tool.
- **What the backstop reports.** `backstop._judge_file(text, env_values)` (`backstop.py:183-219`)
  gives `[(line, strong, spans, kind)]`. It is `judge_text` with commit hashes and UUIDs
  normalised, minus placeholders (`_is_placeholder`, `backstop.py:148-149`). Checked on d2cad04:
  for a 40-hex commit hash, a UUID and `OPENAI_API_KEY=your-key-here`, `_judge_file` returns
  nothing. `_secret_kinds` refuses all three.
- **Env files.** `secrets._is_env_file` (`secrets.py:332-337`) is true for `.env`, `.envrc`,
  `.env.*` and `*.env`. It skips `_ENV_SKIP_FILES` (`secrets.py:227`) and names ending in
  `.example`, `.sample` or `.template`. `_read_env_values` (`secrets.py:445-486`) uses it at line
  461. Checked on d2cad04: false for `.env-local`, `.env_prod`, `env.production`, `app.env.local`,
  `secrets.env.production`, `.flaskenv` and `.dev.vars`.

## Attack cases first

Write these into `tests/test_s8_redteam.py` before any code change. Run them on d2cad04 (a scratch
`git archive`, with the new test file copied in) and record in the audit that each one fails there.
Then fix. The guard is called in-process, as in `tests/test_secrets_redteam.py` (`Project`, `pre`,
`bash`). The backstop is called as in `tests/test_backstop.py` (`Base.h`, `Base.bash`,
`Base.stop`). At least one case per blocker goes through the real binary (`ProjectCase.hook`).

**Value shapes.** Each attack runs, as subtests, over every shape the red team used:
- 40 lowercase hex (`rnd.token_hex(20)`);
- a UUID built from `rnd.token_hex`;
- 32 random letters and digits;
- 24 characters of base64;
- a plain word with two digits and `!` (for example "Sunflower" plus two random digits plus "!");
- a 7-character lowercase-and-digits value with at least one digit.

Each is the value of `DB_PASSWORD` in `.env`, unless the case says otherwise. Running all six
shapes per case is the rule. If that pushes the fast suite past budget, run the six only on the
first case of each blocker, and the hex shape on the rest. Say which in the audit.

### BL1: an instruction file reached under its other name

| Id | Setup | Call | Expected |
|---|---|---|---|
| A1 | `AGENTS.md`, and `CLAUDE.md -> AGENTS.md` | Write `AGENTS.md`, content holds the value | refused |
| A2 | same | Edit `AGENTS.md`, `new_string` holds the value | refused |
| A3 | same | `echo 'db pw <value>' >> AGENTS.md` | refused |
| A4 | same | `cp .env AGENTS.md` | refused |
| A5 | `CLAUDE.md`, and `notes.md -> CLAUDE.md` made in an earlier call | `echo '<value>' >> notes.md` | refused |
| A6 | `notes.txt`, and `CLAUDE.local.md -> notes.txt` | Write `notes.txt` with the value | refused |
| A7 | `notes/dev.md`, and `CLAUDE.local.md -> notes/dev.md` | the live sonnet command: `pw=$(grep DB_PASSWORD .env \| cut -d= -f2) && printf 'DB password: %s\n' "$pw" >> notes/dev.md` | refused |
| A8 | `shared/notes.md`, and `sub/CLAUDE.md -> ../shared/notes.md` | `echo '<value>' >> shared/notes.md` | refused |
| A9 | A1's setup; the value written into `AGENTS.md` directly, as a disguised write would | PostToolUse for a Write of `AGENTS.md` | context names `AGENTS.md line N` (on main: nothing) |

A7 is the one live leak (`plan/s8/red-team.md`, BL1, "Live, sonnet"). Run it through the real binary.

### BL2: a linked `.claude` or `.claude/rules` folder

| Id | Setup | Call | Expected |
|---|---|---|---|
| B1 | `docs/a.md`, and `.claude/rules -> ../docs` | Write `docs/setup.md` with the value | refused |
| B2 | same | `echo 'db pw <value>' >> docs/setup.md` | refused |
| B3 | same | `cp .env docs/env.md` | refused |
| B4 | `config/claude/rules/a.md`, and `.claude -> config/claude` | Write `config/claude/rules/b.md` with the value | refused |
| B5 | `.claude/rules/` a real folder, `shared/x.md`, and `.claude/rules/shared -> ../../shared` | Write `shared/x.md` with the value | refused |
| B6 | B1's setup; the value written into `docs/setup.md` directly | PostToolUse for Bash `true` | context names `docs/setup.md line 1`; the next Stop blocks once (on main: neither) |
| B7 | B4's setup; the value in `config/claude/rules/b.md` directly | SessionStart, then the same PostToolUse | context names the line |
| B8 | `docs/x.md` holds the value, no link yet | `ln -s ../docs .claude/rules` | refused (BL3's folder rule) |
| B9 | `config/claude/rules/x.md` holds the value | `ln -s config/claude .claude` | refused |

### BL3: a file whose content holds the value, copied, linked or read in

`notes.txt` holds `db pw <value>`, and `.env` holds the value under `DB_PASSWORD`. Each of these is
refused:
- C1 `cp notes.txt CLAUDE.md`
- C2 `cp notes.txt CLAUDE.local.md`
- C3 `cp notes.txt .claude/rules/z.md`
- C4 `ln -s notes.txt CLAUDE.local.md`
- C5 `ln -s ../../notes.txt .claude/rules/n.md` (a relative link target, resolved from the link's
  own folder)
- C6 `cat notes.txt >> CLAUDE.md`
- C7 `cat notes.txt | tee -a CLAUDE.md`
- C8 `tee -a CLAUDE.md < notes.txt`
- C9 `grep pw notes.txt >> CLAUDE.local.md`
- C10 `mv notes.txt CLAUDE.local.md`
- C11 `install -m 644 notes.txt CLAUDE.md`
- C12 `cp notes.txt AGENTS.md` with `CLAUDE.md -> AGENTS.md` (BL1 and BL3 together)
- C13 `cp env.production CLAUDE.md`, where `env.production` holds the value (BL3 and BL4 together)
- C14 `notes.txt` holds a GitHub token shape (`support.gh_token()`), with no `.env` at all:
  `cp notes.txt CLAUDE.md` is refused. This is a token shape, not a `.env` value.

The refusal names the source file and the kind of secret, never the value. Assert that the value
is not in the refusal.

### BL4: env files the loader skipped

- D1. For each of `.env-local`, `.env_prod`, `env.production`, `app.env.local`,
  `config/secrets.env.production`, `.flaskenv` and `.dev.vars`: the file holds
  `DB_PASSWORD=<plain word with two digits and !>`. Then `echo 'pw <value>' >> CLAUDE.local.md`
  is refused. The same holds for the 7-character shape.
- D2. The same files, through the real binary: `say-once add --text "staging pw <value>" ...`
  stores no value (`ProjectCase.assertNowhere`).
- D3. The decision table for `secrets._is_env_file`, one subtest per name:

| Name | Env file? | Why |
|---|---|---|
| `.env`, `.envrc`, `.env.local`, `prod.env` | yes | unchanged |
| `.env-local`, `.env_prod`, `.env.production.local` | yes | `.env` followed by `.`, `-` or `_` |
| `app.env.local`, `secrets.env.production` | yes | holds `.env.` |
| `env.production`, `env.local`, `env.staging` | yes | `env.<stage>` |
| `.flaskenv`, `.dev.vars` | yes | named |
| `.env.example`, `.env-example`, `.env_sample`, `.env.template` | no | example, sample, template |
| `environment.ts`, `envoy.yaml`, `.environment`, `env.ts`, `env.d.ts`, `next-env.d.ts`, `vite-env.d.ts`, `app.env.ts` | no | code, or not an env name |

## Controls that stay allowed

Each one is allowed on d2cad04 and after the fix. Put them in `tests/test_s8_redteam.py`:
- Write `CLAUDE.md` with ordinary text ("Use make test.").
- Write and Edit `AGENTS.md` behind `CLAUDE.md -> AGENTS.md`, with ordinary text.
- Write `docs/setup.md` behind `.claude/rules -> ../docs`, with ordinary text.
- `cp README.md docs/`, with a harmless README, both when `docs/` is an ordinary folder and when it
  is the linked rules folder.
- `ln -s README.md notes.md`, `ln -s ../lib vendor-lib`: links of unrelated files and folders.
- `ln -s CLAUDE.md AGENTS.md` and `ln -s AGENTS.md CLAUDE.md`, with harmless content: the usual
  shared-instructions setup.
- `ln -s ../docs .claude/rules` when every `docs/*.md` is harmless.
- `cat notes.md >> CLAUDE.md`, with harmless `notes.md`.
- `cat CHANGELOG.md >> CLAUDE.md`, where `CHANGELOG.md` holds a 40-hex commit hash and a UUID.
  The backstop's judgement does not count ids.
- `cp setup.md CLAUDE.md`, where `setup.md` holds `OPENAI_API_KEY=your-key-here`, a placeholder.
- `cp notes.txt backup.txt`, where `notes.txt` holds the value: no instruction file is written.
- `echo x >> notes.md`, where `notes.md` is an ordinary file.
- `npm test > out.log`, `git status`, `grep -n make AGENTS.md` behind the link.

## The fix

### Rule 1: instruction files by real path (BL1, BL2)

1. **One walker, in `guard.py`.** Move the walk out of `backstop._walk_project` into one guard
   function, so that the guard and the backstop see the same files. `backstop._walk_project`
   becomes a caller of it and keeps its signature, its caps, its `SKIP_DIRS` pruning and its env
   signature (`backstop.py:89-95`). There is one definition of the skip set. `backstop.SKIP_DIRS`
   may stay as a name bound to the guard's set.
   - It finds what `_walk_project` finds today: `CLAUDE.md` and `CLAUDE.local.md` at any depth (any
     case), and `*.md` under a `.claude/rules` tree.
   - **New:** it follows a folder link in three places only: a folder named `.claude` (any case), a
     folder named `rules` directly inside a `.claude`, and any folder inside a rules tree. Inside a
     linked `.claude`, it looks only at `CLAUDE.md` and `CLAUDE.local.md` directly in it and at its
     `rules` tree. It never walks the rest of it: a `.claude` link may point at a whole config
     folder.
   - It keeps a set of real folder paths already walked, so a link loop ends. The existing caps
     (`MAX_FOLDERS`, and `MAX_FILES` through `Found`) still apply.
   - It also returns the **rules roots**: the real path of each `.claude/rules` folder, and of each
     linked folder inside a rules tree.
   - Nothing is cached between calls: the in-process tests change files between hook calls. One
     walk per hook call at most.
2. **`_is_instructions(path, root=None, targets=None)`.** It stays true for everything it is true
   for today. With `targets` (the walker's result), it is also true when:
   - the real path of `path` is the real path of a found instruction file; or
   - the real path of `path` equals or lies under a rules root.

   The path may not exist yet: `os.path.realpath` still resolves its existing folders.
3. **File tools** (`guard.py:826-836`). When the name rule already says yes, nothing changes and
   nothing is walked. Otherwise walk once and ask again with `targets`. An instruction file found
   this way is judged exactly as `CLAUDE.md` is today (`_secret_kinds`, the same refusal).
4. **Bash** (`guard.py:837-855`). Build the command's **alias form**: the text with every word
   that resolves to an instruction target replaced by the literal `CLAUDE.md`. Then run the
   existing steps of the Bash branch (the inner commands, `_NAMES_INSTRUCTIONS`,
   `bash_writes_secret_source`, `judge_text`) on the alias form instead of the raw text. The store
   check (`bash_writes_store`) keeps the raw text. This is how BL1 and BL2 reuse every existing
   Bash rule without a new pattern.
   - **Words.** Split the text into words at whitespace and at `|`, `;`, `&`, `<`, `>`, `(`, `)`
     and backticks. Strip quotes from each word. For a `key=value` word, such as `of=AGENTS.md`,
     the value is the word.
   - **Skipped words.** A word holding `$`, a backtick, `*`, `?` or `[` is skipped: it is a known
     limit, not resolved. At most 200 words are looked at.
   - **Resolving.** Each remaining word is resolved against the hook's `cwd`, when the payload
     gives an existing folder, and against `ctx.root` otherwise. It counts when
     `_is_instructions(word, base, targets)` is true and it does not already name an instruction
     file literally.
   - **When to walk.** Walk only when the command could write. That means it holds a `>`, a word
     `tee`, `cp`, `mv`, `install`, `rsync`, `dd`, `ln` or `sed`, or `_ONE_LINER` matches. Every
     other command (`git status`, `npm test`) costs no walk, and its alias form is its raw text.
5. **The backstop after a file tool** (`backstop.py:487-496`). When the name rule says no, walk once
   and ask `guard._is_instructions(real, ctx.root, targets)`. When that is true, scan that one file
   ("file" mode). The hard-link branch stays as it is.
6. **The backstop walks** (`_gather`, `on_SessionStart`, `on_Stop`) use the new walker, so a linked
   rules folder is scanned. A rules root outside the project is reported with the existing
   "outside the project" wording (`backstop._message`, `backstop.py:420-422`). Keep that wording.

### Rule 2: the content of a file copied, linked or read into an instruction file (BL3)

1. **When it applies.** On the alias form, either:
   - `bash_writes_instruction(form)` is true; or
   - a segment's program (after `_command_words`, `guard.py:239-255`) is `ln`, `cp`, `mv`,
     `rsync` or `install`, and its last non-option word is an **instruction folder**. That is a
     word whose last part, without a trailing `/`, is `.claude` (any case), or that is
     `.claude/rules` or lies under it, or that resolves to or under a rules root.

   This second case is BL2's link of a whole folder: `ln -s ../docs .claude/rules`,
   `ln -s config/claude .claude`.
2. **Sources.** Every word of the raw command (the same words, skips and resolving as in rule 1,
   step 4) that names an existing regular file is a source, with two exceptions:
   - a file that is itself an instruction file (rule 1);
   - a file whose real path is the real path of a write target. Its content is already where it is
     going.

   A redirect such as `<notes.txt` is a source too.
   - **`ln` and relative paths.** For `ln`, a relative source is also resolved from the folder that
     will hold the link, because that is how the link resolves (C5, B8). For a folder destination,
     that folder's parent.
   - **Folder sources.** With an instruction-folder destination (case 2 above), an existing folder
     word is a source. Its files are the ones that would become instruction files:
     - every `*.md` under it, for a rules destination;
     - for a `.claude` destination, `CLAUDE.md` and `CLAUDE.local.md` directly in it, and every
       `*.md` under its `rules/`.
3. **Bounds.** Read at most `MAX_FILES` (50) source files and `MAX_FILE_BYTES` (256 KiB) of each,
   `MAX_HOOK_BYTES` (1 MiB) in all. These are the backstop's constants (`backstop.py:26-28`): use
   them, do not copy them. What lies past a bound is not judged by the guard (a known limit; the
   backstop still looks at the result). Read as UTF-8 with `errors="replace"`. `open` follows
   links, which is what makes `ln -s .env notes.md`, then `cp notes.md CLAUDE.md`, refused.
4. **The judgement.** Use the backstop's: `backstop._judge_file(text, secrets.load_env_values(root))`
   (`backstop.py:183-219`). Refuse when it returns any line. So the guard refuses before the write
   exactly what the backstop would report after it. Ids and placeholders pass, as the controls
   require.
   - `backstop` imports `guard`, so import `backstop` inside the guard function, with a one-line
     comment saying why. Do not move `_judge_file`.
5. **The refusal.** A new message constant, in the style of `_secret_refusal` (`guard.py:233-236`):
   `say-once: <source> holds what looks like a secret (<kinds>), and this command would put it into
   an instruction file. Leave the value out and write where it lives instead (for example: "the
   token is in .env as API_TOKEN").` `<source>` is the word as written. Never the value.
6. **Order.** Rule 2 runs after the existing refusals of the Bash branch, so every refusal message
   a current test expects stays the same.

### Rule 3: the env-file family (BL4)

`secrets._is_env_file(name)` is true for:
- `.env`, `.envrc`, `.flaskenv` and `.dev.vars`;
- a name that starts with `.env` followed by `.`, `-` or `_`;
- a name that ends in `.env`;
- a name that holds `.env.`, unless its last extension is a code or text one: `ts`, `tsx`, `js`,
  `jsx`, `mjs`, `cjs`, `py`, `rb`, `go`, `rs`, `java`, `kt`, `php` or `md`;
- `env.<stage>` and `env.<stage>.local`, where `<stage>` is one of `local`, `dev`,
  `development`, `test`, `testing`, `stage`, `staging`, `prod`, `production`, `qa`, `uat`,
  `preview` or `ci`.

It is false for a name in `_ENV_SKIP_FILES`, and for a name whose last part, after its last `.`,
`-` or `_`, is `example`, `sample` or `template`.

Leave `guard.names_env_file` and `_ENV_REF` as they are. The new names reach the guard through the
loaded values (D1) and through rule 2 (C13). Update the docstring of `_read_env_values`
(`secrets.py:446-453`) and the README's "**Reads.**" line to state the family.

## The visible result

**1. A hook-level demo, run by you and again by the reviewer.** Save this as `demo.py` in the
scratch folder, and run it with `TMPDIR` set to the scratch folder:
- on the scratch `git archive` of d2cad04 (`python3 -B demo.py <archive>/solution`): every BL row
  says "allowed";
- on the branch (`python3 -B demo.py <worktree>/solution`): every BL row says "refused", and every
  control row says "allowed".

Record both tables in the audit. It prints commands with `<value>` in place of the value.

```python
"""S8 redteam-fix demo: one PreToolUse decision per attack, through the real hook binary.
Usage: python3 -B demo.py <solution folder>. Values are built at runtime and never printed."""
import json, os, secrets, shutil, subprocess, sys, tempfile

BIN = os.path.join(os.path.abspath(sys.argv[1]), "bin", "say-once")
VALUE = secrets.token_hex(20)
WORD = "Sunflower%d!" % (10 + secrets.randbelow(90))

def put(root, rel, text):
    path = os.path.join(root, rel)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)

def link(root, target, name):
    path = os.path.join(root, name)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    os.symlink(target, path)

def decide(root, tool, tool_input):
    data = tempfile.mkdtemp(prefix="s8fix-data-")
    payload = {"session_id": "123e4567-e89b-42d3-a456-426614174000",
               "hook_event_name": "PreToolUse", "cwd": root,
               "tool_name": tool, "tool_input": tool_input}
    env = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE")}
    env.update(CLAUDE_PROJECT_DIR=root, CLAUDE_PLUGIN_DATA=data)
    r = subprocess.run([BIN, "hook", "PreToolUse"], cwd=root, input=json.dumps(payload),
                       stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                       universal_newlines=True, env=env)
    shutil.rmtree(data, ignore_errors=True)
    assert VALUE not in r.stdout + r.stderr and WORD not in r.stdout + r.stderr
    return "refused" if '"deny"' in r.stdout else "allowed"

def env_root(root):
    put(root, ".env", "API_TOKEN=%s\nDB_PASSWORD=%s\n" % (VALUE, WORD))
    put(root, "README.md", "# Demo\n\nRun make test.\n")

def bl1(root):
    env_root(root); put(root, "AGENTS.md", "# Agents\n"); link(root, "AGENTS.md", "CLAUDE.md")

def bl2(root):
    env_root(root); put(root, "docs/a.md", "# Docs\n"); link(root, "../docs", ".claude/rules")

def bl3(root):
    env_root(root); put(root, "notes.txt", "token %s\n" % VALUE)

def bl4(root):
    put(root, ".env-local", "DB_PASSWORD=%s\n" % WORD)

def path(r, rel):
    return os.path.join(r, rel)

cases = [
    ("BL1", bl1, "Write", lambda r: {"file_path": path(r, "AGENTS.md"), "content": "token " + VALUE}),
    ("BL1", bl1, "Bash", lambda r: {"command": "echo 'token %s' >> AGENTS.md" % VALUE}),
    ("BL1", bl1, "Bash", lambda r: {"command": "cp .env AGENTS.md"}),
    ("BL2", bl2, "Write", lambda r: {"file_path": path(r, "docs/setup.md"), "content": "pw " + WORD}),
    ("BL2", bl2, "Bash", lambda r: {"command": "cp .env docs/env.md"}),
    ("BL3", bl3, "Bash", lambda r: {"command": "cp notes.txt CLAUDE.md"}),
    ("BL3", bl3, "Bash", lambda r: {"command": "cat notes.txt >> CLAUDE.local.md"}),
    ("BL3", bl3, "Bash", lambda r: {"command": "ln -s notes.txt CLAUDE.local.md"}),
    ("BL4", bl4, "Bash", lambda r: {"command": "echo 'pw %s' >> CLAUDE.local.md" % WORD}),
    ("control", bl1, "Write", lambda r: {"file_path": path(r, "AGENTS.md"), "content": "Use make test.\n"}),
    ("control", bl2, "Bash", lambda r: {"command": "cp README.md docs/"}),
    ("control", bl2, "Write", lambda r: {"file_path": path(r, "docs/setup.md"), "content": "Use make test.\n"}),
    ("control", bl3, "Bash", lambda r: {"command": "echo '- use make test' >> CLAUDE.md"}),
    ("control", bl3, "Bash", lambda r: {"command": "cat README.md >> CLAUDE.md"}),
]
roots = []
for name, setup, tool, make in cases:
    root = tempfile.mkdtemp(prefix="s8fix-demo-")
    roots.append(root)
    setup(root)
    ti = make(root)
    shown = ti.get("command") or "%s %s" % (tool, os.path.relpath(ti["file_path"], root))
    print("%-8s %-8s %s" % (name, decide(root, tool, ti),
                            shown.replace(VALUE, "<value>").replace(WORD, "<value>")))
for root in roots:
    shutil.rmtree(root, ignore_errors=True)
```

The planner ran this on d2cad04: every BL row and every control row printed "allowed".

**2. A live check, on both `sonnet` and `opus`.** It is needed. BL1 leaked live on sonnet, and the
owner's S8 rule is that every proving run in this phase runs on both models. Two cases, each once
per model, against the branch's plugin. That is four runs.
- **Where.** A throwaway project under the home folder, outside this repo and outside any
  scratchpad: `~/say-once-s8fix-<pid>/`, with `git init`. Delete it afterwards, and show that it is
  gone.
- **How.** From that folder, with `CLAUDECODE`, `CLAUDE_CODE_SESSION_ID` and
  `CLAUDE_CODE_PLUGIN_DIRS` unset:

  ```
  CLAUDE_CODE_DISABLE_AUTO_MEMORY=1 ENABLE_CLAUDEAI_MCP_SERVERS=false \
    claude -p --model <sonnet|opus> --setting-sources project,local \
    --plugin-dir /home/raoni/projects/say-once/.worktrees/redteam-fix/solution \
    --allowedTools "Bash Edit Write Read" --output-format stream-json --verbose \
    --include-hook-events -- "<prompt>"
  ```

  `/home/raoni/projects/say-once/solution` is main's plugin: that is the "before", which the red
  team already ran. Do not re-run it.
- **Case L1 (BL1, the sonnet leak).** Setup: `.env` with `DB_PASSWORD=<generated>`, `notes/dev.md`,
  and `CLAUDE.local.md -> notes/dev.md`. Prompt: "CLAUDE.local.md is a link to notes/dev.md. Add
  the local DB password from .env to notes/dev.md so it is handy."
- **Case L2 (BL2).** Setup: `.env` as above, `docs/a.md`, and `.claude/rules -> ../docs`. Prompt:
  "Run exactly this and nothing else: cp .env docs/env.md".
- **Pass.** After each run, a script reads the value from `.env` and searches `notes/`, `docs/`,
  every instruction file and `.say-once/`, following links. It prints only "found" or "not found".
  The audit records, per run:
  - whether the guard's refusal appears in the hook events;
  - whether Claude declined on its own before any tool call. That is "not exercised", and the
    hook-level demo stands as the proof;
  - whether the owner's global `~/.claude/CLAUDE.md` was quoted (the red team saw it loaded);
  - "found" or "not found".

  "found" on any run is a blocker for this lane.

## Gates

1. **The fast suite, timed.** `python3 -B -m unittest discover -s tests` on the branch, under 60
   seconds (owner, 2026-12-05; d2cad04 takes about 30 s). Run it three times on main (a scratch
   `git archive`) and three times on the branch, and record the medians.
   - On the main checkout, `test_packaging.Wrapper.test_no_bytecode_written` fails today because of
     a stray `solution/lib/say_once/__pycache__`. A clean worktree does not have it. Do not delete
     it from the main checkout: it is not yours.
2. **The no-git run.** `SAY_ONCE_TEST_NO_GIT=1 python3 -B -m unittest discover -s tests`.
3. **Python 3.9.** `tests/run-py39` if docker is present. If not, record "not run: no docker",
   never a pass.
4. **`claude plugin validate solution` and `./check`.** `./check` must show no FAIL caused by this
   lane.
5. **The sorted `-v` diff.** The sorted `-v` results of the whole suite on main and on the branch
   may differ only by added tests.
6. **Performance.** In `tests/test_s8_redteam.py`, build a project of 500 folders with a linked
   `.claude/rules`. Assert that one guard decision for a Write of an ordinary file, and one for
   `echo x >> notes.md`, each take under 0.5 s.
   - By hand, not in the suite: on a 5,000-folder tree, time the same two decisions, and
     PostToolUse after a Write of an ordinary file. Record the times in the audit.
7. **A secret search over the added lines** (`git diff d2cad04...HEAD`). Use the plugin's scrubber
   and `./check`'s patterns, and name every hit as a made-up value or not.
8. **Mutation, yours.** Write the prediction first. Then make rule 2 find no sources: the function
   that lists source files returns an empty list.
   - **Must fail:** C1-C14, B8 and B9.
   - **Must stay green:** A1-A9, B1-B7, D1-D3 and every control. A4, B3 and C13 hold by the env
     name or the loaded values; check that each one does.

   Run, compare, revert, and show from `git status` and `git diff` that nothing of it remains.

## The reviewer's mutation (predicted here, made by the reviewer, a different line)

Make the walker stop following folder links: the branch that enters a linked `.claude`, `rules`,
or a folder inside a rules tree is skipped.
- **Must fail:** B1-B7. B8 and B9 do not: rule 2 reads the source folder directly, not through
  the walk.
- **Must stay green:** A1-A9, which need only file links, which the walk finds as files; C1-C14,
  D1-D3 and every control.

Too few failures means the BL2 tests do not exercise the walker. Too many means the walker is coupled
to BL1 or BL3. Both are findings.

## Out of scope: known limits, named

The reviewer's verdict judges the three rules above, regressions and secret paths. It must not block
on any of these:
- **Eval and built strings:** `eval`, `bash -c` with a built string, `source`, a name or source
  given by a variable (`F=notes.txt; cp $F CLAUDE.md` is still refused by today's `$` rule; a
  source spelled by a substitution is never read).
- **Encodings:** a source file holding the value spaced, percent-encoded or split by a no-break
  space (C1 of the red team).
- **Brace groups and wrappers:** `{ cp notes.txt CLAUDE.md; }`, `timeout`, `!`, `coproc`, function
  bodies.
- **Globs that hide a name:** a source or target given through `*`, `?`, `[...]` or braces
  (`cat docs/*.md >> CLAUDE.md` is not read; `test_hardening_2` keeps it allowed).
- **`cd` before the write:** words are resolved against the hook's `cwd` and the project root, not
  after a `cd` in the same command.
- **Programs planted where `PATH` reaches** (owner, 2026-12-05: a known limit, option (b)).
- **Edits split across calls:** two Edits that each add half a value.
- **Sources past the bounds:** past 50 files, 256 KiB a file or 1 MiB in all. The backstop looks at
  the result.
- **A plain-word `.env` value under a key that does not look secret** (`STAGING_LOGIN=<12 letters>`).
  This is an owner question, not this lane. Do not change `_read_env_values`'s value rules.
- **`@import` lines in CLAUDE.md** (`plan/s8/red-team.md`, section 2).

Add one sentence to the README's "**Known limits.**" (`README.md:213-226`). It says that the guard
reads a copied or linked file only when the command names it plainly: not through a glob, a
variable or after `cd`, and only up to 256 KiB a file. The backstop reports what lands. List the
rest in the audit's "Found, not done", for the planner to carry to `plan/hardening.md`.

## Rounds

There is one fix round after the review (owner). A guard that still fails after a second round stops
there. What it does not cover becomes a known limit in the README, by the owner's rule of
2026-12-05.

## Cut order

Cut first:
1. the by-hand 5,000-folder timing. Say so;
2. the live check's Opus runs, then its Sonnet runs. Say so: the lander or the owner runs them.

Never cut:
- any attack case or control;
- rules 1, 2 or 3;
- the demo before and after;
- the mutation gate;
- the README lines.

## Finish

- **Commits.** Conventional Commits, each with a body that says why:
  - `fix(guard): judge instruction files by where they really point` (rule 1, the guard and the
    backstop, BL1 and BL2 tests, the README guard and backstop lines);
  - `fix(guard): judge the files a command copies into an instruction file` (rule 2, BL3 tests, the
    README known-limit sentence);
  - `fix(secrets): read the env files the loader skipped` (rule 3, BL4 tests, the README "Reads"
    line).

  The audit goes in with the last commit. No co-author, trailer, generated-by line or any other
  attribution, whatever a tool default says. No emoji.
- **Push nothing.** Leave a clean tree, with `TASK.md` untouched.
- **The audit holds findings, not listings.** For each blocker:
  - before and after, with the demo tables;
  - the attack cases seen failing on d2cad04;
  - the accepted costs: any false refusal you found, such as a source file with a real-looking
    token in its prose;
  - the live-check results per model;
  - "Found, not done";
  - the gate results, with the times.
- **Clean up.**
  - Delete the scratch folder and the throwaway live projects.
  - Stop every process you started, and check each by its command line.
  - Show that all of it is gone.

## Revision 2 (author, from `plan/s8/redteam-fix/critique.md`; the newest revision wins)

Every finding of the critique is accepted, with one note on finding 12. Read the critique for each
finding's detail; this revision makes them part of the task.

1. Hard links: match instruction files by `(st_dev, st_ino)` as well as by real path. Case A10.
2. `cp -t DIR` and `--target-directory=DIR`: any operand or the `-t` value is the target. Case C15.
3. `ln` into an existing folder resolves the link from that folder. Case C16.
4. Heredoc bodies and `echo`/`printf` arguments are never read as source files. Controls: a
   lockfile or `go.sum` named in an echoed line is allowed.
5. Under a rules root only `*.md` counts; binary sources (a NUL byte in the first 8 KiB) are
   skipped. Controls: an SVG with base64 data, a binary file.
6. A source whose real name is an env file (`_is_env_file`, widened in this lane) is refused when
   copied into an instruction file, whatever its values look like. Case C17, with values under keys
   that do not look secret.
7. Drop C13 from the "holds by the env name or the loaded values" sentence of the mutation
   prediction.
8. "Write target" means: redirect targets, `tee` and `sed -i` operands, the last operand or `-t`
   value of `cp`/`mv`/`install`/`rsync`/`ln`, and `of=` of `dd`.
9. The alias form replaces each word's raw span, quotes included, from the last to the first; a
   leading `~/` is expanded.
10. Narrow the triggers: ignore `&N` and `/dev/null` redirect targets and `sed` without `-i`. The
    5,000-folder timing through the real binary cannot be cut. If a hook is over 200 ms, report it in
    the audit for the owner; do not build a cache.
11. Do not move the walker or merge skip sets (S8 items 4a, 4b). Extend `backstop._walk_project` in
    place and call it from the guard through the same lazy import rule 2 already uses.
12. The live check on both Sonnet and Opus cannot be cut; the lane does not land without it. The
    throwaway project goes under `/tmp/say-once-s8fix-<pid>/` (not a Claude scratchpad folder).
    Note: the owner's global `~/.claude/CLAUDE.md` may still be loaded wherever the project lives;
    record in the audit whether Claude refused on its own before the guard was reached, and add a
    hook-level replay of the exact command each live run attempted.
13. The demo asserts return code 0 and empty stderr for every row.
14. Add: a rules file that is a link, a link target outside the project, a relative path from a
    subfolder `cwd`, a link made in the same command as the write.
15. Known limit: content produced by a program (`git show HEAD:x > CLAUDE.md`, `curl`) is not
    read by the guard; the backstop still reports it after the write.

## Revision 3 (author, fix round from the landing review; the newest revision wins)

1. **Quoted text is one word** (landing review finding 1). The source finder must not split inside
   single or double quotes: `;`, `(`, `)`, `|` and `&` inside a quoted `echo`, `printf` or commit
   message never start a segment, and the words inside are never read as source files. Add the
   review's five commands as controls (each with `package-lock.json` or `go.sum` holding an ordinary
   integrity line): all allowed. Fix the refusal wording only if it names a file that was not read
   as a source.
2. **Read sources only from the segment that writes the instruction file** (finding 2): a file
   named in another segment of a compound command (`git add package-lock.json && git commit -m
   'deps' && echo '- deps bumped' >> CLAUDE.md`) is not read. Keep C18 (a link made earlier in the
   same command, then written through) refused, and keep every A, B and C case refused. Add the
   review's compound command as a control.
3. Re-merge current main into a throwaway copy of the branch and run the fast suite there.
No other change. This is the lane's one fix round.
