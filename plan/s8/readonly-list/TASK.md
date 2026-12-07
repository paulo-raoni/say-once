# S8 lane "readonly-list": rg off the read-only list; every listed command audited

Read this file first; it is the only source of truth for this lane. If it disagrees with the repo's
CLAUDE.md, name the conflict in your audit, skip that part and report it as blocked.

Planner: Opus 5.5 (claude-opus-5-5), on main at 1127aac.

## Source

The owner, 2026-12-06, about 05:20 UTC:

> Take rg off the read-only list now, as a small fix before the refactors. ripgrep's --pre (and
> --pre-glob) runs a program on each file, so `rg --pre ./x pattern` can write anything.
> Unverified means checked, per the rule we set. Add an attack test with --pre. Apply the same test
> to every other command on the list: if any has an option that runs a program or writes a file
> (find -exec/-delete/-fprint, git with -c or aliases, sort -o, and so on), either refuse those
> options or take the command off the list. Tell me which commands stay.

The perf lane's re-review (plan/s8/perf/audit.md) could not verify rg, because it is not installed
here. The rule from revision 1 of plan/s8/perf/TASK.md: "If you find a listed program with a write
path that is not covered, take it off the list."

## Setup

- **Branch:** `fix/s8-readonly-list`, in worktree `.worktrees/readonly-list`, from main at 1127aac.
  This file is copied to the worktree root as `TASK.md` (gitignored).
- **Audit:** `plan/s8/readonly-list/audit.md`, committed on the branch. Record the model.
- **Scratch:** only `/tmp/claude-1000/s/210135349012/scratchpad/readonly-exec/`. Never `git stash`.
- **Owns:** `solution/lib/say_once/backstop.py` (the read-only section only, the code around
  `_READ_PROGRAMS` and `command_is_read_only`) and `tests/test_s8_perf.py` (add tests only; change
  no existing assertion, except the ones that expect `rg` to skip the walk, which must flip).

## What main does (backstop.py at 1127aac)

- `_READ_PROGRAMS` = ls, cat, head, tail, wc, grep, rg, pwd, which, stat, echo, printf.
- `_CHECKED_PROGRAMS` = git and find, each allowed only with the right arguments, through
  `_args_read_only`:
  - git: a first argument in status, log, diff or show with no `--output`, `--ext-diff` or
    `--textconv`, or `branch` with only listing flags;
  - find: no `-delete`, `-exec`, `-execdir`, `-ok`, `-okdir`, `-fprint*` or `-fls`;
  - rg: no `--pre` or `--hostname-bin`.
- Anything with substitution, a subshell or group, a heredoc or a continued line walks
  (`_NOT_PLAIN`). So does any redirect not to /dev/null or a file descriptor, and anything guard's
  `could_write()` flags.

## What to build

1. **rg leaves the list,** with its `_args_read_only` branch. Attack tests, on PostToolUse and on
   PostToolUseFailure, each one backstop walk: `rg --pre ./x pattern`, `rg --pre=./x pattern`,
   `rg --pre-glob '*' --pre ./x p`, `rg --pr=./x p`, and plain `rg pattern`.
2. **Audit every program that stays,** one row each in the audit. Give the option or mechanism that
   could run a program or write a file, how it was checked (the man page or `--help` of the binary
   installed here, plus a real try in the scratch folder wherever it is safe), and the decision:
   stays, stays with these options refused, or off the list. At least these:
   - **git:**
     - `git -c k=v log` and `git -C dir status` (the first word is not a subcommand);
     - `git --git-dir=` / `--work-tree=` / `--exec-path=` and `--config-env`;
     - an alias, which cannot shadow a built-in;
     - pager settings and the environment;
     - abbreviated long options (`--outp`, `--ext`, `--textc`);
     - `git log/show --output-directory`, and `git diff --no-index` with `--output`;
     - `git branch` listing flags that take a value (`--contains`, `--points-at`), and whether any
       of them writes.
   - **find:**
     - `-fprint0`, `-fprintf` and `-fls`;
     - `-D` and `-O` debug and optimise options;
     - whether GNU find abbreviates options.
   - **grep:** any option that runs a program or writes a file. Check GNU grep here. If `grep` could
     be another grep (ugrep, with `--pre`?), say what the plugin can know.
   - **head, tail, cat, wc, ls, stat, which, pwd, echo, printf:**
     - wc `--files0-from`;
     - `stat --printf`;
     - `printf -v`;
     - `ls --dired`;
     - `tail -f` and `--pid`.
     Each is checked on the binary installed here.
   - **Shell builtins and the environment:** an environment prefix (`PAGER=x git log`), and whether
     the parser's first word could be an assignment.
3. For every option you decide to refuse, add an attack test (one walk) and a still-read-only test
   where a harmless form exists.
4. **Mutation:** write a prediction first. Then put `rg` back on the list, and see which tests fail.
   Revert, and show from `git status` that nothing is left.

## Gates

- `python3 -B -m unittest discover -s tests` green, under 60 s.
- `SAY_ONCE_TEST_NO_GIT=1 python3 -B -m unittest discover -s tests` green.
- `tests/run-py39` green.
- `claude plugin validate solution` passes.
- `./check` all PASS.
- Conventional Commits, with no attribution lines of any kind.
- Clean tree at the end, and every process you started is gone.

## Visible result

The audit's table: each program, the mechanism, how it was checked, and the decision. End it with
one line naming the programs that stay.

---

## Revision 1 (author, after `plan/s8/readonly-list/critique.md`; this section wins)

All six findings are taken. Read the critique at
`/home/raoni/projects/say-once/plan/s8/readonly-list/critique.md` (main checkout, read-only).

- **Finding 1, decision: git comes off the list.** The repository's own config and attributes can
  make plain `git status`, `git diff`, `git log` or `git show` run a program: `diff.external`,
  diff drivers and textconv, clean filters, `core.fsmonitor`, gpg for signatures, the
  `post-index-change` hook and `core.hooksPath`. No check on the arguments can refuse that. The
  owner's rule is "either refuse those options or take the command off the list". So git leaves the
  list, with `_CHECKED_PROGRAMS`'s git branch. The audit still lists each mechanism and how it was
  checked, and notes that `core.pager` needs a tty, which a Bash tool call does not have. Attack
  tests: `git status`, `git diff`, `git log -p` and `git branch` each get one walk. Flip the
  READ_ONLY entries that expect git to skip the walk: this is the one allowed change to an existing
  test, and it follows the owner's order.
- **Finding 2:** any argument that expands walks, after quotes are removed: an unquoted `$`, a glob
  (`*`, `?`, `[`) or a leading `~`. Attack tests: `find . -fpr*` and `ls $X`. Still-read-only tests:
  `grep 'a*b' f` with the glob quoted, and `ls src`. If quoting is not visible after guard's
  parsing, walk on any of these characters anywhere, and say so.
- **Finding 3:** these fail on main and must be shown failing before the fix: `rg --pr=./x p`,
  plain `rg pattern`, the git attacks, and the expanding-argument attacks. The other rg forms
  already walk on main; they are guards.
- **Finding 4:** no existing READ_ONLY entry is for rg. The git entries are the only ones to flip.
- **Finding 5:** `failures.is_read_only` (tests/test_failures.py:129) is a different list. It
  classifies failures and skips no walk, so it is out of scope. Name it in the audit, and do not
  change it.
- **Finding 6:** git is off the list, so the `git branch` `--sort=` and `--format=` values need no
  audit beyond one line saying so.
- **Owns:** the backstop read-only section and `tests/test_s8_perf.py`, as above.

---

## Revision 2: the fix round (author, after the landing review in `plan/s8/readonly-list/audit.md`; this section wins)

The reviewer's verdict was fix. Fix these, and nothing else:

1. **printf off the list.** `printf -v` assigns to a name. A subscript in that name is evaluated as
   arithmetic and can run a command, so `printf -v 'y[x]' %s 1` with a prepared `x` does. And
   `printf -v PATH %s ./bin; ls` makes a later `ls` run a planted program. Attack tests: both of the
   reviewer's commands, exactly as it gave them, plus `printf -vPATH %s ./bin`.
2. **bfs `-rm`.** The Bash tool's `find` can be bfs, and its `-rm` deletes files. Add `-rm` to the
   refused find actions. Then read the full action list of the installed bfs (its man page or
   `--help`) and refuse every other action that deletes, writes or runs a program. List each one in
   the audit's find row, and correct that row. Attack test: `find . -name CLAUDE.md -rm`, plus one
   test for each further action you refuse.

Watch each new attack test fail before the fix. Correct the audit's printf row. Run the gates again,
then commit and report. This is the one fix round.
