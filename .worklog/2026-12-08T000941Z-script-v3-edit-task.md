**Their words:**
(none since the last entry; only helper-agent reports arrived)

**What I did:**
- The Opus script checker compared every v2 sentence and scene element with frames of the 1080p take and with the plugin, and proposed v3 with 9 changes (anchors kept):
  - "starts fresh", no "exactly";
  - job 2 is the rule brought back when Claude opens the file, not a hook refusal;
  - "It stops coming back";
  - "I log one strike" with a "typed by hand" note; "you can say why";
  - "enforces simple rules", "never stores secrets";
  - on-screen fixes.
  It flagged that the written-CLAUDE.md-rules extension has no footage.
- I wrote v3 into plan/s8/video/script.md, plus one more change of my own: "in plain words" in place of "the way I'd say it to a colleague", since the typed request adds a save instruction. Committed on docs/s8-video-edit.
- I decided to record one short shot for the written-rules extension (a hand-written "Never run `npm publish`" line, refused by the hook).
- Wrote the edit task (that shot, then a timeline-driven ffmpeg edit with captions, and a hook for the voice later) and started a fresh Opus critique of it.
- The Opus extensions checker found:
  - compaction re-serves rules (marks cleared; unscoped rules missing from CLAUDE.md listed again);
  - in subagents, blocks and path refusals fire, but keyword reminders and the Stop note do not, and the per-session marks may be shared;
  - hand-written CLAUDE.md lines that ban a backticked command or path are enforced as w- rules.
  I saved its findings to plan/s8/readme-extensions/facts.md.

**Files changed:** plan/s8/video/script.md (v3), plan/s8/video/script-check.md, plan/s8/video-edit/TASK.md (docs/s8-video-edit); plan/s8/readme-extensions/facts.md (main checkout, untracked).

**Where it stands:** Waiting for the owner on the v3 text (they record after it) and the transcriber OK. The edit task is in critique.
