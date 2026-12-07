# Critique of plan/s8/win-w5/TASK.md (C-74)

Critic model: Opus 5.5, a fresh context that did not write the task. Read: the task, `plan/s8/windows/PLAN.md`
(main checkout, with its uncommitted lines), and on `feat/win-native` (25f0d37, read-only through `git show`):
`plan/s8/win-w4/audit.md` (all of it), `solution/lib/say_once/paths.py`, `scope.py`, `main.py`, `enforce.py`
(`_segments`, `_in_glob` route), `guard.py` (`_word_path`), `backstop.py` (`command_is_read_only`),
`tests/run_parallel.py`, and the tests behind each item (`test_s8_macos_links`, `test_hardening_1`,
`test_s8_said_by`, `test_packaging`, `test_blind_b`, `test_hooks`, `test_s8_redact_b`, `tests/e2e/_harness.py`).
Nothing run on Windows; one stdlib check on Linux (`ntpath.abspath`).

**Verdict: accept with changes.** Most items are true and rightly sized. Two items are misdescribed: the Bash
`C:\` case and the digest's normal form. One planned mutation cannot fail. Findings 1 to 5 must change before
dispatch. Findings 6 to 12 are smaller.

## Findings

1. **The `C:\` half of the Bash item is test-only. The product must not "map" it.** The one failing test,
   `test_s8_macos_links.Hooks.test_bash_through_the_link_brings_the_rule`, builds
   `"cat %s/api/app.py" % self.via` with no quoting. On Windows that gives `cat C:\Users\...\via/api/app.py`.
   Git Bash itself would read that word as `C:Users...via/api/app.py`, and `scope._tokens` (shlex, posix)
   reads it the same way. So the product agrees with the shell here. Nothing can be recovered from a word
   whose backslashes the shell has already removed, and "mapping" it would mean guessing. A quoted
   `'C:\...'` or `"C:\..."` keeps its backslashes in both bash and shlex, and `paths.relpath_of` on nt already
   counts it as absolute (W4). **Change wanted:** class this item as (b) test-side. Fix it the way W4 fixed
   the env-file tests: build the command with `shlex.quote(self.via + "/api/app.py")`, which is
   byte-identical on POSIX for a temp path. Optional product part, nt only: `scope._path_words` drops a word
   that has no `/` and does not exist, so a quoted `'C:\proj\new.py'` (a new file) is not seen. If the task
   wants that, it should say so, and limit it to words matching `paths._DRIVE`. Otherwise it should list it
   as a known gap.

2. **The `/c/` mapping is sound only with a precise place and gate. The task should name both.** Today on
   Windows, `/c/Users/me/proj/a.py` reaches `_relpath_nt`, which reads it as absolute on the current drive:
   `ntpath.realpath` turns it into `C:\c\Users\...`, which lies outside the root. It does not misread a POSIX
   path on Linux, as long as the mapping is gated on `flavour is ntpath` as `paths.to_rule_form` is.
   `os.path` is `ntpath` only on Windows. **Change wanted:** write the item as follows.
   - One helper in `paths.py`, for example `from_bash(word, flavour)`. It maps only `^/([A-Za-z])(?=/|$)` to
     `X:` with the letter upper-cased, and only when `flavour is ntpath`. Otherwise it returns the word as it
     came. It does not map `/cygdrive/c`, `/mnt/c`, `//server/share`, `/tmp` or `/usr`; those stay outside
     the root, which is fail-safe for showing a rule.
   - It is called only on Bash words, never inside `relpath_of`. A `file_path` from Read/Write/Edit is native
     Windows, and `/c/x` there names `C:\c\x`.
   - Call sites: in `scope.bash_touches`, the path words, the redirect targets, and the `cd`/`pushd` target.
     The `cd` target matters because `ntpath.join("C:\\proj", "/c/Users/...")` gives `C:/c/Users/...`, so
     `cd /c/.../src && cat a.py` is wrong without it. Also the `cd` target in `enforce._segments`, which feeds
     the "sure" route of the write check (`_in_glob`). Without it the two enforce routes disagree.
   - Tests: on Linux, the helper with `ntpath` (`/c/x`, `/C/x`, `/c`, `/cc/x` unchanged, `/c:x` unchanged) and
     with `posixpath` (`/c/foo` unchanged). Also a `bash_touches` test on Linux with a root under a real
     folder named `c`, for example `<tmp>/c/proj`, showing that the POSIX answer is unchanged. Plus one
     nt-only hook test: a `cat /c/...` command shows the scoped rule.
   - Not mapped, and recorded in the audit as a known gap for the owner: `guard` (`_word_path`) and
     `backstop.command_is_read_only`. On Windows, guard's pre-check does not see a Bash write to
     `/c/.../CLAUDE.md`. The backstop catches it afterwards. Building that is beyond W5's exit.

3. **The digest item's premise is half wrong, and the normal form it asks for breaks tests.**
   `main.project_root` passes the root through `os.path.abspath`. On Windows that is `GetFullPathNameW`,
   which already turns `C:/proj` into `C:\proj` and removes a trailing separator, `.` and `..`. The Linux
   fallback `ntpath.abspath` does the same (checked: `'C:/proj' -> 'C:\\proj'`). So `C:/proj` and `C:\proj`
   already give one data folder. Only the drive-letter case still splits them (`c:\proj` stays lower case).
   W4's audit line saying the three give different folders is wrong for `C:/proj`. Hashing a `C:/...` form,
   as the task asks, would change the digest of every Windows root. It would also break, on Windows, the
   tests that hash the raw root themselves: `test_hooks.py:91`, the `test_s8_redact_b.py:33` helper (already
   failing, but it would fail for a second reason after the owner's answer), and `tests/e2e/_harness.py:68`.
   **Change wanted:** the normal form is what `abspath` already gives, with only the drive letter
   upper-cased (`c:\proj` becomes `C:\proj`). Then every root with an upper-case drive keeps its digest, and
   no existing test changes. Put it in `paths.py` with `flavour`, called once at `main.py:101`. Folder case is
   not folded (`C:\Proj` and `C:\proj` still differ); say so in the audit. This item and finding 2 are not
   shown by any failing test. They are left over from PLAN row W4 ("C:/ vs C:\ from Claude Code"). Keep them
   only at this size.

4. **#92's pairing: the claim is true, and the change is safe only if `_cli_data_dir` is left alone.** The
   digest is computed once in `build_ctx` and used for both the hook folder and the CLI check, so it is
   already "the same function both sides". On Windows, `_cli_data_dir` returns None at its first line
   (`os.name == "nt"`), before the digest or `SAY_ONCE_PROJECT` is looked at. So the pairing never runs on
   Windows, and a Windows-only normaliser cannot make it trust more. **Change wanted:** state it plainly in
   the task. `_cli_data_dir` is not touched: the nt gate stays (it is the owner's question), and the
   `SAY_ONCE_PROJECT != root` compare stays a raw compare. Whoever later lifts the nt gate must also run that
   compare through the same normaliser; that is for that slice, not W5.

5. **The Linux digest mutation cannot fail.** For any absolute POSIX path, a drive-letter normaliser
   anchored at the start changes nothing; for a root without `\`, a `\`-to-`/` normaliser changes nothing.
   So "make the normaliser run on POSIX too" leaves every test green, and the prediction can only be "none".
   That proves nothing (C-27). **Change wanted:** use these mutations instead.
   - (a) The nt branch of the normaliser returns its input. Predict that the new `ntpath` unit test fails
     (`c:\proj` and `C:\proj` must give one digest) and nothing else does.
   - (b) To guard POSIX: add a pin test whose POSIX root holds a `\` and a lower-case letter followed by `:`
     inside it (for example `<tmp>/c:\x`). Its expected value is `sha256(raw)[:16]`. Then mutate by applying
     the nt rule on every OS, and predict that this pin fails.

   The `/c/` mutation also needs its prediction stated in full: the Linux helper tests from finding 2 fail as
   well as the nt-only hook test. Today no test uses `/c/` at all; the macos_links test from finding 1 uses
   `C:\` and would not notice.

6. **`os.utime(follow_symlinks=False)` is test-only, and the obvious fix would loosen a check.** Neither the
   product nor `solution/` calls `os.utime`. The calls are `test_hardening_1.py:289` (the link's own time)
   and `test_s8_redact_b.py:414`. On Windows the stdlib cannot set a symlink's own times. If the call is
   dropped on nt, the link stays fresh, and "an old link in the data folder is kept" passes without testing
   anything. That is a loosening under step 3. **Change wanted:** the task says the hardening_1 test stays
   failing on Windows, listed with this cause, unless the executor finds a route that keeps the link old. The
   redact_b call belongs to the 11 tests that wait on the owner.

7. **`\r` in `--said-by`: say what arrives before choosing a class.** The CLI in the test runs through
   `bash.exe` and the wrapper, with an argv list. MSYS may change CR on its way to native Python, and the
   same route exists in real use. **Change wanted:** the executor first records the `repr` of the value
   Python receives. If CR never arrives, the injection the test guards against cannot happen on that route.
   The existing subtest is then left unchanged and failing, listed with its cause. A new nt check of the
   in-process CLI (`main`/`cli` with `"Marta\rX"`) proves the refusal. The route of the existing subtest is
   never changed.

8. **Encoding: product clean.** Every `open(`, `read_text(` and `write_text(` under `solution/` already has
   `encoding=`, is binary, or is `os.open`/`fdopen`. The known case is `tests/test_packaging.py:103`
   (`test_python39_syntax`). The task can say "test-only unless triage finds another" and drop "(product or
   test)".

9. **Symlinks: true and test-only.** `target_is_directory=True` must also go on the relative folder targets
   in `test_s8_redteam` (`../docs`, `..`, `config/claude`). Windows decides a relative target's type from
   the process folder, not the link's folder. POSIX ignores the flag. File targets
   (`support.py:119`, `CLAUDE.md`, `AGENTS.md`) stay as they are.

10. **`TIMED_MODULES`: sound.** `test_blind_b.test_the_history_log_has_its_own_short_timeout` holds
    `assertLess(expire._cache(ctx).spent, 0.5)`, which is a wall-clock assertion, so it meets the comment's
    condition at `run_parallel.py:27-29`. The audit should record what it costs: blind_b then runs alone, at
    the end, on every OS.

11. **`make` from PLAN row W5 is missing.** PLAN names "`make` in the sample maker"; the task and W4's
    section 7 do not. **Change wanted:** the triage says whether any `make` failure remains, and if none,
    why (skipped, or already fixed).

12. **The boundary should be narrower.** "Owns product modules where an item below needs it" becomes:
    `paths.py`, `scope.py` (`bash_touches`, and `_path_words` only if finding 1's option is taken),
    `enforce.py` (the `cd` line of `_segments`) and the digest line of `main.py`. Not `_cli_data_dir`, not
    `guard`, not `backstop`, not `secrets`.

Checked and true: W4 Revision 3 is 25f0d37, the branch head. Section 7's list matches the task's items,
apart from the digest's form (finding 3) and the `C:\` cause (finding 1). The 11 redact_b tests and the
0600 asserts are owner questions in `plan/waiting-for-paulo.md`. No product `open()` lacks an encoding.
POSIX `relpath_of` gets no new branch from finding 2.
