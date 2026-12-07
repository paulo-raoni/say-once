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
