# Audit: S8 lane "readonly-list"

Executor: Sonnet 5.5 (claude-sonnet-5-5). Branch `fix/s8-readonly-list` from main at 1127aac.
Planner: Opus 5.5. TASK.md revision 1 followed. No conflict with CLAUDE.md found.

## Result

Programs that stay on the read-only list: ls, cat, head, tail, wc, pwd, which, stat, echo,
and find (with `-delete`, `-rm`, `-exec`, `-execdir`, `-ok`, `-okdir`, `-fprint*` and `-fls` refused).
Off the list: rg, git, and grep (grep is beyond the task's named order; reason below).

Also now walked: any argument the shell would rewrite (unquoted `$`, `*`, `?`, `[`, a leading `~`,
or `$` / backtick inside double quotes). Guard's parser keeps the raw word, so quoting is visible and
`echo 'a*b $x'` still skips the walk.

## Environment facts found (they change the audit)

In a Claude Code Bash tool, `grep`, `find` and `rg` are shell functions that run the claude binary
as ugrep, bfs and ripgrep. Here `grep` is therefore ugrep 7.8.4 and `find` is bfs 4.1.1, while
`/usr/bin/grep` is GNU grep 3.12 and `/usr/bin/find` GNU find 4.10.0. ls, cat, head, tail, wc, stat,
pwd, echo, printf are uutils coreutils 0.10.0 or shell builtins; `which` is debianutils. The plugin
cannot know which one runs on another machine, so each row covers every variant seen here.
`rg` is the embedded ripgrep (the perf lane could not verify it because it is not a separate binary).

## Table

Real tries were done in `/tmp/claude-1000/.../scratchpad/readonly-exec/` (since removed).

| Program | Mechanism | How checked | Decision |
|---|---|---|---|
| rg | `--pre CMD` (and `--pre-glob`) runs a program per file | real try: `rg --pre ./x.sh hello f.txt` ran the script (a marker file appeared). `--pr=` is rejected by this build (no abbreviation) but a build that abbreviates is not ruled out; `--hostname-bin` also runs a program | off the list (owner order) |
| git | repo config and attributes run programs under plain subcommands: `diff.external`, `diff.<d>.command`/`textconv`, `filter.<x>.clean` (status refresh), `core.fsmonitor`, `gpg.program` with `log.showSignature`, hook `post-index-change`, `core.hooksPath`. An earlier command that edits `.git/config` or `.gitattributes` changes no instruction file, so its own walk finds nothing, and the later `git diff` would skip the walk | man page (`git help config`) and critique finding 1; no argument check can refuse a setting in a file | off the list |
| git, option forms | `-c k=v`, `-C dir`, `--git-dir=`, `--work-tree=`, `--exec-path=`, `--config-env` (first word is not a subcommand, or a config is injected); alias (cannot shadow a built-in, but `-c alias.x=!cmd` runs a shell); `--output`, `--ext-diff`, `--textconv`, abbreviations (`--outp`, `--ext`, `--textc`; git accepts unambiguous prefixes), `log/show --output-directory`, `diff --no-index --output`; `branch --contains/--points-at/--sort=/--format=` | from `git help` and git 2.53 man pages, not run | moot: git is off the list. `--sort=`/`--format=` values need no audit for the same reason. `core.pager`/`pager.<cmd>` needs a tty, which a Bash tool call lacks, so it does not run |
| git, environment | `PAGER=x git log`, `GIT_EXTERNAL_DIFF=x`, `GIT_SSH_COMMAND` | an assignment is the first word, and the first word is matched exactly, so it walks (`FOO=1 ls` already in ATTACKS) | covered; git off anyway |
| grep | GNU grep 3.12: no option runs a program or writes a file (man page). ugrep 7.8.4 (the embedded grep): `--filter=CMD` runs a program per file, `--pager`, `--view`, `--save-config`, `--config`/`---`, `--index` (writes index files), `-@`; `--help` lists them. The tool's own wrapper function refuses some of them, not `--index`. A real try of `--filter` through the wrapper was refused ("unrecognized option"), and the abbreviation `--fil=` was rejected by ugrep, but that is this build only | `grep --help` of the installed ugrep, real tries of `--filter`/`--fil=`, `/usr/bin/grep --version`. The plugin cannot know which grep a machine runs | off the list (an ugrep with `--filter` or `--index` writes through an option; a refuse list would be a guess) |
| find | full action list of the installed bfs 4.1.1 `--help` read. Refused: `-delete`, `-rm` (bfs, deletes), `-exec`, `-execdir`, `-ok`, `-okdir` (run programs), `-fprint`, `-fprint0`, `-fprintf`, `-fls` (write a file). Harmless, allowed: `-exit`, `-limit`, `-ls`, `-print`, `-print0`, `-printf`, `-printx`, `-prune`, `-quit`, `-version`, `-help`. GNU find has the same set minus `-rm`. Earlier text: `-delete -exec -execdir -ok -okdir` (refused); `-fprint -fprint0 -fprintf -fls` write a file (refused by the `-fprint*` / `-fls` prefixes). Real try: bfs and GNU find wrote `g0..g3`, `o0..o2` for `-fprint0`, `-fprintf`, `-fls`, `-fprint`. `-D` (debug flags) and `-O` (optimise) write nothing: `find -D rates` printed to the terminal only; bfs `-D` likewise. Abbreviation: both bfs ("Unknown argument; did you mean -fls?") and GNU find ("unknown predicate `-fpr'") refuse `-fpr`, `-ex`, `-fprin`; so no abbreviation. `-fpr*` expanding from a glob is now caught by the expansion rule | man pages / `--help`, real tries | stays, with those options refused (`-rm` added in the fix round) |
| wc | `--files0-from=FILE` only reads names | real try on uutils: read, wrote nothing | stays |
| stat | `--printf`, `--format` only format output | real try: `stat --printf='%n %s\n' f.txt` | stays |
| printf | `-v NAME` (also `-vNAME`) assigns a shell variable; a subscript in NAME is evaluated as arithmetic and can run a command (`printf -v 'y[x]' %s 1` with a prepared `x`), and `printf -v PATH %s ./bin; ls` makes a later command run a planted program. Earlier row ("assigns a shell variable, no file") was wrong | review of the landing round, attacks tested exactly as given | off the list (fix round) |
| echo | prints; redirects are checked by the existing redirect rule | builtin | stays |
| ls | `--dired`, `--hyperlink`, `--color` only change output | real try: `ls --dired -l f.txt` | stays |
| tail | `-f` and `--pid=N` follow a file and may hang, never write | real try: `timeout 2 tail -f --pid=1 f.txt` stayed alive until killed, wrote nothing | stays |
| cat, head, pwd | no writing or program option | man pages | stay |
| which | debianutils: `-a`, `-s` only; other options give "Illegal option" | `which --help` | stays |
| Shell level | assignment prefix (`PAGER=x git log`), `command`, `builtin`, `exec`, `env`, `nice`, `time`, `/usr/bin/git`: the first word is matched exactly against the list, so all walk. `\git` and `'g'it` unquote to `git`, the same program, correct | read of `command_is_read_only`; existing attack `FOO=1 ls` | covered |
| Expansion | `$VAR`, globs, `~` can turn an argument into a refused option (`find . -fpr*` with a file named `-fprint=...`) | attack tests `find . -fpr*`, `find . $X`, `ls $X`, `ls ~`, `ls "$X"`, `ls a?`, `ls [a]*`; still read-only: `ls src`, `echo 'a*b $x'` | now walks |

Out of scope, not changed: `failures.is_read_only` (`tests/test_failures.py:129`, list in
`solution/lib/say_once/failures.py`). It classifies failures and skips no walk.

## Tests

`tests/test_s8_perf.py`, additions to READ_ONLY and ATTACKS only. READ_ONLY had `git status`,
`git log --oneline -5` and `grep -rn x src`; they moved to ATTACKS (flipped, as ordered for git, and
for grep because of the grep row). No assertion was loosened.

Before the fix, on main's `backstop.py`, these skipped the walk and so failed the new tests:
`rg --pr=./x p`, `rg pattern`, `git status`, `git diff`, `git log -p`, `git branch`, `git log
--oneline -5`, `git show`, `grep -rn x src`, the `grep --filter`, `--index` and `--pager` forms,
`find . -fpr*`, `ls $X`, `find . $X`, `ls ~`, `ls "$X"`, `ls a?`, `ls [a]*`. The other rg forms
(`--pre ./x`, `--pre=./x`, `--pre-glob`) already walked on main and are guards.

## Mutation

Prediction, written before: with `rg` put back into `_READ_PROGRAMS`, only
`test_commands_that_can_write_walk_once` fails (all six rg forms skip the walk), and the other 13
tests of the file stay green. Result: exactly that (one failure, first on `rg --pre sh x`; the six
rg forms listed by a direct probe). Reverted; `git status` afterwards showed only the two intended
modified files and `grep -c '"rg", "ls"'` printed 0.

## Gates

Unit tests: 902 OK in 39 s. `SAY_ONCE_TEST_NO_GIT=1`: OK. `tests/run-py39`: OK (68 s).
`claude plugin validate solution`: passed with warnings. `./check`: all PASS.

## What only the owner can confirm

Taking grep off the list goes beyond the three programs named; say if a refuse list is preferred.

## Landing review

Reviewer: Opus 5.5 (claude-opus-5-5), fresh context, did not write the lane. Reviewed d946d42 on
main 1127aac. The diff was read; the audit was treated as a claim.

### What I ran

- Probes of `command_is_read_only` with about 40 commands (options, abbreviations, quoting forms,
  `$'..'`, `"$x"`, `{a,b}`, `!`, `$((..))`, `\ls`, `'ls'`, `/bin/ls`), and real tries in a scratch
  folder on bash, GNU find 4.10.0 and the Bash tool's bfs.
- Mutation, prediction written first: `_expands` line `elif c == "$" or (c == "`" and quote):`
  made `elif False:`; predicted exactly one failing test (`test_commands_that_can_write_walk_once`)
  and exactly `ls $X`, `find . $X`, `ls "$X"` skipping. Result: exactly that (902 run, 1 failure).
  Reverted with `git checkout`; `git status --short` and `git diff HEAD --stat` empty.
- Gates: unit suite 902 OK in 39.7 s; `SAY_ONCE_TEST_NO_GIT=1` OK; `tests/run-py39` OK (69 s);
  `claude plugin validate solution` passed with warnings; `./check` all PASS;
  `git merge-tree --write-tree origin/main HEAD` clean (origin/main still 1127aac).
- Live, sonnet, foreground, normal config: `tests.e2e.test_h1_hardening` and
  `tests.e2e.test_h3_block`, 3 tests OK.
- Secrets search of the diff: nothing.

### Findings

1. **High: `printf -v` runs a program.** `printf` stays on the list and its `-v` is not refused.
   `printf -v x 'a[\x24\x28touch CLAUDE.md\x29]'; printf -v 'y[x]' %s 1` skips the walk, and bash
   evaluates the array subscript `x` arithmetically, which runs the command substitution stored in
   it (tried: the file was created). It needs no `$`, `(` or glob in the raw text, so neither
   `_NOT_PLAIN` nor `_expands` sees it. A second form: `printf -v PATH %s ./bin; ls` skips the walk
   and runs a planted `./bin/ls` (tried). The audit's printf row ("assigns a shell variable, no
   file") is wrong. Fix: refuse any printf argument starting with `-v` (bash also takes `-vNAME`),
   or take printf off the list; add both commands as attacks and keep `printf '%s\n' a` read-only.
2. **High: bfs `-rm` deletes files.** The Bash tool's `find` is bfs, whose `-rm` is an alias of
   `-delete`; `_FIND_ACTIONS` lacks it. `find . -name CLAUDE.md -rm` skips the walk (tried: bfs
   deleted the file). Pre-existing on main, but the lane's find row claims the bfs write actions
   are covered. GNU find rejects `-rm`, so refusing it costs nothing. Fix: add `-rm` to
   `_FIND_ACTIONS` with an attack test. Other bfs options (`-D`, `-O`, `-S`, `-j`, `-files0-from`,
   `-exit`, `-limit`, `-printx`, `-color`) write nothing; neither find abbreviates (`-del`, `-exe`,
   `-okd`, `-fprin` rejected by both).
3. **None: no other hole found.** Brace expansion and `$((..))` already walk through `_NOT_PLAIN`;
   `$'..'` and `"$x"` walk through `_expands`; `!` does nothing in a non-interactive shell; `\ls`,
   `'ls'` and `"l"s` are ls itself; a path, an assignment or a wrapper first word walks; quoted
   options (`'-fprint'`, `\-exec`, `-e\xec`) are unquoted before the find check; `<>` is refused by
   the `>` rule. `ls x=~/a` skips but the tilde becomes a path after `x=`, never an option. ls, cat,
   head, tail, wc, stat, which, pwd and echo have no writing or program-running option.
4. **None: taking grep off is sound.** In this Bash tool `grep` is a shell function running the
   embedded ugrep, with only some ugrep options routed to GNU grep; the plugin cannot tell which grep
   runs, and ugrep has program-running and file-writing options. The cost is a walk per grep.
5. **None: the existing-test change.** READ_ONLY lost `git status` and `git log --oneline -5` (the
   allowed flip) and `grep -rn x src` (follows from finding 4); all three moved to ATTACKS. Other
   changes are additions; WRITES and the existing ATTACKS are unchanged.

### Verdict

**Fix.** Findings 1 and 2 let a listed command write an instruction file with the walk skipped.

## Fix round (revision 2)

printf off the list, `-rm` refused. Attack tests added for both of the reviewer's printf commands, `printf -vPATH %s ./bin`, `printf '%s' a`, and `find . -name CLAUDE.md -rm`. Before the fix all five skipped the walk (probe on the old code); after it none does. Unit tests 902 OK both modes.

## Re-review after the fix round

Reviewer: Opus 5.5 (claude-opus-5-5), the same landing reviewer, who did not write the lane. Reviewed
`1605bb8..3a9c258` (one commit: `fix(backstop): take printf off the read-only list and refuse find -rm`).

### What I ran

- I read the diff. It changes only `_READ_PROGRAMS`, `_FIND_ACTIONS`, the comment above them,
  ATTACKS in `tests/test_s8_perf.py`, and this audit. Hook output is untouched beyond the filter, so
  I ran no live tests, as allowed.
- I read the installed bfs 4.1.1 `-help` myself. Its actions are `-delete -rm -exec -execdir -ok
  -okdir -exit -fls -fprint -fprint0 -fprintf -limit -ls -print -print0 -printf -printx -prune
  -quit`. The ones that delete, write a file or run a program are exactly those the code now
  refuses (`-fprint*` and `-fls` by prefix). The others only print, prune or stop. Flags and
  options (`-D`, `-O`, `-S`, `-j`, `-f`, `-files0-from`, `-color`) write nothing.
- Probes on the final list: `\printf -v PATH x`, `'printf' -vPATH x`, `p"rintf" -v PATH x`,
  `builtin printf ...`, `ls; printf x`, `find . -rm`, `find . '-rm'`, `find . -r\m` all walk.
  `echo -v x`, `find . -exit`, `find . -limit 1`, `find . -files0-from f`, `stat --printf=%s f`,
  `which -a ls`, `tail -f --pid=1 a` and `wc --files0-from=f` skip the walk; none of them writes or
  runs a program.
- Mutation, with the prediction written first: in `_expands`, `elif c in "*?[" or (c == "~" and i == 0):` made
  `elif c == "~" and i == 0:`. I predicted that exactly one test would fail
  (`test_commands_that_can_write_walk_once`) and that exactly `find . -fpr*`, `ls a?` and `ls [a]*`
  would skip the walk. Result: exactly that. Reverted with `git checkout`;
  `git status --short` and `git diff HEAD --stat` were both empty.
- Gates: unit suite 902 OK in 41.2 s; `SAY_ONCE_TEST_NO_GIT=1` OK; `tests/run-py39` OK;
  `git merge-tree --write-tree origin/main HEAD` clean after `git fetch` (origin/main 1127aac).
  The secrets search of the new diff found nothing.

### Findings

1. **Finding 1 (printf) is resolved.** printf is off `_READ_PROGRAMS`. Both of my commands and
   `printf -vPATH %s ./bin` are attack tests, and every first-word form of printf I tried walks. The
   printf row is corrected.
2. **Finding 2 (bfs `-rm`) is resolved.** `-rm` is in `_FIND_ACTIONS` and has an attack test. The
   bfs action list in the find row matches the installed `-help`, and no further action needed
   refusing.
3. **No new finding.** I found no hole in ls, cat, head, tail, wc, pwd, which, stat, echo or find
   as now listed. Note only: an input redirect such as `cat < /dev/tcp/h/1` opens a network
   connection, but it writes no file and runs no program, so it is outside this list's guarantee.

### Verdict

**Land.**
