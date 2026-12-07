# S8 lane "win-w4": Windows paths in the product (step W4)

Read this file first; it is the only source of truth. Planner: Opus 5.5.

Source: the owner's Windows plan answers of 2026-12-06; `plan/s8/windows/PLAN.md` on main, row W4
and "Rules of the attempt". Decision point Tuesday 12:00 CET; nothing of `feat/win-native` reaches
main before the Windows CI column is green and the owner's live check passes.

State: after W3 (`plan/s8/win-w3/audit.md` on the branch, "Remaining 117 by module"), the Windows
run has about 117 failures and errors and no wrapper-start cause left. About 90 are paths: hook
payload file paths with drive letters and backslashes, compared with scope globs, anchors,
until-paths, and the project root, in scope, enforce, code_check, guard, backstop, expire, remember,
written; about 24 are the scrubber treating Windows temp-folder paths (`C:\Users\...\AppData\Local\Temp\tmpab12cd`)
as random-looking.

## Setup
Branch `feat/win-native`, worktree `.worktrees/win-native`, after W3's review (read `git log`).
Audit `plan/s8/win-w4/audit.md`, committed, model recorded. Owns the product modules under
`solution/lib/say_once/` where they handle paths, new test files, and test files only as step 3
allows. Never `git stash`. Do not push.

## Change
1. **Triage first, in the audit, before any fix:** run the Windows loop (as in W3's audit: throwaway
   clone in the Windows temp folder, `HOME` and `USERPROFILE` inside it, PATH explicit, no
   WindowsApps, never the owner's Claude files, never Claude Code; the CI-style run from PowerShell)
   and read every failure. Classify each as (a) a product bug a Windows user would hit (say what the
   user would see), (b) a test that hardcodes a POSIX form while the product is right, or (c) W5
   (symlinks, encodings, other). Counts per class and per module.
2. **(a) Product:** one place in the product that turns a path from Claude Code (hook payload,
   `CLAUDE_PROJECT_DIR`, cwd) into the form say-once stores and compares: forward slashes,
   relative to the project root, the drive letter compared without case, case-insensitive
   comparison on Windows only where the filesystem is (say how you decide). Rule files keep
   forward-slash paths so a rule written on Linux matches on Windows and back. Every module that
   compares paths uses it. macOS and Linux behaviour unchanged: every existing test passes unchanged
   on POSIX.
3. **(b) Tests:** a test whose expectation hardcodes `/` may build the expected value with the
   product's own path form, only if on POSIX the expected value stays byte-identical, and the test
   asserts the same thing on Windows. List each changed test in the audit with the before and after
   expected value on both systems. Never remove or weaken an assertion; when in doubt, stop and write
   it in the audit (the owner's rule: loosening an assertion is the owner's call).
4. **Scrubber, Windows temp paths:** part (a) of the redaction rule (PR #88: a random-looking
   segment of a path that exists inside the project root is kept) must split Windows paths on `\` as
   well as `/`, with the same existence check and the same root containment. Nothing else in secret
   handling changes: `.env` values, token patterns and the password pass are untouched. The
   must-still-redact tests of #88 and #92 stay green unchanged, and add their Windows-separator
   twins (a token-shaped segment in a `\` path that does not exist is still redacted).
5. Record the Windows totals before and after (both loops) and what is left for W5.

Mutations, prediction first: make the path normaliser keep backslashes; make the scrubber's split
ignore `\`.

## Gates
`python3 -B tests/run_parallel.py`, `SAY_ONCE_TEST_NO_GIT=1`, `tests/run-py39`, `./check`
(`claude plugin validate` allowed, no Claude Code session). Delete the Windows clone and every
`say-once-*` folder in the Windows temp folder; show them gone. Conventional Commits, no
attribution, clean tree. Aim for 5 hours; a halfway note in the audit.

Also from W3's landing review (`plan/s8/win-w3/audit.md`): the in-process test setup clears any
outer `CLAUDE_PROJECT_DIR` (it is read before `SAY_ONCE_PROJECT`, so an outer value makes tests
write rules into that folder), on every OS, with no assertion changed; and one test of
`find_git_bash` refusing a system-folder bash through the git-on-PATH or Program Files route.

---

## Revision 1 (author, after `plan/s8/win-w4/critique.md`, verdict accept with changes; this section wins)

Read the critique in full at `/home/raoni/projects/say-once/plan/s8/win-w4/critique.md` (main
checkout, read-only) and apply all 12 findings as written there, with these author decisions
(recorded in `plan/status.md`):
- Finding 1: the triage decides the scrubber's real cause before step 4 is built. The
  `test_s8_redact_b` tests that fail on Windows because `main._cli_data_dir` gives no data folder
  there stay as they are: not skipped, not changed, listed in the audit by name. The gate stays.
  This is now a question for the owner (`plan/waiting-for-paulo.md`); do not decide it.
- Finding 2: step 4 applies only on Windows (`os.name == "nt"`) and fails closed: the existing
  containment, cap and `.env`-first order, no case folding. On POSIX the scrubber is byte-for-byte
  unchanged. The rule applied is the owner's approved part (a), not a new exception.
- Findings 3 and 4: the case rule and the one place (`scope.relpath_of`, a pure function whose
  Windows rules a test can switch on) as the critique words them.
- Finding 5 and the smaller ones as written. Git Bash `/c/...` paths inside Bash commands are W5.
  Before totals from W3: serial in Git Bash 117 (97 failures, 20 errors); CI-style from PowerShell
  108 (105 failures, 3 errors, 26 failed modules).

---

## Revision 2: the fix round (author, after the landing review in the audit; this section wins)

Read `plan/s8/win-w4/audit.md`, "## Landing review". Fix:
1. Finding 1, fail closed: on Windows, a `\` path is never kept when its text holds `=` (the same
   rule then holds on every OS: what `/` redacts, `\` redacts). Add a test that runs on every OS with
   `secrets._is_nt` patched to True, for `cache\v=<RND>` and `cache\v=<RND>\x` with `<root>/<RND>`
   present: redacted. Watch it fail against today's code first, and record that.
2. Finding 2: run the first mutation (the normaliser keeps backslashes) once in the Windows loop,
   prediction first, and record the result; revert. Delete the Windows clone and every
   `say-once-*` folder it leaves, and show them gone.
Finding 3 is a separate slice on main; not here. Add "## Fix round" to the audit. One fix round:
commit, clean tree, gates as before.

---

## Revision 3: one small extra round (author, after the re-review in the audit; this section wins)

Read "## Re-review" in `plan/s8/win-w4/audit.md`. The rule, simplest and fail closed: on Windows
(`_is_nt()`), the path keep never applies to any token or run whose text holds both `\` and `=`,
whatever the order and whatever separators follow. POSIX unchanged. Tests, every OS with `_is_nt`
patched, watched failing first: `cache\v=<RND>/x`, `cache\v=<RND>`, `cache\v=<RND>\x`,
`a/b\v=<RND>`, with `<root>/<RND>` present: all redacted. Add "## Revision 3" to the audit. Commit,
clean tree, the same gates. No Windows-side run needed.
