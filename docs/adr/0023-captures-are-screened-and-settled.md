# 0023. A capture is saved only when it is safe, settled and a rule

**Status:** Superseded 2026-12-14 by [ADR 0026](0026-hooks-remind-claude-saves.md) (auto-capture removed; the CLAUDE.md lock stays). Before that: Accepted, 2026-12-14, by the owner (the review of branch `fix/capture-scope-tidy`, which
returned REWORK). Amends [ADR 0021](0021-hooks-capture-unsaved-rules.md).

## Context

ADR 0021 let the prompt hook keep a stated rule and the next SessionStart save it. The review found
that this saved things it must not: a password the scrubber did not recognise reached the
versioned CLAUDE.md. This record lists what a capture must pass before say-once saves it on its own.

## Decision

- **Credentials (review finding 1).** The scrubber knows secret shapes, not every password. A
  capture is screened with a conservative test (`remember.may_hold_credential`): a credential word
  (password, pass, pwd, passphrase, pin, secret, token, key, credential, auth, log in, sign in,
  username, ssh, private, cookie ...) or a word that looks like a value (letters mixed with digits,
  a symbol inside a word, a long random-looking word) is a doubt. A doubted prompt is not written
  anywhere: not to `captured.json`, not to a rule, not to CLAUDE.md. The prompt hook still asks
  Claude to save the rule, and tells it say-once kept nothing because the words may hold a
  credential, so Claude asks the person and saves the rule without the value. The scrubber's own
  findings are a doubt too, as before.
- **Only after the session ended (review finding 2).** A capture is promoted by a SessionStart
  only when the session that kept it has ended: a new `SessionEnd` hook marks the session ended in
  `captured.json`, and a capture whose session never said so (a crash) is settled once it is 7
  days old, the age at which its session file is pruned. A SessionStart never promotes its own
  session's captures (a compact, a resume or a clear), and a resume marks its session live again.
- **Never twice.** A capture is dropped, not saved, when its words are inside a rule's text or
  quote (or the reverse), or when its session saved a rule after it (the PostToolUse that drops it
  may not have arrived). Each check has a test that fails when it is removed.
- **Only the rule, not the task (review finding 3).** A capture keeps only the sentences that
  carry a rule cue: a strong cue (from now on, we decided, in this project ...), always or never as
  an order, a statement of how the project works (we use, must, is read-only ...), or don't, never,
  no longer, forbidden. A plain order next to it ("Also delete the dist folder and run the build")
  is this turn's work and is left out. So is a "don't" bound to this turn ("do not save anything
  yet", "don't commit for now", "in this reply", "right now", "today"), found in a live
  `claude -p` run, unless a strong cue makes the sentence a standing rule.
- **Settled only by a new rule or a dismiss, under a lock (review finding 9).** `why`, `forget`
  or `strike` on another rule no longer drops the session's captures; `add` and `dismiss` do.
  `dismiss` lists the words it silences (read from the hook's data folder when the command can
  find it, as for `rulepaths.json`) and asks Claude to tell the person. Every change to
  `captured.json` is made under `captured.lock` in the same folder, and every CLAUDE.md write
  under a lock file in a folder only this user can use (`say-once-<uid>` in the system temp
  folder, mode 0700); flock on POSIX, msvcrt on Windows.

## Alternatives considered

- Keep the capture and only skip the automatic save: the words would still be on disk in the data
  folder, and a later change could promote them.
- Rely on the scrubber alone: it missed "hunter2-Pa55word" in the review.
- Keep every imperative sentence of a prompt with a strong cue (ADR 0021 as built): one-off tasks
  became permanent rules.
- Promote at any SessionStart (ADR 0021 as written): a second session promoted a capture while
  its own session was mid-turn and about to save a better-worded rule, and a compaction did the
  same inside the session.

## Consequences

- A rule worded with a version number ("use node 20" is fine, "target es2022" is not) or a word
  such as "key" or "token" is not saved automatically; Claude is still asked to save it, so the
  only cost is the fallback.
- No new place holds a credential; `captured.json` only ever holds words that passed the screen.
- A session that is killed without a SessionEnd keeps its captures for 7 days before another
  session saves them.
