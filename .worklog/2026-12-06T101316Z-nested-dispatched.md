# fix-secret-nested dispatched

**Their words:** none since the last entry.

**What I did:** The Opus critic accepted fix-secret-nested with changes, in 9 findings:
- some fail-first cases already pass on main;
- a naive re-scan is quadratic;
- the comparison rule needs defining;
- more leaks of the same family exist.

It also listed new over-scrubbing, such as `?token_type=bearer` and `config: token_ttl=3600`. I accepted that over-scrubbing as the same rule main applies at top level. I appended Revision 1 and started a Sonnet executor.

**Files changed:** plan/s8/fix-secret-nested/TASK.md (uncommitted on the main checkout).

**Where it stands:** not finished. The nested-secret executor is running. Waiting for the owner on 8b, the features, 4d and the status command.
