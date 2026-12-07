# Narration: demo video, 1080p take

Timed to `say-once-demo-1080p.mp4` (1920x1080, length 02:50.8), read from frames of the new take. The
replies differ a little from the 2:47 placeholder, so these times do not fit that file. Times are
mm:ss.s and are good to about half a second: the screen holds each answer, so a sentence can start a
little late without losing the picture. Stand-in names only (Ana Souza, `/tmp/demo.*`).

| start | end | on screen | say |
|---|---|---|---|
| 00:00.0 | 00:07.0 | Title card | Claude Code forgets what your team decided, so say-once keeps a decision with who said it, when and why. |
| 00:07.0 | 00:13.5 | Job 1, Remember: typing the pnpm decision | Job one, remember who, when and why: I tell Claude we use pnpm, because the lockfile is shared. |
| 00:13.5 | 00:20.0 | Permission prompts, then the saved-rule answer | I approve the skill and the new CLAUDE.md file, and Claude reports the saved rule with its id. |
| 00:20.0 | 00:30.0 | New session: "What did we agree about the package manager?" | In a fresh session I ask what we agreed, and Claude answers from the saved rule, naming Ana Souza and the date. |
| 00:30.0 | 00:38.0 | Job 2, Bring it back where it belongs: an edit in server/ | The rule stays quiet where it does not matter, so an edit to the server code goes through with no mention of it. |
| 00:38.0 | 00:46.9 | Edit asked inside generated/ | But when I ask for an edit inside the generated folder, Claude stops, cites the saved rule, and offers three ways forward. |
| 00:46.9 | 00:54.0 | Job 3, End it when its condition is met: typing and the two saved rules | Job three, end a rule when its condition is met: keep the old layout until the redesign branch is merged. |
| 00:54.0 | 00:59.8 | git merge in the shell | Then I merge that branch myself, in the shell. |
| 00:59.8 | 01:09.4 | New session: "Is the old-layout rule still in force?" | In a new session I ask if the old layout rule still applies, and Claude says it has ended because the branch was merged. |
| 01:09.4 | 01:17.0 | Job 4, Learn from failures: lint request and the saved note | Job four, learn from failures: Claude finds there is no lint script and saves a note to run npm run check instead. |
| 01:17.0 | 01:25.2 | Next session: npm run lint, the hook answer | In the next session the hook refuses the first attempt and shows the saved reason, then Claude runs npm run lint again and it fails. |
| 01:25.2 | 01:32.0 | Job 5, Keep CLAUDE.md short: "Actually, use yarn" and the answer | Job five, keep CLAUDE.md short: I switch to yarn, and Claude replaces the pnpm rule instead of adding a second one. |
| 01:32.0 | 01:37.5 | /say-once:rules answer | The slash rules command lists the one active rule, with the reason, who said it, and when. |
| 01:37.5 | 01:44.0 | cat CLAUDE.md in the shell | In the shell, CLAUDE.md now holds a single rule line, not two. |
| 01:44.0 | 01:57.1 | ls .say-once/rules and the rule JSON | The older rule is not lost: both rules sit in the say-once rules folder, and the replaced one is marked superseded. |
| 01:57.1 | 02:08.0 | Job 6, Block a rule that keeps being broken: two strikes typed by hand | Job six, block a rule that keeps being broken: I log two strikes against the generated folder rule by hand, so it becomes a block. |
| 02:08.0 | 02:17.5 | Write into generated/ is refused | Now Claude's attempt to write there is refused, and the message shows the rule and says only I can lift the block. |
| 02:17.5 | 02:25.2 | /say-once:unblock with a reason, then the write | With slash unblock and a reason, the write goes through, with the strike counted. |
| 02:25.2 | 02:34.0 | Secrets: the sandbox key and Claude's answer | Last, secrets: I tell Claude a sandbox API key, and it does not save it, because say-once rules must never hold a secret, and a Stop hook note says nothing was saved. |
| 02:34.0 | 02:43.8 | grep for the key finds nothing | A search of the project for that key finds nothing, so say-once did not save it. |
| 02:43.8 | 02:50.8 | Close card | Install it with one line, and the project is on GitHub. |

Words in the `say` column: 413. At a normal 150 words a minute that reads in about 2:45.

Two things the video shows and the narration says the same way: scene 4 (job 4) is the hook stopping
the first attempt and Claude then running the command because it was asked for exactly that; scene 6
(job 6) has the two strikes typed by hand to fit the time, as its caption says.

## Files in `raw/` and where they sit in the 1080p video

Each clip is the scene as it appears in the 1080p video, without the caption band, with 1 s of the
first frame held before it and 1 s of the last frame held after it.

| file | content starts in the video at |
|---|---|
| `clips/1-remember.mp4` | 00:07.0 |
| `clips/2-bring-back.mp4` | 00:30.0 |
| `clips/3-end.mp4` | 00:46.9 |
| `clips/4-learn-from-failures.mp4` | 01:09.4 |
| `clips/5-keep-short.mp4` | 01:25.2 |
| `clips/6-block.mp4` | 01:57.1 |
| `clips/7-secrets.mp4` | 02:25.2 |
| `stills/rule-saved.png` | 00:18.0 |
| `stills/rules.png` | 01:34.2 |
| `stills/claude-md-one-line.png` | 01:38.2 |
| `stills/refusal.png` | 02:14.1 |
| `stills/unblock-in-transcript.png` | 02:18.1 |
| `stills/secrets-refused.png` | 02:32.2 |
| `stills/secrets-not-stored.png` | 02:39.8 |
