# W7 audit

- Skipped on Windows only: 10 redact_b tests that need the digest to trust a path (Flow x9, GitFlow x1);
  the same-size-edit test (no change time). Inline narrowing: 0600 asserts in AtomicWrite and
  Rules.test_nothing_stored (rest runs), the link's own utime in H9, the `--said-by` stderr wording for [cr].
- Still runs on Windows: every redact_b test asserting a token or hand edit is redacted (no-digest test
  guards its unlink); "no temp file"; prune test minus link age; [cr] still refused and nothing stored.
- Added: test_a_trailing_carriage_return_is_refused_or_stored_without_it (all platforms).
- Limits: docs/limits.md "Native Windows": redaction (b) off; access lists not 0600; no change time.
- Symlink time: test-only, no limits line (prune never touches a link; only the test cannot age one).
- Skips watched on Linux by forcing sys.platform="win32": 11 skipped with reasons; inline branches ran green.
- Not run: real Windows CI (not dispatched).

## Landing review

Independent reviewer (Opus), diff 4e6446f..c117a92 read in full. Verdict: **fix round** (small: one test line, three doc wordings).

1. macOS and Linux assert less in one place. `test_s8_redact_b.Flow.test_no_digest_file_everything_is_scrubbed_as_today`
   now guards `os.unlink(self.digest_file())` with `os.path.exists`, on every platform. Before W7 the test errored
   on Linux if the command stopped writing the digest; now it passes. Shown by the mutation below: with the command's
   digest switched off it stayed green. Fix: gate on `sys.platform == "win32"` (or assert the file exists off
   Windows). Every other change is inert off Windows: `NEEDS_DIGEST` and the FixRound skip are `skipIf(win32)`; the
   0600, link-utime and `[cr]` stderr changes are `if not win32` around unchanged asserts; the new test only adds.
2. Windows skips (forced on Linux by patching each module's `sys.platform` at import and run time): 11 skipped, with
   reasons, 39 others green, matching the audit. Every hand-pasted-token, laundering, `.env`, corrupt-digest,
   wrong-pair and forged-folder test still runs. Skipped redact_b tests that assert something IS redacted:
   `test_the_twin_..._is_redacted` (the `cache/[secret]/**` assertion would hold on Windows; only its "anchor kept"
   line needs the digest), `test_a_token_pasted_beside_a_trusted_path_in_the_same_field_is_redacted` (on Windows
   both entries would be `cache/[secret]/**`; it could run with a per-platform expected value), and
   `test_a_digest_file_from_another_project_trusts_nothing` (the clone's redaction would hold; `shutil.copy` of the
   missing digest and the final "kept" line would not). A token in a path field stays covered on Windows by
   `test_a_hand_pasted_token_in_a_path_field_is_redacted_on_rescan` (known shape and random) and
   `..._in_every_path_field_is_redacted`, so no redaction gap; narrowing the first two is optional.
3. The `--said-by "Marta\r"` test is real: on Linux it takes the "stored" branch (trailing CR stripped). It
   stayed green with only the CLI's strip and printable check removed, because `store.py:144` strips again; with
   those plus `store.py:144` changed to `strip(" ")` it failed with `'\r' unexpectedly found in 'Marta\r'`.
   Reverted; `git diff --stat` empty.
4. Limits lines against code:
   a. (b) line claims more than the code: `main.py:75` turns off only the command's data folder. The hooks still
      use `CLAUDE_PLUGIN_DATA/<digest>` on Windows (`main.py:104`), and a hook's `store.update` with a new `check`
      at a strike (`enforce.py:847`) records a digest for its glob. Say "a path the `say-once` command wrote". The
      `NEEDS_DIGEST` comment "The command and the hooks keep no digest" is false for the hooks; fix with it.
   b. 0600 line: `state.atomic_write` gets 0600 from `mkstemp`, and on Windows a file inherits its folder's ACL.
      True for the data folder (under the profile); rule files in `.say-once/` inherit the project folder's ACL,
      which is the profile's only if the project sits under it. Say "the folder's own access lists".
   c. Same-size edit: the signature is size, mtime_ns, inode, ctime_ns (`store.py:934`); on Windows Python's
      `st_ctime` is the creation time, so an in-place same-size edit with the mtime put back is missed. The line
      is right about the effect, but "Windows keeps no change time" is wrong (NTFS keeps one; Python does not
      expose it as `st_ctime`). Say "Python reports no change time on Windows".
5. Symlink time: agreed, test-only. `state.prune` reads `_regular` (lstat) and never removes a link, so a user sees
   nothing. On Windows the link stays fresh, so the "a link is kept" check is weaker there (it would be kept for
   age anyway); unavoidable. Nit: the comment cites "docs/limits.md, Native Windows: test-only", a line that does
   not exist; point at the audit instead.
6. Mutation (mine, a line the executor did not touch). Prediction written first: `main.py:75` -> `if True:` (the
   command never gets a data folder, as on Windows) must fail exactly the 10 `NEEDS_DIGEST` tests and keep the
   other 22 redact_b tests green, including the no-digest test (finding 1). Result: 6 failures + 4 errors, exactly
   those 10; the rest green. This also shows the non-skipped redact_b tests pass with the command's digest off.
   Reverted with `git checkout`; `git status --short` and `git diff --stat` empty.
7. `python3 -B tests/run_parallel.py`: 62 modules, 1430 tests, 0 failures, 0 errors, 19 skipped. `./check` not
   run by me. Not verified: real Windows (CI not dispatched).

## Fix round

- No-digest test: the guarded unlink is now Windows-only; off Windows it unlinks unconditionally, as on main.
- Twin and token-beside-a-trusted-path tests now run on Windows (no skip); on Windows the twin asserts only the
  scope path is redacted, and the second expects both entries scrubbed. Off Windows the asserts are unchanged.
- docs/limits.md: (b) is off for the command only, hooks still keep a digest; `.say-once/` takes the project
  folder's access lists; same-size edit worded as Windows reporting another time as change time. Test comments fixed.
- Forcing win32 on Linux: the twin passes; the beside-path test cannot be simulated there (Linux still writes the digest). Real Windows CI is not run.

## Re-review

Independent re-reviewer (Opus), diff 02c2869..d4420fc read in full. Verdict: **not yet** (one wrong Windows expected value).

1. macOS and Linux assert what main asserts. Against `origin/main:tests/test_s8_redact_b.py`, the differences that are
   not Windows-gated are: the `shlex`/`sys` imports; `support.wrapper_argv(...)` in place of `[support.BIN, ...]`
   (two places), which `build_wrapper_argv` returns unchanged as `[wrapper] + args` off `nt`; and
   `shlex.quote(self.dd)` in the `SAY_ONCE_DATA` export check, which matches `main.py:197` (already quoting on main)
   and equals `self.dd` for the plain temp paths the tests use. Everything else is `NEEDS_DIGEST` (skip on win32) or a
   `sys.platform` branch whose non-Windows side is main's line. The no-digest test now unlinks unconditionally off
   Windows: finding 1 is fixed.
2. Twin test: its Windows value is right. Simulated on Linux with `main.py:75` forced to `if True:` (the command keeps
   no data folder, as on Windows) and the test module's `sys.platform` set to win32: it passes, and its remaining
   assertion `["cache/[secret]/**"]` still proves the hand-pasted value is redacted.
3. **Token-beside-a-trusted-path test: its Windows value is wrong.** The same simulation fails it:
   got `['cache/[secret]/**']`, expected `['cache/[secret]/**', 'cache/[secret]/**']`. With no digest both entries
   scrub to the same string, and `store._str_list` (store.py:80, `item not in out`) drops the duplicate during
   `validate`. Real Windows CI should fail the same way. Fix: on win32 expect `["cache/[secret]/**"]`; that value still
   proves the token is gone (no `ghp_` remains). The fix round's note that this test "cannot be simulated" on Linux is
   not so: the simulation above does it.
4. Limits wording is true. (b): `main.py:75` gives the command no data folder on `nt`, so it records no digest;
   hooks get `CLAUDE_PLUGIN_DATA/<digest>` (`main.py:104`), and a strike's `store.update` with a derived `check`
   (`enforce.py:847`) goes through `_write` -> `_record_digests` with that value given, so "the hooks still keep a
   digest for a check they derive when a rule strikes" holds. Access lists: `atomic_write` uses `mkstemp` beside the
   target, so data-folder files and `.say-once/` rule files inherit their folder's ACL. Same-size edit: the signature
   uses `st_ctime_ns` (`store.py:934`), which Python on Windows fills with the creation time; nit, it is Python, not
   Windows, that reports it, but the effect stated is right. Both fixed test comments are true.
5. Mutation (mine; a line the executor did not touch). Prediction written first: `store.py:502` `_is_trusted` ->
   `return True` must fail the twin and the no-digest test and keep the token-beside-a-trusted-path test green (a
   known-shape token is caught without the random-name step). Result: twin and no-digest failed, beside-path stayed
   green, as predicted; 13 failures and 6 errors in the module in all, every one a digest-guard test (corrupt,
   other-project, wrong-pair, laundering, random-looking hand-pasted), which is what trusting every path should break.
   Reverted with `git checkout`; `git status --short` and `git diff --stat` empty.
6. `python3 -B tests/run_parallel.py`: 62 modules, 1430 tests, 0 failures, 0 errors, 19 skipped. `./check` not run by
   me. Not verified: real Windows (the CI run on this branch was not awaited).
- Revision 2: the beside-path test's Windows value is ["cache/[secret]/**"] (store._str_list drops the duplicate); unconfirmed until Windows CI.
