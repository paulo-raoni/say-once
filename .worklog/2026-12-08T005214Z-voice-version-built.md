**Their words:**
(none since the last entry; only a helper-agent report arrived)

**What I did:**
- The edit executor reported the voice version built (79df24d): ~/say-once-demo/final/say-once.mp4, 2:31, 1080p, AAC 48 kHz.
  - A new voice.py cuts "exactly" and the stale-instructions sentence, shortens pauses over 0.8 s, adds 25 ms fades, applies atempo 1.1 (1.15 was not needed), and shifts the word times.
  - Picture rows are keyed to the spoken words. All the "fixed on screen" items are kept, with no burned captions.
  - It looked at one frame per element. Nobody has listened to the result; an agent cannot hear.
- I checked the shifted word times myself: "exactly" and "stale" are gone (290 words left). The file has 1920x1080 H.264 and 48 kHz AAC, 151.08 s.
- Started a fresh Opus reviewer for the final check: every frame for personal data, sync of each sentence to the picture, the forbidden elements, and the audio levels and gaps.

**Files changed:** none by me.

**Where it stands:** Not finished. The final review is running. The install check waits for the owner's answer on folder trust.
