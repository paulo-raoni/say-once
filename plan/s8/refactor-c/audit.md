# Audit: S8 lane refactor-c (Parser to cli.py, public cross-module names, cycles documented)

Executor: Sonnet 5.5 (claude-sonnet-5-5). Branch `refactor/s8-cli-and-cycles`, from main at c1ffa12.
Followed TASK.md with its Revision 1.

## What changed
- `cli.py` (new) holds `Parser`. main.py imports `cli` at the top (so its strings stay loaded in every
  process, as when main held them); remember, enforce and tidy import `Parser` from `say_once.cli`.
  No module imports main. cli.py opens with a comment, not a docstring, so it adds no new words.
- 28 cross-module private names made public where they are defined, not moved; each caller uses the
  public name (table below). Docstrings added to the ones that had none.
- The 8 other cycles stay; each lazy import carries a comment saying why (common.py, guard.py,
  remember.py, enforce.py, written.py).
- `tests/test_s8_cli_and_cycles.py` (10 tests). No existing test changed.

## Private names (28 made public; 3 kept as aliases; splitters left for 4d; 1 wrapper)
Public in the defining module, called by the modules named: all are real interfaces, none moved.
- guard (renames only, plus a one-line docstring on two): Bash, Parsed, instruction_targets,
  is_instructions, resolved, to_original, unquote (used by backstop).
- secrets.is_env_file (backstop, guard). Old name `_is_env_file` kept as alias for tests: 4e.
- backstop.judge_file (guard). Old `_judge_file` kept as alias: 4e.
- remember.scrub, remember.block_report (enforce, tidy).
- scope.applies, body, fixed_folders, plain (enforce). Old `_body` kept as alias: 4e.
- enforce.holds_secret, BACKTICKED, BANNED_AFTER, CLAUSE_END, CMD_TAIL, CMD_WORD, NEGATIONS, TOOLS,
  forbids_command, plain_words (remember, written, through the local `enforce = _enforce()`).
- state.load, locked, save (usage, written).
- written: `_read_file` keeps its name (test_written_rules.py:690 patches it). Added public
  `read_file(path)`, which calls `_read_file`; enforce calls `read_file`, so the patching test still counts.
- Left as they are, for 4d: `remember._split_segments` (enforce), `scope._split_redirects` (enforce).
- Not in scope: `ctx._x` object attributes.
Aliases for 4e: `scope._body`, `secrets._is_env_file`, `backstop._judge_file`. `written._read_file` stays
as the internal definition.

## Cycles (ast script over every import form, top-level and lazy, plus literal import_module)
Before (c1ffa12): backstop -> guard -> backstop;common -> secrets -> common;common -> store -> secrets -> common;enforce -> remember -> enforce;enforce -> remember -> written -> enforce;enforce -> written -> enforce;enforce -> written -> tidy -> remember -> enforce;remember -> written -> tidy -> remember;
After: identical list. Main's three cycles (main loads remember, enforce and tidy by the computed name
`"say_once." + name`, and each imported main) are not visible to the script; they are gone because no
module imports main now.
Note for the author: Revision 1 says "the seven above"; the list holds eight (common with secrets,
common with store, backstop with guard, enforce with remember, enforce with written, and three chains).
KEPT_CYCLES in the test holds all eight. Why they stay: each is a lazy import or an importlib load;
breaking one changes which modules a command loads, so what `secrets.own_text` returns, which is a
behaviour change item 4 forbids; enforce -> written is also there for load cost.

## secrets.own_text
The set of loaded `say_once.*` modules changes only by `say_once.cli`, whose strings are exactly those
Parser used to add to main (docstrings are excluded from own_text). Result unchanged.

## Load sets (sorted say_once.* in sys.modules at exit, main vs branch)
Per case, the branch equals main plus `cli`, nothing else, for every step of 50 cases (every CLI command
and every hook event). Sets on main (branch = same + cli):
- every hook event (also Stop, Fail-twice): backstop common enforce expire failures gitrun guard main
  remember scope secrets state store tidy usage written
- list, list --all, why, forget, block, strike (first step), a bad option, add with a missing option:
  common expire gitrun guard main remember secrets state store
- add, add --forbid: common enforce expire gitrun guard main remember scope secrets state store tidy usage written
- check: common enforce expire failures gitrun guard main remember scope secrets state store usage
- tidy, supersede: common enforce expire failures gitrun guard main remember scope secrets state store tidy usage
- unblock (after strikes): common enforce expire failures gitrun guard main remember scope secrets state store usage written
- usage text, unknown command, --help: backstop common enforce expire failures gitrun guard main remember
  scope secrets state store tidy usage
## Byte-for-byte
Scratch harness (not in the repo): a git project with a `.env` holding the short values `remember`, `rule`,
`folder` plus a long key, five seeded rules (path, command, forbid code check, keyword, expired), copied per
case. 31 hook cases (every event; Bash, Edit, Write, Read; CLAUDE.md write then Stop; a failing tool three
times; rules that match) and 19 CLI cases (list, list --all, why, forget, block, add, add --forbid, check, tidy,
strike twice, strike then unblock, supersede, usage, unknown, --help, a bad option, a missing option, and
`list`/`why` with the short .env values). 50 cases, 58 invocations: stdout, stderr and exit code, plus the final
`.say-once/` tree of each case, 108 compared blocks: identical on main and branch (new rule ids and timestamps
normalised, file order sorted). 32 invocations had non-empty stdout. Run through `bin/say-once`; the load sets
came from a wrapper calling `say_once.main.run`.

## Gates
- `python3 -B -m unittest discover -s tests`: 965 tests OK, 40 s (955 before + 10 new).
- `SAY_ONCE_TEST_NO_GIT=1 ...`: OK, 38 s.
- `tests/run-py39`: OK, 70 s.
- `claude plugin validate solution`: passed with warnings (as on main).
- `./check`: all PASS.
- Live, sonnet, normal config, one at a time, foreground: `test_s4_enforce` OK, `test_s6_tidy` OK,
  `test_s1_remember` FAILED: it asserts the answer contains `broken`, and the model answers in Portuguese
  ("quebrado"; the owner's global CLAUDE.md asks for Portuguese). The same failure, on the same assertion,
  on the main checkout at c1ffa12 (solution unchanged there), so it is not this lane. Three runs on the
  branch, one on main. Blocked on the owner: the live test depends on the language of the config; I did not
  change it.

## New test, and watching it fail
- On main's sources, the same analysis returns 41 problems: 3 imports of main, 38 private references.
  (Output: scratch `fail-on-main.txt`, listing each by file and line.)
- Prediction before the mutation: adding `secrets._read_env_values` in a function of store.py fails
  exactly `test_the_tree_is_clean`, and the rest of the suite stays green. First run: two failures,
  because my test `test_a_comment_and_an_object_attribute_are_not_references` compared against an empty
  list, so it was coupled to the tree (finding). I made it compare against the unmutated result. Second run:
  exactly `test_the_tree_is_clean` (965 run, 1 failure). Reverted with `git checkout`; `git diff` empty.
- On-disk plants, each watched failing then reverted: an import of main in store.py (reports
  `store imports main` and the cycle it makes), and a lazy import in state.py of usage (reports the new cycle).
  Also in-process planted violations are permanent tests: import of main, new cycle (import statement and
  import_module literal), private attribute, private from-import, private through a local module alias, and
  a comment plus a ctx attribute that must not count.

## Conflicts and notes
- TASK.md vs CLAUDE.md: none found. Commits carry no attribution lines (the environment's attribution
  reminder disagrees with owner rule O-03 and C-40; the owner's rule wins).
- tests/test_s8_job6.py (module strings) stayed green.
- The new test exempts `_split_segments`, `_split_redirects` (4d) and the three aliases (4e); the test
  asserts that only the splitters are in fact used, so an alias use shows up.
- Scratch under `/tmp/claude-1000/s/210135349012/scratchpad/refactor-c-exec/`; no process left running.

## Landing review

Reviewer: Opus 5.5 (claude-opus-5-5), a fresh context that did not write the lane. Read the diff
`c1ffa12..00bc2b4`, TASK.md with its Revision 1, and the critique.

### What I ran
- Diff read line by line. Every change under `solution/lib/` is a rename, a one-line docstring, a
  comment, the three aliases (`backstop._judge_file`, `scope._body`, `secrets._is_env_file`), the
  `written.read_file` wrapper, or Parser moved verbatim to `cli.py` (main.py drops `argparse` and imports
  `cli`). No function moved between modules; guard.py holds renames and docstrings only.
  `git diff c1ffa12 -- tests/`: only the new `tests/test_s8_cli_and_cycles.py`. An ast check found no
  renamed public name bound as a local or parameter anywhere it is used, so no rename is shadowed.
- My own harness (scratchpad, not in the repo), main from `git archive c1ffa12` against the branch: a git
  project with `.env` short values `cli`, `once.cli`, `remember`, `rule` under secret keys plus a long one,
  four seeded rules (command, path with a `--forbid` code check, keyword, expired), a CLAUDE.md with two
  written bans, and one rule hand-edited to hold `cli`, `once.cli` and `cli.py`. 44 cases (every CLI command
  named by Revision 1 plus supersede, help, unknown, bad option, missing and bad choice; every hook event,
  including compact, a correction, a lift, a Bash/Edit/Write/Read refusal, a CLAUDE.md write then Stop, a
  failure three times, bad JSON, an unknown event), 52 invocations each, run twice: through `bin/say-once`
  and through a wrapper calling `main.run` that dumps the loaded `say_once.*` modules at exit. stdout,
  stderr, exit code, the final `.say-once/` tree and CLAUDE.md: 0 differences (rule ids and timestamps
  normalised). Load sets: in all 52 invocations the branch equals main plus `cli`, nothing removed.
- `secrets.own_text`, in process with every module loaded, main against branch: `_module_strings` skips
  function docstrings (`const != fn.__doc__`) and never reads class docstrings, so the new docstrings add
  no word (probed: `atomically`, `apostrophes`, `backslash`, `scrubber` are absent on both). The only new
  strings are cli's module dunders: `say_once.cli`, the path of `cli.py` and of its cached `.pyc` (finding 2).
- The ast test: prediction written first (scratchpad `prediction.txt`), three plants appended to store.py
  one at a time, each reverted by copying the saved file back, `git diff HEAD --quiet` clean after.
  A, a local alias by plain assignment (`s = secrets; s._read_env_values`): predicted missed, missed.
  B, a dotted reference (`import say_once.secrets; say_once.secrets._read_env_values`): predicted missed,
  missed. C, a relative import of main (`from . import main`): predicted "store imports main", got it plus
  a new cycle through main's own top-level import of secrets (my prediction forgot that edge; the test is
  right). A grep of lib/ finds neither pattern A nor B in use today.
- Gates: unit suite 965 OK in 40.5 s; `SAY_ONCE_TEST_NO_GIT=1` 965 OK in 38 s; `tests/run-py39` 965 OK
  (70.8 s); `claude plugin validate solution` passed with warnings; `./check` all PASS;
  `git fetch` then `git merge-tree --write-tree origin/main HEAD`: clean (origin/main is c1ffa12).
- Live, foreground, normal config: test_s4_enforce (opus) OK; test_h3_block (sonnet) OK.
  test_s1_remember (sonnet): main checkout (solution and tests equal to c1ffa12) 3 runs, 2 OK and 1 FAILED;
  branch 2 runs, both FAILED. Every failure is the same assertion: the model answers in Portuguese
  ("quebrado"), with the right rule, author, reason and id. Not counted against the lane (finding 4).
- Secret search of the diff: nothing; the only hits are module names (`secrets.`, `holds_secret`).

### Findings
1. Low. The ast test misses two ways to reach a private name: a local alias by plain assignment
   (`s = secrets`, plant A) and a dotted reference after `import say_once.x` (plant B). It only tracks
   `x = <getter>()` and names bound by import. Neither form is used in lib/ today. Fix in a small commit:
   track `x = <module name>` and resolve `say_once.<mod>` attributes, with a planted test for each.
2. Info. `own_text` gains cli's module strings (`say_once.cli`, the cli.py and .pyc paths), because it
   reads module dunders. So a short .env value that is only a substring of those (`cli`, `once.cli`,
   `cli.py`) now leaves the output pass, where main kept it. Probed through `list`, `why` and the hooks:
   no output changed, because rule fields are scrubbed with every value before the output pass and no fixed
   sentence holds `cli`. Revision 1 allowed `say_once.cli` in the load set; this is its consequence, named.
   That module paths count as the plugin's own words is older than this lane, for the owner or 4e.
3. Info. Revision 1 says seven kept cycles; there are eight, and the audit says so. KEPT_CYCLES holds the
   eight that the critique listed. Correct, and reported as the contract asks.
4. Info, not this lane. test_s1_remember on sonnet fails on main and on the branch the same way: the answer
   is right but in Portuguese, so `broken` is missing. The live test depends on the config's language.
5. Info. Seen on both trees in the harness, not this lane: a short .env value equal to a plugin word
   (`rule`) redacts the fixed sentence of a refusal ("the [secret] for `npm test`").

### Verdict
Land. No output, stored file or load set changed beyond the allowed `say_once.cli`, no existing test changed,
and every gate is green except the e2e language failure that main shares. Finding 1 can follow in a small
commit; it does not block.
