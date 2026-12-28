**Their words:**

(none: no new message from them since the last entry; this reply answers a CI notice)

**What I did:**

- The CI of #141 on b54b962 reached 16 of 16 green on the seventh attempt; the fifth and sixth were cancelled for lack of a macOS runner.
- I checked that the commits after b54b962 change only the work log, then merged #141 into main (8b0411f), as they had approved.
- I tried to create the tag v1.1.0, first with git, then through the GitHub API. This session refused both (HTTP 403), so I stopped. There is no tag v1.1.0 and no 1.1.0 release yet.
- I wrote the release notes from the changelog for them to publish the release themselves.

**Files changed:** this entry only (after the merge).

**Where it stands:** blocked: main says 1.1.0; the tag and the GitHub release wait for them, because this session may not create either.
