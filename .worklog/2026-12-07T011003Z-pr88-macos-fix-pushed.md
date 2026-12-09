# PR #88 macOS test fix pushed

**Their words:** none since the last entry.

**What I did:** The Sonnet executor told me it fixed the macOS-only test: the expected value now runs the part above the root through `support.scrubbed`, and the random folder inside the root must still be kept whole. It found no other test with the same pattern, and the suite took 58.4 s. I read the 4-line diff myself and it matches. I pushed fix/s8-redact-middle to PR #88 so macOS CI runs again. #88 lands after the suite-speed lane, so the suite stays under 60 s.

**Files changed:** none by me (pushed fix/s8-redact-middle).

**Where it stands:** not finished. Running: PR #88 CI, the W1 review and the suite-speed critique. Waiting for the owner on redaction (b) and on the recording tools.
