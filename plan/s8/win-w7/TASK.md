# W7: Windows-only tests run on macOS and Linux only, with limits lines (branch `feat/win-native`)

Author: the planning and landing session, Opus 5.5, 2026-12-07. Executor: Sonnet.

Owner's answers (2026-12-07), all yes to the recommendations in `plan/waiting-for-paulo.md`:
- Redaction (b) is off on native Windows: skip its tests on Windows, line in docs/limits.md.
- 0600 on Windows: skip on Windows, line in docs/limits.md saying Windows relies on the user
  profile's own access lists.
- The three Windows-only failures (change time, a symlink's own time, the carriage-return subtest):
  skip on Windows with limits lines.

## What changes (worktree `/home/raoni/projects/say-once/.worktrees/win-native`)
The failing tests on Windows (CI run 47763581422, `windows-latest / py3.12`):
`test_s8_redact_b` (Flow, GitFlow: the tests that need the digest file), `test_hardening_1
H9PruneSessionFiles.test_session_start_prunes_old_files_only`, `test_cleanup
AtomicWrite.test_it_writes_with_mode_0600_and_leaves_no_temp_file`, `test_backstop
Rules.test_nothing_stored_but_hashes_and_key_is_private`, `test_store_redteam
FixRound.test_same_size_edit_with_mtime_put_back_is_rescanned`, `test_s8_said_by
SaidBy.test_non_printable_characters_are_refused [cr]`.

1. Skip only on Windows (`sys.platform == "win32"` / `os.name == "nt"`), with a reason naming the
   limits line. Skip the narrowest thing: where a test mixes a Windows-only check with checks that
   hold everywhere, keep the rest running on Windows (for 0600: the "no temp file" part; for
   redact_b: every test that asserts a token or a hand-edited field IS redacted must still run on
   Windows and pass, since with (b) off everything is scrubbed; skip only those that need the
   digest to trust a path). Never change what a test asserts on macOS and Linux.
2. The `[cr]` subtest: on Windows Git Bash splits the argument at the carriage return, so the CLI
   refuses with "an unknown option or extra argument". On Windows keep asserting that the command
   is refused (non-zero exit) and that nothing is stored; skip only the "`--said-by` in stderr"
   wording. Add one Windows-and-everywhere test: `--said-by "Marta\r"` (CR at the end) is either
   refused or stored with no control character in `said_by_name`.
3. `docs/limits.md`: one line each, in the existing style, under a "Native Windows" heading if none:
   redaction (b) off (a path field say-once wrote is scrubbed again on a rescan, as hand-edited ones
   are); files rely on the user profile's access lists, not mode 0600; a same-size edit to a rule
   file with its modification time put back is not noticed (no change time); the carriage-return
   case is not a limit (refused either way) and gets no line. The symlink-time one is test-only: say
   so in the audit, no limits line unless a user would see it (read the pruning code and decide; say
   why).

## Gates
`python3 -B tests/run_parallel.py` green here; `./check`; then push `feat/win-native` and dispatch
CI (`gh workflow run tests --ref feat/win-native`) only when the author says so in this file (not
yet). Every skip watched: on Linux, force the Windows branch of each skip (e.g. patch the platform
check) once and show the test is skipped with the reason, then revert.

## Done
Commit `test: run the Windows-only checks on macOS and Linux only` plus
`docs: native Windows limits` on `feat/win-native`; audit `plan/s8/win-w7/audit.md`; clean tree;
nothing pushed.

---

## Revision 1: the fix round (author, after the landing review in the audit; this section wins)

Read "## Landing review" in `plan/s8/win-w7/audit.md`. Fix:
1. The no-digest test in `test_s8_redact_b`: the "skip deleting the digest when it does not exist"
   applies on Windows only; on macOS and Linux the test is exactly as on main.
2. The twin test and the token-pasted-beside-a-trusted-path test: run them on Windows with the
   assertions that still hold there (the token is redacted); skip only the parts that need the digest.
3. `docs/limits.md` wording: (b) is off for the `say-once` command only (say what hooks still keep,
   reading `main.py:75` and `enforce.py:847`); files in `.say-once/` take the project folder's access
   lists; for the same-size edit, say the edit is not noticed because Windows reports a different
   time as the change time, not that it keeps none. Fix the false test comment about hooks, and the
   test comment that cites a limits line that does not exist.
Add "## Fix round" to the audit. Gates as before, plus `./check`. Commit, clean tree, no push.

---

## Revision 2 (author, after the re-review; this section wins)

One change: in `test_s8_redact_b`, the token-beside-a-trusted-path test's Windows expected value
becomes `["cache/[secret]/**"]` (the re-review in the audit shows why: `store._str_list` drops the
duplicate). Nothing else. Same gates; commit `fix(test): the Windows value of the beside-path test`;
add one line to "## Fix round" in the audit; clean tree, no push. Windows CI confirms it.
