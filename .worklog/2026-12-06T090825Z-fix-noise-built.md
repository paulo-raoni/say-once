# fix-noise built; review started

**Their words:** none since the last entry.

**What I did:** The Sonnet executor told me fix-noise is built:
- 8a: the exact `/dev/null` target is dropped;
- 4: the refusal wording is fixed, with no append allowance;
- 8b: held for the owner.

It reports 981 tests passing, its mutations caught, and three live tests passing on Sonnet. It also said it ran two of them in parallel, against the task. I started a fresh Opus reviewer, which also runs the scope live test on Opus.

**Files changed:** none by me.

**Where it stands:** not finished. The fix-noise review is running, and fix-secret-vars is still building. Waiting for the owner on 8b, the features, 4d and the status command.
