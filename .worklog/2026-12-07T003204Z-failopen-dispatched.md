# failopen critiqued and dispatched; onFailure dropped from the lane

**Their words:** none since the last entry.

**What I did:** The Opus critic accepted the failopen task with changes (8 findings):
- the PowerShell lookup must include powershell.exe;
- no real hook exits 2, so a stub must test exit codes;
- the guard test's wording would fail on the correct string;
- my suggested mutation would survive;
- the look.md step must name an honest test method;
- the sh test must be skipped where there is no sh;
- the test file must be named;
- the onFailure step goes beyond the slice's exit.

I took that last one and dropped onFailure from the lane. The ADR records it as deferred, with reasons. This is an execution fork I decided and am reporting to the owner. I appended Revision 1, created the worktree on fix/s8-failopen, and started a Sonnet executor.

**Files changed:** plan/s8/failopen/TASK.md (uncommitted).

**Where it stands:** not finished. Running: the failopen and 8b executors and the redact-middle critique.
