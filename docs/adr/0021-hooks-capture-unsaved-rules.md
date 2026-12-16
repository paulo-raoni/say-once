# 0021. A rule the person stated is captured by the hook and saved if Claude does not

**Status:** Superseded 2026-12-14 by [ADR 0026](0026-hooks-remind-claude-saves.md) (the hooks only remind). Before that: Amended 2026-12-14 by [ADR 0023](0023-captures-are-screened-and-settled.md). Before that: Accepted, 2026-12-14, by the owner (the fix task for the gaps a multi-session comparison
found after the hackathon), on branch `fix/capture-scope-tidy`. Amends [ADR 0004](0004-hooks-notice-claude-writes.md):
the hooks still never decide what a rule means, but one now saves the person's own words.

## Context

Under ADR 0004 a rule was saved only when Claude ran `say-once add`; the nudge and the Stop backstop
(ADR 0011) asked it to. In the comparison runs a decision stated once was sometimes never saved, and
the next session did not know it. Capture depended on the model.

## Decision

- On a prompt with a strong cue or a rule-shaped sentence (an order, or how the project works), the
  UserPromptSubmit hook keeps the sentences that state the rule, with the person's git name, the
  time and the session id, in `captured.json` in the per-person data folder (never in the project).
- Nothing is kept when the scrubber finds anything in those sentences: a credential is never written.
- A save in that session (`add`, `why`, `strike`, `forget`) or `say-once dismiss` drops the session's
  captures, as it already cleared the Stop backstop.
- At the next SessionStart every capture left unsaved is saved as the person's rule: their words as
  text and quote, their name, the time they said it, no reason ("not given"), no scope. A capture
  whose words are already a rule's text or quote is not saved twice. SessionStart names each new
  rule with its id and how to forget it, give its reason or scope it.

## Alternatives considered

- Keep relying on the nudge and the Stop backstop: the comparison showed it is not enough.
- Save the capture at Stop: Claude may still save a better-worded rule in the next turn after asking
  why; waiting for the next session leaves it that chance.
- A model call to word the rule: ADR 0001 rules it out.

## Consequences

- A stated rule survives even when Claude never saves it; who, when and the verbatim words are kept.
- The saved text is the person's sentence, not a rewording, and it has no scope; Claude can scope it
  later with `--supersedes`.
- A sentence that only looks like a rule is saved if Claude neither saves a rule nor dismisses it;
  SessionStart names it so it can be forgotten.
