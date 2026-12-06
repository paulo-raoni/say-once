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
