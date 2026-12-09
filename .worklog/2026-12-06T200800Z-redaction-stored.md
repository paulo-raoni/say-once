# Redaction investigation: stored too; brought to the owner

**Their words:** none since the last entry.

**What I did:** The Opus investigator reported that it is not display only. Every path field of a saved rule goes through the entropy scrub before it is written (store._scrub_free_text, store.py:219-246), so a random-looking folder name is stored as [secret]:
- scoped rules and forbid checks about such a folder never fire;
- an until-path-gone rule ended at once while its file existed;
- anchors with [secret] are silently skipped.

If the random segment is only in the project root (the macOS temp case) and the rule paths are relative, it is display only. The estimates: 0.5-1 day for the owner's exists-on-disk exception in secrets.py, which also covers paths that exist at save time; 2-3 days for the stored case done properly. One gap the owner's rule leaves open: every update re-scrubs, so a removed folder's path gets redacted later. The owner's rule says to bring the stored case to them, so I am not starting it. I am asking whether to list it in the README's known limits tonight.

**Files changed:** none by me. The investigator wrote plan/s8/redact-paths/investigation.md.

**Where it stands:** waiting for the owner on the redaction fix and the README line. Running: the timing-baseline review and the PowerShell investigation.
