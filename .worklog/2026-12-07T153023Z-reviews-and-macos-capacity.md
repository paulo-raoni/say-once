**Their words:**
(none since the last entry; only helper-agent reports and CI results arrived)

**What I did:**
- skill-scope:
  - The Opus landing review said land, but found the hint grew `secrets.own_text`. That would let a short `.env` value pass the scrubber, so I did not land it and wrote a fix round (Revision 2).
  - The executor kept the hint out of `own_text`, but its test compared against a frozen copy of main's set, which the other branches in flight would break. I wrote Revision 3 for a test that checks only this hint, and the executor did it.
  - An Opus re-review is running.
- save-seen and learn-compound: built by Sonnet executors; Opus landing reviews are running.
- CI: the macOS jobs on #99 and #100 were cancelled by GitHub ("not acquired by Runner ... capacity constraints"), not failed. The runs cannot be rerun until their last queued jobs end.
  - My plan if capacity stays short: merge the docs-only PRs (#99, #102) on all Ubuntu checks plus the macOS jobs that ran. #100 and #101 wait for macOS.

**Files changed:** the skill-scope TASK.md in its worktree (Revisions 2 and 3); commits on the slice branches, made by the agents.

**Where it stands:** Not finished. Three reviews and the wrapper-forms fix round are running. Four PRs wait on macOS capacity.
