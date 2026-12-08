**Their words:**
(none since the last entry; only a helper-agent report arrived)

**What I did:**
- The fresh Opus reviewer checked the voice version on 195 frames. Personal data: clean (only the stand-in name, the public repo, the key prefix; no header, pop-up, Stop-hook box; clean metadata). Every forbidden element is absent, and every frame box is on its line.
- Audio:
  - "exactly" and the stale sentence are gone;
  - no clipping (peak -1.4 dBFS);
  - no pause over 1.2 s;
  - the audio ends 2.7 s before the video.
- Sync: almost every element lands within 0.05 s of its word. Six are off:
  - a rule card 1.3 s early;
  - Claude's answer 2.4 s early;
  - "strike 2" under 1 s;
  - the "1" card leaving mid-phrase;
  - the rule JSON on for 1.3 s, with key underscores not rendering;
  - a refusal crop edge showing stray marks.
- I wrote Revision 5 for these six and sent it to the same executor.

**Files changed:** plan/s8/video-edit/TASK.md (Revision 5).

**Where it stands:** Not finished. The timing fixes are being built; the own-commands critique is running. The install check waits on folder trust.
