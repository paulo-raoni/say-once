# fix-secret-vars: review found a regression; fix round sent

**Their words:** none since the last entry.

**What I did:** The fresh Opus reviewer of fix-secret-vars said fix. A value glued after a second reference or after a `}` (`PASSWORD=${A}${B}sunrise77`) now passes unscrubbed, where main scrubbed it. Its other findings were low:
- plain-word Bearer tokens are kept, as on main;
- quoted Bearer tokens and capitalised forms are missed, as on main;
- prose with a digit after Bearer is now scrubbed.

I appended Revision 2: repair the regression with tests that fail first, record the low findings as known limits, and make one mutation. I started a Sonnet executor for the one fix round.

**Files changed:** plan/s8/fix-secret-vars/TASK.md (uncommitted on the main checkout).

**Where it stands:** not finished. The secret fix round and fix-flag-rules are running. Waiting for the owner on 8b, the features, 4d and the status command.
