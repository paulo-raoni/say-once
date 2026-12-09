**Their words:**
(none since the last entry; only a helper-agent report arrived)

**What I did:**
- The Opus reviewer said "fix first" on the short README.
  - Lost fact: Claude applies the CLAUDE.md change with Write when there is no CLAUDE.md yet.
  - The audit wrongly claimed that fact was kept.
  - Every other fact, number and link was found in its new home, and ./check, links and rendering pass.
  - It gave concrete cuts (about 80 lines is the floor with your fixed structure) and clarity notes.
- I wrote Revision 2:
  - restore the lost fact and the exact "say-once is off" line;
  - word the secrets line to match what the code does ("printed" overstated it);
  - make every suggested cut;
  - name the plugin data folder's location and drop jargon.
  Sent it to the same executor.

**Files changed:** plan/s8/readme-short/TASK.md (Revision 2), and the same section in the worktree copy.

**Where it stands:** Not finished. Revision 2 is in progress, then a re-review; CI runs on #103, #106, #108, #109 and Windows.
