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
