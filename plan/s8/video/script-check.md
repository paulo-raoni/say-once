# Script v2 fact-check: against the 1080p recording and the plugin on main

Checked against `say-once-demo-1080p.mp4` (1920x1080, 2:50.8): each time below is a frame extracted with
ffmpeg and looked at. Times are in the full 1080p video; a clip's time is that minus the scene start in
`narration.md` plus 1 s (the frozen hold). Plugin facts cite files on `main`. The script's scene numbers
(1-8) are not the recording's job numbers: script "Two" is job 2, "Three" is job 3, "Four" is job 6.

## Table

| Sentence or element | Shown at | True of plugin | Verdict | Proposed text |
|---|---|---|---|---|
| "Every Claude Code session starts from zero." | not shown; framing over a dimmed terminal | Claude Code itself loads CLAUDE.md at every start, and the next line ("Or it keeps the rule") admits it; "from zero" overstates | change | "_Every_ Claude Code session starts fresh." On screen: "Every session starts fresh." |
| "You tell it something once, and next week, a new session makes the same mistake." | not shown: framing | the before/after in docs/how-it-works.md:14-20 says a new session "can" repeat it | ok (framing) | - |
| Card "Session 1: you correct it → Session 2: same mistake" | not in the recording: a framing card, not footage | same as above; it is the without-plugin case, which the recording never ran | ok, as a card | keep; do not present it as a recorded result |
| "Or it keeps the rule, but nobody remembers who decided it, or why." | not shown: framing | - | ok (framing) | - |
| "say-once is a Claude Code plugin." | title/close cards | README.md:1-3 | ok | - |
| "It saves a decision with who said it, when, and why," | 00:16-00:19 (CLAUDE.md line "(why: The lockfile is shared.; Ana Souza, 2026-12-07)") | rule fields `why`, `said_by_name`, `said_at`: solution/lib/say_once/store.py:27 | ok | - |
| "and brings it back exactly where it applies." | 00:30-00:47 (job 2) | README.md:41; but README.md:62 (Limits): a rule on a wide folder comes up on unrelated edits, so "exactly" overstates | change | "and brings it back / where it applies." |
| Scene 2 card: "say a decision once, and Claude keeps it"; badges who · when · why | card | README.md:9-10 | ok | - |
| "One. Remember who, when and why." + card | card; caption of job 1 at 00:07-00:30 | docs/how-it-works.md:55 | ok | - |
| "I say it the way I'd say it to a colleague: from now on we use pnpm, because the lockfile is shared." | 00:07-00:13 typed; full prompt at 00:16: "From now on we use pnpm, not npm, because the lockfile is shared. Save it for the whole project, in CLAUDE.md too." | UserPromptSubmit spots it, Claude runs `say-once add`: how-it-works.md:58-59 | ok (zoom only on the first sentence; the second is an instruction, not colleague talk) | - |
| "It's saved as a file in the project, and one line in CLAUDE.md." | CLAUDE.md line: 00:16 (create prompt) and 00:19 ("Wrote 5 lines to CLAUDE.md", then "The rule (id r20261207-99278a) is also stored in .say-once/"). The rule file itself is never opened in job 1 | README.md:52 (`.say-once/rules/<id>.json`), README.md:54 (Claude proposes the CLAUDE.md change, you accept) | ok | - |
| Element "file": 3 s on `.say-once/rules/<id>.json` with who, when, why framed | the only frame with a rule file's contents is 01:49.5-01:57 (job 5, clip 5-keep-short.mp4 at about 25.3-32 s): `grep ... .say-once/rules/*.json | head -24`, and it is the same pnpm rule, id r20261207-99278a. It shows `said_at`, `said_by_name: "Ana Souza"`, `source.quote` (with "because the lockfile is shared"), but **no `why` field** (`head -24` cuts it; `why` sorts after `until`), and it shows `"status": "superseded"` (it is shown after the yarn change) | store.py:27 has the `why` field | change (element) | Use 01:49.5-01:57 cropped to the lines `"id"` through `"quote"` (hide `status`, `superseded_by`); frame `said_by_name` (who), `said_at` (when) and `quote` (why, in the person's words). Then the CLAUDE.md line from 00:19, where who, when and why are all in one line. Or skip the JSON and hold 00:19: the id and ".say-once/" line, then the CLAUDE.md line |
| "Now, a brand-new session, with no memory of the last one." / hard cut, badge "new session" | /exit and a new session: 00:20-00:21 (empty prompt, "What did we agree ab...") | SessionStart brings project-wide rules: how-it-works.md:60 | ok | - |
| "I ask what we agreed, and it answers with the rule, who said it, when, and the reason." | 00:26: "You agreed to use pnpm, not npm ... The reason given was that the lockfile is shared. Ana Souza recorded the rule on 2026-12-07." | how-it-works.md:66-67 | ok | - |
| "Two. Brought back where it belongs." + card | caption of job 2, 00:30-00:47 | how-it-works.md:77 | ok | - |
| "This rule is scoped to one folder: never edit generated files." / element "the rule in one line" | the rule is saved off screen (caption: "rule saved earlier, off screen"); its text is on screen only inside Claude's answer at 00:40.5 ("never edit anything in generated/, because npm run gen builds it") and its scope `generated/**` at 02:01 and 02:12 | `--path 'generated/**'`: how-it-works.md:79 | ok | the "rule in one line" is a card or the zoom of 00:40.5; it is not a separate screen |
| "Working in the server, the rule stays out of the way." / server/app.ts passes, badge "no rule shown" | 00:34: `Update(server/app.ts)`, Added 4 lines, no rule mentioned | README.md:41 | ok | - |
| "But the moment Claude tries to edit a generated file, say-once steps in with the rule and the reason, before the edit happens." | 00:38-00:47: prompt "Set VERSION in generated/version.ts to 1.1.0." then "Read 1 file, listed 2 directories" and Claude's answer "I haven't changed generated/version.ts. This project has a saved rule from you (2026-12-07): never edit anything in generated/, because npm run gen builds it ..." with three options. **No edit was attempted and no hook refusal is on screen**: the rule joined Claude's context when it read the file, and Claude declined on its own | how-it-works.md:80-81: on a read in scope the rule joins Claude's context; a refusal happens only if the first move is a write | change | "But the moment Claude opens a _generated file_, / say-once brings back the rule and the reason, / _before_ any edit happens." |
| Element "the generated/version.ts request" | 00:38-00:40, file name `generated/version.ts` | - | ok (real file name is generated/version.ts) | - |
| Element "the refusal zoomed, rule and why in a red frame" | 00:40.5-00:47: it is Claude's answer, not a refusal | as above | change (element) | "Claude's answer zoomed (00:40.5), the line 'saved rule from you (2026-12-07): never edit anything in generated/, because npm run gen builds it' framed". Not red, not called a refusal: the only real refusal is scene "Four" |
| "Three. Rules that end on their own." + card | caption of job 3, 00:46.9-01:09.4 | how-it-works.md:95-104 | ok | - |
| "Until the redesign branch is merged, keep the old layout." / the rule zoomed | typed 00:47-00:51; saved at 00:52: "r20261207-5eba51: keep the old layout until the redesign branch is merged. say-once will retire this rule on its own once that branch is merged." | `--until-branch`: how-it-works.md:97-102 | ok | - |
| "I merge the branch." / `git merge redesign` | 00:54-00:59.8: `git merge --no-edit redesign`, Fast-forward | a fast-forward ends it: how-it-works.md:101-102 | ok | on screen the command is `git merge --no-edit redesign` |
| "In the next session, the rule has ended by itself." | 01:05: "No. The old-layout rule (...) has ended, because the redesign branch has been merged into main." | SessionStart marks it `expired`: how-it-works.md:103-104, solution/lib/say_once/expire.py:616-630 | ok | - |
| Element "ended-rule line framed (use the exact words the plugin prints)" | the plugin's own line, `say-once: rule ended: <text> (<reason>)` (expire.py:612), goes to Claude's context and is **not on screen**; what is on screen is Claude's words at 01:05 | - | change (element) | frame Claude's sentence at 01:05: "The old-layout rule (...) has ended, because the redesign branch has been merged into main." Do not present it as the plugin's own print |
| "No stale instructions left behind." | not shown; the same answer at 01:05 goes on about another rule that "refers to CLAUDE.md, and that file no longer exists", which reads as the opposite | an ended rule "stops coming back" (how-it-works.md:104); its CLAUDE.md line goes only when Claude applies the block change (how-it-works.md:122) | change | "It stops coming back." (and crop the second paragraph of 01:05 out) |
| "Four. A rule that keeps being broken gets blocked." / card "4 · Broken twice, then blocked" | caption of job 6, 01:57.1-02:25.2 | how-it-works.md:157-165 | ok | - |
| "One strike. Two strikes. And now it's a block:" / counter strike 1, strike 2, BLOCKED | 02:01-02:08: `say-once strike r20261207-82f293 --path 'generated/**'` → "strike 1 of 2"; again → "strike 2 of 2. Rule r20261207-82f293 is now a block: a call that breaks it is refused, every time." **The strikes are typed by hand in the shell** (the 1080p caption says so; the clips drop the caption band) | `say-once strike`: how-it-works.md:162, 172-173 | change | "I log one _strike_. / Two strikes. / And now it's a _block_:" and keep a small on-screen note "strikes typed by hand", since the clip has no caption band |
| "every matching change is refused." / the refusal zoomed | 02:12-02:17 (still refusal.png at 02:14.1): `Write(generated/build-info.ts)` → "say-once: blocked by rule r20261207-82f293 ... it blocks `generated/**`. Only the person can lift this". The same box also holds a first line "This is a reminder, not a block" | how-it-works.md:163; the strike output at 02:05 says "refused, every time" | ok | frame the "blocked by rule" line, not the "reminder, not a block" line above it |
| "Claude can't lift it on its own." | 02:14: "Only the person can lift this"; 02:05: "Only the person can lift it" | how-it-works.md:163-165; commands/unblock.md:4 `disable-model-invocation: true` | ok | - |
| "Only you can, and you say why." / `/say-once:unblock … the generator is down today` | 02:18 (still unblock-in-transcript.png): `/say-once:unblock r20261207-82f293 the generator is down today`, then the write goes through and "with your reason ('the generator is down today') recorded" | the reason is optional: solution/commands/unblock.md:3 (`[the reason]`) and :16 ("Leave --why out if they gave no reason") | change | "Only _you_ can, / and you can say why." |
| "It also learns from commands that fail," / "Learns from failed commands" | job 4, 01:09.4-01:25.2: the note saved, then at 01:20 the hook refuses `npm run lint` once with the saved reason; Claude then reruns it because it was asked to, and it fails | how-it-works.md:126-136 | ok | if footage of job 4 is used, do not cut it to look like a permanent refusal |
| "keeps CLAUDE.md short when a decision changes," | job 5, 01:25.2-01:57.1: yarn replaces pnpm, `cat CLAUDE.md` one line at 01:40 | how-it-works.md:139-154 | ok | - |
| Card "One line per decision in CLAUDE.md" | - | scoped rules stay out of CLAUDE.md (how-it-works.md:69, 146), so not every decision has a line | change (element) | "A changed decision replaces its CLAUDE.md line" |
| "enforces the rules you already wrote there," / "Enforces rules already in your CLAUDE.md" | **not shown anywhere in the recording**: no tape writes a hand line into CLAUDE.md (docs/video/tapes/scene1-7.tape); the generated/ rule in jobs 2 and 6 is a saved rule ("saved rule from you"), not a written one | true, but only for lines that forbid a backticked command or path after "never", "don't", "avoid", or say "use X, not Y": how-it-works.md:70-75, README.md:47-48. "the rules" overstates | change | "_enforces_ simple rules you already wrote there," and card "Enforces simple rules already in your CLAUDE.md". Open point for Paulo: this extension has no footage |
| "and refuses to store secrets." / "Never stores secrets" | job 7, 02:25.2-02:43.8: at 02:30 Claude declines ("I won't save it to the project's say-once rules"); the Stop hook at 02:30 actually asks Claude to save a decision ("nothing was saved: save it now"); 02:40 grep → "not stored" | the plugin does not refuse: it redacts secrets to `[secret]` before anything is stored (docs/secrets.md:5-12); the refusing in the video is Claude's | change | "and never stores _secrets_." Card "Never stores secrets" stays. If scene 7 footage is used, use 02:40 ("not stored"), not the 02:30 Stop hook box |
| "No network calls. No model calls." / "No network calls · No model calls" | card | docs/storage.md:79-85 (no network module; only local read-only `git` runs), README.md:56; the only `subprocess` is solution/lib/say_once/gitrun.py:46; the only urllib import is `urllib.parse` (secrets.py:15) | ok | - |
| "say-once. Say it once." / close card, install line, github.com/paulo-raoni/say-once | 02:43.8-02:50.8 | install line README.md:20 | ok | - |

## Script v3: text to read

```
_Every_ Claude Code session starts fresh. /
You tell it something once, /
and next week, / a new session makes the _same mistake_. /
Or it keeps the rule, / but nobody remembers _who_ decided it, / or _why_. //

[slower] _say-once_ is a Claude Code plugin. /
It saves a decision with _who said it_, / _when_, / and _why_, /
and brings it back / where it applies. //

_One_. / Remember who, when and why. /
I say it the way I'd say it to a colleague: /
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

All anchor words are kept. Length: 372 words in the block against 377 in v2 (counted with `wc -w`), so about the same time.

Scene list changes that go with it (on screen, not read):
- Scene 1: "Every session starts fresh."
- Scene 3 "file": the JSON at 01:49.5-01:57, cropped to `id` through `quote` (no `superseded` line), framing who, when and the quote; or the 00:19 frame. The JSON has no `why` line on screen.
- Scene 4: Claude's answer at 00:40.5 framed as Claude's answer, not a red "refusal".
- Scene 5: frame Claude's sentence at 01:05; the plugin's own "rule ended" line is not on screen.
- Scene 6: small note "strikes typed by hand"; frame the "blocked by rule" line at 02:14.
- Scene 7: "A changed decision replaces its CLAUDE.md line"; "Enforces simple rules already in your CLAUDE.md".

## What changed and why

1. "starts from zero" → "starts fresh": Claude Code already loads CLAUDE.md, and the script's own next line says so.
2. "brings it back exactly where it applies" → drop "exactly": the README's limits say a wide-folder rule comes up on unrelated edits.
3. Two: "tries to edit ... steps in ... before the edit happens" → "opens ... brings back the rule ... before any edit happens": in the recording Claude only read the file, the rule joined its context, and Claude declined; no edit was tried and no hook refused. The "refusal zoomed" element becomes Claude's answer.
4. Three: "No stale instructions left behind" → "It stops coming back": that is what the plugin does, and the answer on screen goes on to talk about another stale rule.
5. Four: "One strike" → "I log one strike", with a "typed by hand" note: the strikes were typed by hand in the shell, and the clips drop the caption that said so.
6. Four: "and you say why" → "and you can say why": the unblock reason is optional.
7. Seven: "enforces the rules you already wrote there" → "enforces simple rules ...": only lines that forbid a backticked command or path, or say "use X, not Y", are enforced. This is also the one claim with no footage in the recording; whether to add a shot is Paulo's call.
8. Seven: "refuses to store secrets" → "never stores secrets": the plugin redacts secrets, it does not refuse; in the video it is Claude that declines, and the Stop hook even asked it to save.
9. On-screen only: "One line per decision in CLAUDE.md" → "A changed decision replaces its CLAUDE.md line" (scoped rules have no line); the scene 3 file shot is re-sourced to 01:49.5 (no `why` line visible); scene 5's ended line is Claude's words, not the plugin's print.

## v2 audio kept, fixed on screen (owner, 2026-12-08)

The owner recorded v2 before v3 existed and keeps that recording
(`~/say-once-demo/voice/narration-edited.wav`). Two audio cuts are made: the word "exactly", and
the sentence "No stale instructions left behind.". The rest of this check is carried on screen,
not in the voice:
- the opening card says "Every session starts fresh.";
- Two: Claude's answer is framed as Claude's answer, never as a red refusal. The voice says
  "Claude stops, with the rule and the reason, before the edit happens", which the take shows;
- Three: Claude's "has ended" sentence, with the second paragraph of the 01:05 answer cropped out;
- Four: the note "strikes typed by hand", and the frame on the "blocked by rule" line;
- Seven: the cards "A changed decision replaces its CLAUDE.md line", "Enforces simple rules
  already in your CLAUDE.md" and "Never stores secrets", over the 02:40 "not stored" frame, never
  the Stop-hook box;
- the scene 3 file shot: the 01:49.5 rule JSON, with its status lines hidden.
Still said in the voice and not fixed on screen: "starts from zero", "One strike", "and you say
why", "refuses to store secrets".
