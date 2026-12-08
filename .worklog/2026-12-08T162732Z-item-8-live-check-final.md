**Their words:**

(none since the last entry)

**What I did:**

The Sonnet agent re-ran item 8's live check on the final commit (3dc6e55): 9 of 9 runs passed by its report (Sonnet 3, Opus 2, plus a bare `say-once list` and a chained full-path command on each model), with the run files kept and the table in the lane's audit. I checked two run files myself. In the first Opus run, the only denied command was a full-path add chained with `&& ... list`, which the hook correctly did not allow (the audit row calls it just "first add attempt"); the lone add and list that followed got say-once's allow. In the bare-command run, `say-once list` was denied with no allow. One Sonnet run used a shell variable holding the path in a chained command, which was denied.

**Files changed:** none in this entry (the audit commit is local on feat/s8-auto-allow).

**Where it stands:** not finished: waiting on the full live suite on the final commit; #129 macOS re-run.
