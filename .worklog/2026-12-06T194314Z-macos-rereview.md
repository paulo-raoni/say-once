# macOS fix round re-reviewed (land, pending CI); CI running

**Their words:** none since the last entry.

**What I did:** The Sonnet executor told me it made the fix round, tests only. Expected paths now go through tests/support.scrubbed() (secrets.scrub), and the status NoPython tests set the test-only switch. On a stand-in with a 32-character random folder name, 5 tests failed on the lane head and passed after the fix. I merged it into ci/s8-actions and pushed (CI run 47692905297). The Opus re-review said land, pending macOS CI: the assertions are still exact, the scrub step is load-bearing (a no-op turns 5 red), and nothing was skipped.

**Files changed:** none by me. Branch ci/s8-actions: one merge commit, pushed.

**Where it stands:** not finished. Waiting on CI run 47692905297. Waiting for the owner on the Windows plan.
