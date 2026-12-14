# 0023. A capture is saved only when it is safe, settled and a rule

**Status:** Accepted, 2026-12-14, by the owner (the review of branch `fix/capture-scope-tidy`, which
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

## Alternatives considered

- Keep the capture and only skip the automatic save: the words would still be on disk in the data
  folder, and a later change could promote them.
- Rely on the scrubber alone: it missed "hunter2-Pa55word" in the review.

## Consequences

- A rule worded with a version number ("use node 20" is fine, "target es2022" is not) or a word
  such as "key" or "token" is not saved automatically; Claude is still asked to save it, so the
  only cost is the fallback.
- No new place holds a credential; `captured.json` only ever holds words that passed the screen.
