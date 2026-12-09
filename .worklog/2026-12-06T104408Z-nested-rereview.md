# fix-secret-nested fix round done; re-review started

**Their words:** none since the last entry.

**What I did:** The Sonnet executor reported on the fix round:
- the nested pass now runs after the prose and flag passes, so all seven of the reviewer's cases give main's output;
- the flag and quoted passes see the original text;
- a 256-character window makes the work linear (0.18 s at 200 KB, against 4.5 s before);
- the audit example uses `(at)`;
- there is a property test against the no-re-scan behaviour;
- 1062 tests pass, and ./check passes on the merge.

I sent it back to the same Opus reviewer for a re-review. Its main target is the new 256-character window: whether a nested secret beyond or across it can be missed.

**Files changed:** none by me.

**Where it stands:** not finished. The nested-secret re-review is running. Waiting for the owner on 8b, the features, 4d and the status command.
