# Critique: S8 lane "splitter-notes"

Critic: Opus 5.5, fresh context, read-only on main (f142be5). Evidence comes from grep over
`solution/` and `tests/`, reading `secrets.py`, the three tests named below, and the existing
worktree.

## Verdict: accept with changes

The task is small and its claims about the code hold. The changes wanted are two gate details
and one test the task should name. None of them changes the scope.

## Findings

1. **Every named location exists, and none is missed.** Evidence: `grep -rn "of 5"` over
   `solution/`, `tests/` and `./check` finds exactly the seven sites the task lists: guard.py:23,
   guard.py:542, remember.py:588 (`_split_segments` docstring), scope.py:207, failures.py:114,
   enforce.py:392 and :393. The only other "of 5" in the repo is README.md:413 ("the median of 5"),
   which is unrelated. `grep -i splitter` in `solution/` finds one more line, failures.py:116
   ("stay apart from scope's splitter"). It has no number and should stay.
   Change wanted: none.

2. **The own_text claim is true, but only because every target is a top-level function.**
   Evidence: `_module_strings` skips `mod.__doc__`, and `add_function` passes `fn.__doc__` to
   `_code_strings`, which drops that constant. A nested code object is walked with `doc=None`, so
   a *nested* function's docstring does enter own_text (secrets.py:584). The four docstrings in
   scope are on top-level functions (`guard._quote_aware_segments`, `remember._split_segments`,
   `scope.split_segments`, `failures.segments`, `enforce._segments`), and comments never reach
   own_text. So the change is neutral.
   Change wanted: the gate should compare `own_text()` text between main and the branch, with the
   same set of modules imported, once for the hook path and once for the `say-once list` path,
   and record the result as equal. The audit should say why it is equal: every target docstring
   is top-level.

3. **One test reads these docstrings, and the task does not name it.** Evidence:
   `tests/test_s8_fix_secret_nested.py` `_corpus()` (line 327) walks every `ast.Constant` string in
   `solution/**/*.py` and `tests/*.py`, docstrings included, and keeps those that contain `:` or
   `=`. `test_repository_strings_against_main` (line 322) and the fuzz at line 384 run each of them
   through the scrubber and compare against the main fixture. remember.py's docstring ("Shell
   splitter 3 of 5: cut on ...") holds a `:`, and so do others. The rewritten docstrings are
   therefore new inputs to that differential test. They will almost certainly pass, because the
   comparison is new code against the pinned old code on the same text. Still, the change is not
   test-inert.
   Change wanted: name `test_s8_fix_secret_nested` in Gates as the test that sees the docstring
   text. If it fails, the executor reports it and does not edit the test (C-67).

4. **No other test or check reads the comments or docstrings.** Evidence:
   `tests/test_s8_job6.py` `module_strings` skips docstrings through `_docstring_nodes`, and the ast
   never holds comments. `flagged()` would matter only if the new text named a global CLAUDE.md,
   and it will not. `tests/test_s8_cli_and_cycles.py` reads lib sources through ast for imports
   and private-name reach. Since no splitter is renamed or moved, `KEPT_PRIVATE` and the line-209
   list are untouched. `./check` validates the plugin and scans repo files, but it reads no Python
   comments. No test pins a line length that the new comments could break: the two length checks,
   test_retire.py:123 and the corpus `< 300`, look at other text.
   Change wanted: none.

5. **The ast-equality gate is sound for "no code changed", but it cannot show which files
   changed.** Evidence: `ast.dump` by default leaves out line and column numbers, and comments are
   not in the tree, so comment edits and line shifts compare equal. Stripping docstrings has to
   cover the first statement of each Module, ClassDef, FunctionDef and AsyncFunctionDef when that
   statement is an `Expr` holding a `str` `Constant`, the same rule as job6's `_docstring_nodes`.
   Comparing `body[1:]` is enough; nothing needs to be deleted. Per-module equality says nothing
   about files outside the five.
   Change wanted: add `git diff --name-only main` to the gate, listing only the five lib files
   (plus the audit). Run the ast comparison over all five modules, not only the changed hunks. The
   gate passes even when a docstring is deleted outright, so the review still reads the diff to
   confirm that each comment kept its reason.

6. **guard's "own splitters" comment: the three are real.** Evidence: `_SEGMENT_SPLIT`
   (guard.py:28), `_quote_aware_segments` (guard.py:538) and `class Parsed` (guard.py:904) all
   exist. Today the guard.py:23 comment lists the other modules' splitters ("the others: ...").
   The task says "names its own splitters and says why they stay separate". It does not say
   whether the list of other modules' splitters stays, goes, or moves. Either is fine, but leaving
   it open invites a reviewer finding.
   Change wanted: one clause saying whether the cross-module list in guard.py:23 stays. The critic
   suggests it stays, without numbers, because it is the only place that names all of them.

7. **A test comment now goes stale, and the task correctly leaves it alone.** Evidence:
   tests/test_s8_cli_and_cycles.py:39 says "The splitters: item 4d merges them". The merge was
   dropped, so that comment is now wrong. It is a test file, and the task owns no test.
   Change wanted: none in this lane. The planner should note it for a later lane, or allow this
   one-line test comment explicitly. It is a comment and no assertion, so C-67 is not touched.

8. **The setup already exists.** Evidence: `.worktrees/splitter-notes` exists on
   `refactor/s8-splitter-notes`, at f142be5 (main), with a clean tree. This is consistent with the
   task.
   Change wanted: none.
