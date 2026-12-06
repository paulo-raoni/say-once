# Critique: S8 lane "readonly-list" TASK.md

Critic: Opus 5.5 (claude-opus-5-5), fresh context, read-only on main at 1127aac.

**Verdict: accept with changes.**

## Claims about main checked

All true: `_READ_PROGRAMS` (backstop.py:554) holds the twelve programs named; `_CHECKED_PROGRAMS`
is git and find; the git, find and rg branches of `_args_read_only` (backstop.py:568-584) are as
described; `_NOT_PLAIN`, the redirect check and `could_write()` are as described
(backstop.py:587-610). One imprecision only (finding 5).

## Findings

1. **The git audit misses the repository's own config and attributes, which run programs on the
   listed subcommands without any option on the command line.** Evidence: the check looks only at
   argv (backstop.py:576-578). A command that walks earlier (`git config diff.external ./x`, or
   writing `.gitattributes` / `.git/config` with a file tool) changes no instruction file, so its
   walk finds nothing; a later `git diff` then runs `./x`, which can write CLAUDE.md, and the walk
   is skipped. Mechanisms to audit: `diff.external` and `diff.<driver>.command` (used by plain
   `git diff` by default), `diff.<driver>.textconv` (diff, log -p, show), `filter.<x>.clean` (run by
   `git status` when refreshing the index), `core.fsmonitor` (status, diff), `log.showSignature` with
   `gpg.program` (log, show), the `post-index-change` hook and `core.hooksPath` (status refreshing
   the index), and `core.pager`/`pager.<cmd>` (no tty here, but say so). Change wanted: add these
   to the git bullet as "config and attributes in the repository", and require the decision to
   address them; the likely honest outcome is git off the list, or kept only with the risk stated
   for the owner, since argv cannot refuse them.
2. **Words that expand are not in the parser-path list.** `_unquote` (guard.py:868) only strips
   quotes and backslashes; `$VAR`, `~` and globs (`*`, `?`, `[`) in an argument pass to
   `_args_read_only` unexpanded. `git diff $X` or `find . -fpr*` (with a file named
   `-fprint=CLAUDE.md` made earlier) can expand to a refused option. Change wanted: add "an
   argument that expands ($VAR, globs, ~)" to the parser bullet, with an attack test if refused.
   The other parser paths are covered by main already and need only a row: the first word is
   matched exactly, so an assignment, `command`, `builtin`, `exec`, `nice`, `time`, `env` and a path
   like `/usr/bin/git` all walk (`FOO=1 ls` is already in ATTACKS); `\git` and `'g'it` unquote to
   `git`, the same program bash runs, so that is correct.
3. **The tests asked for can fail on main, but not all of them.** `rg --pre ./x pattern`,
   `rg --pre=./x pattern` and the `--pre-glob` form already walk on main (refused by the
   `--pre` prefix check), and `rg --pre sh x` is already in ATTACKS. Only `rg --pr=./x p` and plain
   `rg pattern` fail on main. Change wanted: the task should say which tests are expected to fail
   on main, so the executor shows them failing before the fix (C-27), not just green after it.
4. **No existing assertion expects rg to skip the walk.** tests/test_s8_perf.py READ_ONLY has no
   rg entry. The Owns line's exception ("except the ones that expect rg to skip ... must flip") has
   nothing to flip there; drop it or say none exist, so the executor does not search for one.
5. **A second, separate read-only list exists and the task does not say whether it is in scope.**
   tests/test_failures.py:129 asserts `failures.is_read_only` treats `rg foo` as read-only; that
   list classifies failures, it does not skip a walk. Change wanted: state that it is out of
   scope (the owner's "read-only list" is the backstop's) and have the executor name it in the
   audit, not change it.
6. **Small claim gap:** the git branch bullet omits that `--sort=` and `--format=` values are
   allowed (backstop.py:574-575). Add them to the `git branch` audit item; `--format` takes
   `%(...)` atoms, check none runs a program.

## Scope

Nothing beyond the owner's request: rg off, every other entry audited, refuse-or-remove,
attack tests, mutation. No change wanted there.
