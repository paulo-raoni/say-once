# Critique of plan/s8/refactor-d/TASK.md

Critic: Opus 5.5 (claude-opus-5-5), a fresh context that did not write the task. Read on main at
95cd181, read-only. Evidence comes from reading the code and from running the three splitters on
95cd181 (`cd solution/lib; python3 -B -c ...`), outputs quoted below.

## Verdict: rework

The facts about the three splitters are mostly right. The central instruction is not realistic:
"one splitter, the old call sites keep their exact results, choose whichever leaves the least
code". The three disagree on every axis: unit of work, lexer settings, separators, redirects,
heredocs, comments and error policy. Keeping every result exactly would mean three behaviours
behind five or six flags, or a regex mode next to a shlex mode. That is no less code, and it is
less clear. The honest merge is smaller (finding 3). Because that narrows what the owner asked for
in item 4d, the planner has to put it to the owner as a question (O-05) before the task is
rewritten.

## Findings

1. **The location and caller claims hold. One line number has moved and one extra caller exists.**
   Evidence: `remember._split_segments` is at remember.py:475 (verify.md says 464). Its callers are
   `remember.is_save_command` (remember.py:488) and `enforce.cli_calls` (enforce.py:149).
   `scope.split_segments` (scope.py:205) is called by `scope.bash_touches` (scope.py:290), by a
   second scope caller (scope.py:459) and by `enforce._segments` (enforce.py:394).
   `failures.segments` (failures.py:108) has four callers (failures.py:303, 469, 593, 645).
   Indirect callers: `tidy.py:463` and `remember.py:505` call `is_save_command`, which reaches
   remember's splitter. Tests reach `scope.split_segments` (test_scope.py:61,69),
   `failures.segments` imported as `segments` (test_failures.py:85-131) and `is_save_command`
   (test_hooks.py:172). No other module calls the three.
   Change wanted: update the line number, and list tidy and the remember hook as callers whose
   results the corpus must cover.

2. **The behaviour descriptions are incomplete, and the missing parts are exactly what blocks a
   merge.** Run on 95cd181 (R = remember, S = scope, F = failures):
   - `a # c\nb` gives R `['a # c','b']`, S `[['a'],['b']]`, F `[['a','b']]`. In failures, shlex's
     default `#` commenter is still on, and it swallows the newline, so two commands become one.
     The task says only scope drops comments.
   - `(cd x)&&make` gives S `[['cd','x',')&&','make']]` (punctuation runs glue into `)&&`, which is
     not in `_SEPARATORS`) and F `[['(cd','x)'],['make']]`.
   - `cat <<< word\nnpm test\nword\nls` gives S `[['cat','<<<','word'],['ls']]`: `_HEREDOC`
     matches inside `<<<`, so a here-string is treated as a heredoc and drops lines. F gives
     `[['cat']]` and stops there.
   - `echo "unterminated\nls; pwd` gives S `[['echo','"unterminated'],['ls'],['pwd']]`: scope
     falls back line by line, not for the whole command. F gives None.
   - `a;&b` gives S `[['a',';&','b']]` and F `[['a'],['b']]`. `make 2>&1 | tee log` gives S
     `[['make','2','>&','1'],...]` and F `[['make'],...]`: failures drops everything after a
     redirect, not only its operand.
   - remember ignores quotes: `echo "a;b" ; ls` gives R `['echo "a','b" ',' ls']`.
   - Scope works line by line on lines without their heredoc bodies, with lexer punctuation
     `;&|<>()` and the `#` commenter. Failures works on the whole command, with punctuation
     `;&|<>\n` and whitespace `" \t\r"`.
   Change wanted: the inventory in step 1 must at least cover these axes: unit (line or whole),
   lexer punctuation and whitespace, comments, separator set, redirect policy, heredoc and
   here-string policy, error policy (whole-command None, per-line fallback, regex never fails),
   result type (strings or token lists), and non-str input. Failures returns None for non-str;
   scope and remember raise.

3. **A no-behaviour-change merge of all three is three behaviours behind flags. Recommend a smaller
   merge, decided by the owner.**
   Evidence: no adapter can rebuild one output from another. Failures' tokens (`(cd`, `x)`) are not
   in scope's output (`(`, `cd`, `x`, `)&&`), so failures cannot be an adapter over scope, nor the
   other way round. Remember's raw-text, quote-blind cut is not a shlex mode at all. A merged
   function would need at least: per-line or whole, the punctuation set, the whitespace set,
   heredoc-drop or heredoc-stop, separator set, redirect-drop, and error policy, plus a regex
   branch for remember. Today the three bodies are about 6 + 34 + 30 lines; the flagged version
   would be about the same size and harder to read.
   Recommended shape:
   - (a) **remember stays as it is.** Its quote-blind cut feeds `cli_calls`, which then re-reads
     each piece with shlex. Changing it changes which `say-once` calls enforce sees. Give it one
     comment saying why, as guard gets.
   - (b) **scope and failures share one lexer helper in scope.py**, for example
     `scope.shell_tokens(text, punctuation, whitespace=None)`, which builds the posix shlex with
     `whitespace_split` and raises ValueError. `scope._tokens` calls it and keeps its per-line
     fallback; `failures.segments` calls it and keeps its None and its redirect and heredoc walk.
     This removes the two hand-built lexers and keeps every result. It is the only part that is
     truly shared.
   - (c) If the owner wants one segment splitter, it has to be paid for with a behaviour change,
     for example failures adopting scope's segments plus a drop-redirects step. That is a separate
     decision with its own tests, and item 4's "no behaviour change" rule forbids it in this PR.
   Change wanted: the planner asks the owner one plain line: "Merging the three splitters exactly
   gives no less code; shall 4d share only the lexer between scope and failures, and leave
   remember's splitter with a comment?" Then rewrite "What to build" step 2 to the answer.

4. **The location decides the load set, and the load set feeds `own_text`. Only scope.py is
   neutral.** Evidence: `run_cli` (main.py:222) loads modules in `MODULES` order and stops at the
   one that owns the command. For `say-once add/why/list/forget/block` the loaded set on 95cd181
   is cli, common, expire, gitrun, guard, main, remember, secrets, state, store, without scope or
   usage. `secrets.own_text` (secrets.py:538) collects the string constants inside the functions
   of every loaded module (`_code_strings`, secrets.py:499). In that set, `';&|<>()'`, `' \t\r'`,
   `';&|<>\n'`, `'&&'`, `';;'` and `'|&'` are absent today (checked in-process). Moving splitter
   code into common.py or cli.py (loaded by every command), into a new module that remember
   imports at the top, or adding `from say_once import scope` to remember would add those strings.
   Then a short `.env` value matching one of them would stop being redacted
   (`output_env_values`, secrets.py:551). That is a behaviour change, tiny but real.
   Change wanted: the merged code goes in scope.py, which failures already imports at the top
   (failures.py:18), and remember keeps its own regex (3a). Add a gate: for each CLI command and for
   a hook run, `own_text()` and the sorted `say_once.*` module set are byte-equal on main and the
   branch. Remove common.py and cli.py from "Owns", since nothing should go there.

5. **Docstrings and own_text: deleting "N of 5" docstring text changes nothing; moving strings
   does.** Evidence: `_module_strings` skips `mod.__doc__`, and `_code_strings` skips `fn.__doc__`.
   Comments never enter. So deleting the docstring text is neutral. The joined-per-file text in
   `tests/test_s8_job6.py` `plugin_texts` (the "(joined)" entry per lib file, via the ast
   `module_strings`) changes when string constants move between files, which shared lexer
   arguments would do.
   Change wanted: the audit states both facts, and the job6 test stays green without edits.

6. **The refactor-c ast test pins the old names, and the task must say how it may change.**
   Evidence: tests/test_s8_cli_and_cycles.py:42-44 exempts `_split_segments` and `_split_redirects`
   in `KEPT_PRIVATE`. Line 209 asserts that lib reaches exactly `["_split_redirects",
   "_split_segments"]`. Under 3a, enforce still reaches `remember._split_segments`, so the test
   holds. Any variant that stops that reach makes the assertion fail, and the executor would have
   to edit a test. C-67 forbids loosening one, and the task does not say whether removing a name is
   allowed. A new public helper (`shell_tokens`) reached from failures is public, so the ast test
   allows it. A private one (`scope._shell_tokens`) used from failures would fail the "private
   reach" check.
   Change wanted: name the helper publicly. State that the KEPT_PRIVATE set and the line-209 list
   may only shrink, never grow, and only to match a name that no longer exists. Name the cycle
   test as a gate: no new top-level import is needed under 3b, and none may be added.

7. **verify.md's "no sixth splitter" is wrong: guard has three, not two.** Evidence: `guard.Parsed`
   (guard.py:905) tokenizes a command with `_TOKENS` into segments, words, redirect targets and
   input files, skipping heredoc bodies. backstop also uses it (backstop.py:618). The task's step 4
   ("guard's two splitters stay") and the planned comment at `_SEGMENT_SPLIT` miss it.
   Change wanted: the guard comment names all three of guard's splitters, plus remember's if 3a is
   chosen. Step 4 says "guard's splitters", with no count.

8. **A 150-command corpus stored as literals is sound proof, under three conditions.**
   - The expected values are produced by running main's code, by a script whose path and commit
     the audit records. They are never written by hand, and never produced by running the branch.
   - The corpus is shown to discriminate. Every axis in finding 2 has at least one command whose
     outputs differ between the old splitters, and the mutation in step 5 must turn at least one
     corpus case red. Add a second mutation: flipping the error policy (None versus fallback) must
     also turn a case red.
   - It records what the call sites see: the splitter outputs, plus `is_save_command`,
     `cli_calls`, `scope.bash_touches` (in a temp root) and `enforce._segments` results. A
     refactor can keep a splitter's output and still change how a caller reads it.
   Kinds the corpus must include, beyond the task's list: non-str (None, int) and empty or
   whitespace-only input; CRLF and tabs; `#` inside a word (`a#b`), a comment followed by a newline,
   a comment inside quotes; `;&`, `;;&`, `|&`, `)&&`, `&>`, `>|`, `>&-`, `2>&1`, `<`, a digit before
   a redirect; heredoc with a quoted delimiter, `<<-`, an unterminated heredoc, two heredocs on one
   line, the here-string `<<<`; backslash-newline continuation, a backslash before `;`, backticks,
   nested `$( )`; an unbalanced quote on one line of several (scope's per-line fallback); unicode;
   one long command (more than 4 KB); and `say-once` written bare, by path,
   `"${CLAUDE_PLUGIN_ROOT}/bin/say-once"`, `python3 .../say_once_run.py`, after `env X=1`, inside
   `$(...)`, inside `bash -c "..."`, and with a quoted `--text "a; b"`. No corpus literal may look
   like a credential (`./check` and the secret scans read tests/).

9. **Scope creep to remove.** The live sonnet runs (`test_s2_scope`, `test_s3_failures`,
   `test_s4_enforce`) are costly for a change whose proof is the byte-for-byte corpus and the hook
   diff, and one of them is known to fail on main. Under the smaller shape (3b) nothing a model
   sees changes. Keep them only if the owner wants them for this lane. Nothing else in the task
   goes beyond point d.
