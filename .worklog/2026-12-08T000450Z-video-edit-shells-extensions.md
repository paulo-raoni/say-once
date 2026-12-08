**Their words:**
[pasted: the owner's note, drafted by a planning session from their notes and agreed by them, about 35 lines.
1. The video edit is mine end to end, the owner only narrates. Use script v2 (path [removed]), copied to plan/s8/video/script.md in place of narration.md. Build from raw/ with crop, zoom, highlights, short cards and a strike counter. Check every v2 sentence against the 1080p take and fix what promises more than the screen shows, telling the owner what changed; the owner records only after that. One audio take goes into ~/say-once-demo/voice/; the edit picks the last complete take per block by anchor words, which needs word timestamps: name a transcriber and its official source before installing. Until the audio arrives, cut with the narration as captions. Then a frame review with the pop-up hidden, and the final path. Deadline Tuesday 18:00 BRT.
2. Nine shells still run: list them and stop the stale ones.
3. Two docs-only changes from reading other entries, after the freeze: a README "Extensions" table with an "In the video" column (docs/storage.md's extensions, enforcing rules already in CLAUDE.md, re-serving after compaction, checked in expire.py and remember.py), and the video link near the top; and check whether refusals and reminders reach a subagent's tool calls through PreToolUse, with one line in docs/limits.md for what doesn't.]

**What I did:**
- Shells: the nine were waiters left by the first video executor (about 4 h old). Each looped "until no record.sh process runs", but matched its own command line, so it never ended. I stopped all nine and confirmed by process list that none is left. That executor then reported finished.
- Created worktree docs/s8-video-edit from main. Copied script v2 to plan/s8/video/script.md and removed narration.md, after checking it holds no personal path. Committed.
- Started two Opus agents, both read-only: one checks every v2 sentence and scene element against the 1080p take and the plugin, and writes a v3 text with a list of changes; the other checks compaction re-serving, whether hooks reach subagent tool calls, and what say-once does with hand-written CLAUDE.md rules.
- No transcriber is installed and there is no GPU. Created ~/say-once-demo/voice/. Parked the transcriber question in plan/waiting-for-paulo.md (on the video-edit branch): whisper.cpp from its official repo, or openai-whisper from PyPI.

**Files changed:** plan/s8/video/script.md (new), plan/s8/video/narration.md (removed), plan/waiting-for-paulo.md, all on docs/s8-video-edit.

**Where it stands:** Not finished. The script check and the extensions check are running. The transcriber waits for the owner's OK.
