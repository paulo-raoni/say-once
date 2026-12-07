# S8 lane "win-w5": what the Windows run still finds (step W5)

Read this file first; it is the only source of truth. Planner: Opus 5.5.

Source: the owner's Windows plan answers of 2026-12-06; `plan/s8/windows/PLAN.md` on main, row W5.
Decision point Tuesday 12:00 CET; nothing of `feat/win-native` reaches main before the Windows CI
column is green and the owner's live check passes. The list below is section 7 of
`plan/s8/win-w4/audit.md` on the branch (read it, and the Windows totals there).

## Setup
Branch `feat/win-native`, worktree `.worktrees/win-native`, after W4's Revision 3 (25f0d37 or later).
Audit `plan/s8/win-w5/audit.md`, committed, model recorded. Owns product modules where an item below
needs it, tests as step 2 allows, `tests/run_parallel.py`'s `TIMED_MODULES` only. Never `git stash`.
Do not push.

## Change
1. **Triage first** (the Windows loop exactly as in W4's audit: HOME and USERPROFILE inside the
   clone, `CLAUDE_PROJECT_DIR` not set, PATH explicit, no WindowsApps, never the owner's Claude
   files, never Claude Code; and the CI-style run from PowerShell). For each failure: product bug a
   Windows user would hit, test-only, or owner question. Counts.
2. **Fix**, each with its test, POSIX behaviour byte-for-byte unchanged:
   - folder symlinks in tests: `target_is_directory=True` where the target is a folder;
   - `os.utime(..., follow_symlinks=...)` where Windows refuses it: say whether product or test;
   - text opened without `encoding="utf-8"` (product or test);
   - `\r` in an argument (`said_by`): product or test, say which;
   - a Bash command holding `/c/Users/...` (Git Bash form) or `C:\...`: the product maps it to the
     project-relative form so a scoped rule is shown for Bash calls too, on Windows only;
   - the data-folder digest: on Windows, hash the root in one normal form (`C:/...`, drive letter
     upper case), computed by the same function on the hook side and the CLI side (#92's pairing
     check), so `C:\proj`, `c:\proj` and `C:/proj` give one data folder; POSIX unchanged;
   - `test_blind_b`'s git timing check flaking under parallel load: add the module to
     `TIMED_MODULES` (it holds a wall-clock assertion; the comment there says so).
3. **Never** skip, loosen or remove an existing assertion. The file-mode (0600) asserts and the 11
   `test_s8_redact_b` tests that cannot pass on Windows are owner questions
   (`plan/waiting-for-paulo.md`): leave them failing, listed by name in the audit.
4. Record the Windows totals before and after (both loops), and list by name every test still
   failing on Windows with its cause.

Mutation, prediction first: on the Windows side, undo the `/c/` mapping; on Linux, make the digest
normaliser run on POSIX too (predict which tests fail).

## Gates
`python3 -B tests/run_parallel.py`, `SAY_ONCE_TEST_NO_GIT=1`, `tests/run-py39`, `./check`
(`claude plugin validate` allowed, no Claude Code session). Delete the Windows clone and every
`say-once-*` folder the runs leave in the Windows temp folder; show them gone. Conventional Commits,
no attribution, clean tree. Aim for 4 hours; a halfway note in the audit.

---

## Revision 1 (author, after `plan/s8/win-w5/critique.md`, verdict accept with changes; this section wins)

Read the critique in full at `/home/raoni/projects/say-once/plan/s8/win-w5/critique.md` (main
checkout, read-only) and apply all 12 findings as written there. In short: the `C:\` Bash case is a
test fix (`shlex.quote`); the `/c/` mapping is one helper in `paths.py`, active only for the ntpath
flavour, applied to Bash command words only (both `scope.bash_touches` and the `cd` in
`enforce._segments`), with guard's pre-check gap listed as known; the digest change upper-cases the
drive letter only, keeping backslashes, and `_cli_data_dir` is not touched; the mutations are the
critique's replacements; the `os.utime` test stays failing with its cause listed; `\r` in
`--said-by`: record what arrives, add an in-process refusal check, leave the existing subtest; the
symlink flag also on the relative folder targets; say what happened to the `make` item. Product
files narrowed to `paths.py`, `scope.py`, the `cd` line in `enforce.py` and the digest line in
`main.py`.
