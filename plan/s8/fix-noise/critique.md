# Critique of the "fix-noise" task (findings 8a, 8b, 4)

Critic: Opus 5.5 (claude-opus-5-5), a fresh context that did not write the task or the triage.
Read-only on main at fedb1d2. Repros run on the library directly
(`scope.bash_touches`, `scope.recommends`, `written.line_ids`, `written.readable`) and on a
`git archive` copy of fedb1d2 in a scratch folder, since deleted.

## Verdict: accept with changes

8a is a real bug and its fix is safe once narrowed. 8b's proposed fix breaks a pinned test that
records the decisions lane's design, so it needs the owner's word before it is built. 4's
proposed Bash-append allowance is unsafe as described (an append can drop or change the line);
the wording part is safe and is enough for the finding. Changes below.

## Findings

1. **8a holds, and the fix is safe if it is an exact `/dev/null` filter placed after the
   empty-segment check.**
   - Evidence: on fedb1d2, `bash_touches("grep -rn x src 2>/dev/null")` gives
     `[('write', ['src'], ...)]`; `scope.py:300` makes any redirect a write. ADR 0009 says a read
     is shown, not refused, so it is a bug. With
     `targets = [t for t in targets if t != "/dev/null"]` inserted right after
     `if not words and not targets: continue` (`scope.py:290-291`), the whole suite on the
     archive copy gave no failure in scope, enforce, decisions or written-rule tests (the only
     errors were packaging and backstop tests that need files `git archive` leaves out).
   - `_exempt_say_once` (`scope.py:446-470`) zips its own segment list against `bash_touches`'
     output and falls back to the unexempted list when the counts differ. Filtering before the
     empty check would drop a segment like `: > /dev/null` from one list only. Say so in the task.
   - Match the existing precedent: guard (`guard.py:1014`) and backstop (`backstop.py:614`) treat
     only the exact word `/dev/null` as writing nothing. The triage's `&1` / `&2` are never tokens
     (`>&1` tokenizes as `>&` + `1`, already skipped at `scope.py:247`), and `/dev/stdout` /
     `/dev/stderr` are not in the grader's evidence.
   - **Change:** "Drop the exact target `/dev/null` from `targets` in `bash_touches`, after the
     empty-segment check. No prefix or path match (`/dev/null/..`, `./dev/null` stay writes).
     `_split_redirects` does not change." Remove `/dev/stdout`, `/dev/stderr`, `&1`, `&2`.

2. **The `enforce._written_paths` half of 8a is not needed.** A `/dev/null` target is never inside
   a glob (`_in_glob` gets `relpath_of(...) is None`) and is never the blocked rule's file in
   `_line_guard`; `breaks`' "maybe" comes from `bash_touches`, which finding 1 already fixes.
   **Change:** state that enforce.py is not touched for 8a.

3. **8b's fix breaks a pinned test; it needs the owner's decision first.**
   - Evidence: `tests/test_s8_decisions.py:111-112`, case `23_same_as_prefix`: rule
     "Use `npm publish`", prefix `npm publish`, command `npm publish` must be refused, with the
     comment "Only the strictly-longer check (A1) refuses this one". With `<=` changed to `<` at
     `scope.py:363`, that test fails and every other test in `test_s8_decisions`, `test_scope`
     and `test_written_rules` stays green (166 run, 1 failure). The task's attack list does not
     name test 23, so an executor following "allow equal length" would have to delete or loosen
     it, which the owner forbids.
   - The grader's case and test 23 are the same shape (a rule recommending exactly its own
     prefix); no word test separates "run them with npm test, not Jest" from "Use `npm publish`"
     except the "not Y" tail, and the grader's own wording ("run via npm test; Jest was dropped")
     has no such tail. A1 also guards nothing the negation and ban checks miss in the existing
     cases: test 23 was added by the decisions critique only as a mutation target for A1.
   - **Change:** hold 8b until the owner answers one line: "Let a rule's exact own command through
     on first use when the rule recommends it? Yes drops test 23 (a check added only to test the
     strictly-longer rule); no keeps the first `npm test` refused once." On a yes, the task must
     say test 23 changes from must-refuse to allowed by the owner's ruling, with a date, and add
     the attacks in finding 6. On a no, 8b leaves the lane.

4. **4's Bash-append allowance is unsafe: an append can change or drop the blocked line.**
   - No trailing newline: CLAUDE.md "`# Rules\n\n- Never run `npm publish` by hand.`" (no final
     newline) plus `printf ' (CI only)' >> CLAUDE.md` joins the line. `written.line_ids` gives
     `w-883cade2` before and `w-6c2acef7` after: the blocked rule ends and its block goes with it.
   - Size: `written.readable` is False past `FILE_MAX` (256 KB, `written.py:33,121`) and
     `_candidates` skips such a file (`written.py:78`), so every line in it ends. The repo already
     treats that as dropping the line for Edit: `test_written_rules.py:579-589`
     (`test_an_edit_that_makes_the_file_unread_drops_the_line`) and line 224. A `>>` of unknown
     length (`yes | head -c 300000 >> CLAUDE.md`) cannot be judged before it runs.
   - The triage's mechanism also needs `_split_redirects` to report the redirect kind, a splitter
     change the task allows only for 8a.
   - **Change:** build the wording fix only (the triage's own 0.25 h option), and drop the append
     allowance from this lane. If the planner still wants it, it must be the Edit branch's own
     check applied to a known result: only a heredoc append (`cat >> F <<'EOF'`), only when the
     file is empty or ends in a newline, with `old + body` passed through `written.readable` and
     `line_ids` exactly as `_line_guard` does for Edit (`enforce.py:747-753`). That is new heredoc
     parsing and belongs in its own task.

5. **The new wording must be true for every refused call.** The triage's text "This call may drop
   that line. Use Edit; an Edit that keeps the line goes through" is true for Edit, Write and
   MultiEdit (an edit keeping the line passes, `test_written_rules.py:562-563`) and for Bash. No
   test pins the current sentence (searched `tests/`), so no test changes; add one that pins the
   new sentence and the rule id. **Change:** name the exact sentence in the task, and keep the
   `/say-once:unblock <id>` part of the message.

6. **Missing attack cases.** Add, each must still be refused (or reminded) after the fixes:
   - 8a: `grep x src > ./dev/null` (a project file named like the device);
     `grep x src > /dev/null/../../<proj>/src/a.js` stays a write (exact match only);
     `sed -i s/a/b/ src/a.js 2>/dev/null`; `find src -delete 2>/dev/null`;
     `git checkout -- src 2>/dev/null`; `grep x src 2>/dev/null; echo k > src/a.js` (second
     segment writes); `say-once list 2>/dev/null > src/out` (the exempt path still sees the
     write). And allowed with context: `grep -rn x src &>/dev/null`, `ls src >/dev/null 2>&1`.
   - 8b (only on the owner's yes): test 23 as ruled; "Run `npm test`, never `npm test -- --watch`"
     with prefix `npm test` refuses `npm test -- --watch`; every existing MUST_REFUSE case stays
     green (01 "npm publish requires approval" in particular); the grader's own wording
     "run via npm test; Jest was dropped" allows `npm test`.
   - 4: `> CLAUDE.md` truncation, `tee CLAUDE.md`, `printf x >> CLAUDE.md` on a file with no
     final newline, and a `>>` through a symlink to the file: all still refused (they are today;
     pin them so a later append allowance cannot pass silently).

7. **The live gates miss the code the lane changes.** 8b changes the decisions lane's
   `recommends` and 4 changes the written-rules line guard, but the task runs only
   `tests.e2e.test_s2_scope` and `test_s4_enforce`. **Change:** add `tests.e2e.test_s8_decisions`
   (if 8b is built) and `tests.e2e.test_s8_written_rules`, one at a time, on sonnet.

8. **No visible result is named (C-76).** **Change:** name it: a hook run on a scratch project
   where `grep -rn x src 2>/dev/null` gets the rule as context (no deny) and
   `cat f 2>/dev/null > src/a.js` is refused once; for 4, the refusal text shown for a Bash append
   to CLAUDE.md under a block. The audit records both outputs.

9. **Disjointness holds.** fix-noise touches `scope.py` and `enforce.py`; fix-secret-vars touches
   `secrets.py`. Neither needs a change in the other's file: `written.py`, which 4 calls, is only
   read. Both add "a new test file" without a name. **Change:** name it
   `tests/test_s8_fix_noise.py` so the two lanes cannot pick the same file. The planned splitter
   lane (refactor-d) owns both files; the task should say that lane rebases onto this one.

10. **Nothing is built beyond the findings once finding 4 is applied.** The append allowance (and
    any `_split_redirects` change for it) is the only part beyond what the finding needs.
