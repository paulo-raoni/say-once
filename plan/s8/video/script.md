# say-once: narrated video script, v3

v2 was drafted by the video-pipeline session, adjusted by the planning session and approved by
Paulo (git history of this file). v3 fixes every sentence that promised more than the 1080p take
or the plugin shows: see `script-check.md` for each check and change. The author also changed
"the way I'd say it to a colleague" to "in plain words", since the typed request adds "Save it for
the whole project, in CLAUDE.md too". The scene list below is v2's; where it differs,
`script-check.md` "Scene list changes" wins.

Format: 16:9 for YouTube, dark screen. The terminal is shown **zoomed in on the lines that matter
only**, with the key line in a coloured frame and everything else dimmed. One idea per scene,
8 scenes, about 2:50.

Changes from the video-pipeline draft (planning session):
- Scene 1 runs over the real terminal, dimmed, not over a blank card, and scene 2 is shorter. The
  challenge asks for "screen recording only", so cards stay short and the screen stays the core.
- Scene 3 shows where the rule went: the rule file and the CLAUDE.md line. The challenge asks the
  video to show "what your plugin kept and where it went".
- Scene 7 adds one extension, enforcing rules already in CLAUDE.md. Extensions break ties, and the
  challenge asks for each one to be shown in the video.

## Text to read

Marks:
- `/` short pause
- `//` long pause (breathe, 1 s); also the point to restart from after a mistake
- `_underlined_` anchor word: a scene or element starts on it; say it as written
- `[brackets]` how to say it

```
_Every_ Claude Code session starts fresh. /
You tell it something once, /
and next week, / a new session makes the _same mistake_. /
Or it keeps the rule, / but nobody remembers _who_ decided it, / or _why_. //

[slower] _say-once_ is a Claude Code plugin. /
It saves a decision with _who said it_, / _when_, / and _why_, /
and brings it back / where it applies. //

_One_. / Remember who, when and why. /
I tell Claude, in plain words: /
from now on we use _pnpm_, / because the lockfile is shared. /
It's saved as a _file_ in the project, / and one line in CLAUDE.md. /
Now, a _brand-new session_, / with no memory of the last one. /
I ask what we agreed, / and it answers with the rule, /
_who said it_, / when, / and the reason. //

_Two_. / Brought back where it belongs. /
This rule is scoped to one folder: / never edit _generated_ files. /
Working in the _server_, / the rule stays out of the way. /
But the moment Claude opens a _generated file_, /
say-once brings back the rule and the reason, / _before_ any edit happens. //

_Three_. / Rules that end on their own. /
Until the _redesign_ branch is merged, / keep the old layout. /
I _merge_ the branch. /
In the next session, / the rule has _ended_ by itself. /
It stops coming back. //

_Four_. / A rule that keeps being broken gets blocked. /
I log one _strike_. / Two strikes. / And now it's a _block_: /
every matching change is _refused_. /
Claude can't lift it on its own. / Only _you_ can, / and you can say why. //

[faster, like a list] It also _learns_ from commands that fail, /
keeps _CLAUDE.md_ short when a decision changes, /
_enforces_ simple rules you already wrote there, /
and never stores _secrets_. /
No network calls. / No model calls. //

[slower, closing] _say-once_. / Say it once.
[may improvise here, up to 5 s] a closing line of your own, such as "link in the description".
```

Leave about 2 s of silence before speaking and about 3 s after the last word (the closing card's time).
A mistake: stop, breathe, and repeat the whole sentence from the last `//`. Bad takes are cut in the
edit. A common word may be swapped for one that sounds more natural; only the underlined words must stay.

## Pronunciation (for Paulo)
- say-once: "SEI-uans" (both words, no pause)
- pnpm: "pi-ên-pi-ém" (spelled out)
- Claude Code: "clód côud"
- CLAUDE.md: "clód dót ém-dí"
- lockfile: "LÓK-fáil"
- scoped: "scôupt"
- redesign: "ri-di-ZÁIN"
- generated: "DJÉ-ne-rei-tid"
- stale: "stêil"
- enforces: "en-FÓR-sis"

## The scenes
Times estimated at about 140 words per minute with pauses. Each scene starts on its first anchor
word, and each element enters on its own anchor.

1. **0:02-0:18, over the real terminal, dimmed** (a frame from scene1.tape). Anchors _Every_,
   _same mistake_, _who_, _why_. On "Every", large over it: **"Every session starts from zero."**
   On "same mistake", below: "Session 1: you correct it → Session 2: same mistake", with the arrow
   and "same mistake" in red. On "who" and "why", two question marks.
2. **0:18-0:28, short card.** Anchors _say-once_, _who said it_, _when_, _why_. The name large and
   "say a decision once, and Claude keeps it"; three badges, one per word: **who · when · why**.
3. **0:28-1:04, scene1.tape.** Anchors _One_, _pnpm_, _file_, _brand-new session_, _who said it_.
   "One": card "1 · Remember who, when and why" (2 s). "pnpm": the typed request zoomed, "pnpm" and
   "because the lockfile is shared" highlighted. "file": 3 s on `.say-once/rules/<id>.json` with
   who, when and why framed, then the one CLAUDE.md line. "brand-new session": a hard cut, badge
   "new session". "who said it": the answer zoomed; the who/when/why line framed.
4. **1:04-1:32, scene2.tape.** Anchors _Two_, _generated_, _server_, _generated file_, _before_.
   Card "2 · Brought back where it belongs"; the rule in one line; the server/app.ts request passes,
   green badge "no rule shown"; the generated/version.ts request; the refusal zoomed, rule and why
   in a red frame.
5. **1:32-1:58, scene3.tape.** Anchors _Three_, _redesign_, _merge_, _ended_. Card "3 · Rules that
   end on their own"; the rule zoomed; `git merge redesign`; the new session's answer with the
   ended-rule line framed (use the exact words the plugin prints).
6. **1:58-2:22, scene6.tape.** Anchors _Four_, _strike_, _block_, _refused_, _you_. Card "4 ·
   Broken twice, then blocked"; a counter **strike 1**, **strike 2**, then **BLOCKED** in red; the
   refusal zoomed; `/say-once:unblock … the generator is down today`.
7. **2:22-2:40, short list over the terminal.** Anchors _learns_, _CLAUDE.md_, _enforces_,
   _secrets_. "Learns from failed commands" · "One line per decision in CLAUDE.md" · "Enforces
   rules already in your CLAUDE.md" · "Never stores secrets" (1-2 s of scene7's "not stored" if
   it fits). Below: "No network calls · No model calls".
8. **2:40-2:52, closing card** (close.txt, larger). Anchor _say-once_. The install line and
   github.com/paulo-raoni/say-once, held until the end of the silence.

Reading time: a zoomed terminal holds until its scene's narration ends, never less than 2 s after
the last word about it. No text appears on screen unless the voice is saying it at that moment.

## For the edit (the say-once session)
- Narration: one file, recorded in one go. The edit transcribes it with word timestamps, picks the
  last complete take of each block (complete = all its underlined words in order plus the block's
  last words), cuts the bad takes, and anchors each scene and element to its anchor word's time.
- Tapes: the real sessions, recorded. The edit crops, zooms, frames, adds cards and audio, and
  stretches or trims the tapes' waits to fit the voice; the voice is never sped up.
- Before showing Paulo: look at the frames. Is the zoom readable on a phone? Is the frame on the
  right line? Does the on-screen text match the speech?
- Check every sentence against what the plugin really prints and does on current main; where the
  wording is wrong, change the narration to match the screen and tell Paulo what changed.
