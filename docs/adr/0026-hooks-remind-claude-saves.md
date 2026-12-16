# 0026. The hooks remind; Claude decides what to save

**Status:** Accepted, 2026-12-14, by the owner (the second review of branch
`fix/capture-scope-tidy`). Supersedes [ADR 0023](0023-captures-are-screened-and-settled.md) and,
with it, [ADR 0021](0021-hooks-capture-unsaved-rules.md), which 0023 amended; [ADR 0004](0004-hooks-notice-claude-writes.md)
holds again as written. Amends [ADR 0024](0024-claude-md-markers-on-their-own-line.md) (code fences and
indented markers) and [ADR 0025](0025-first-break-blocks-only-a-precise-check.md) (qualified commands).

## Context

ADR 0021 let the prompt hook keep the sentences of a prompt that stated a rule, and the next
SessionStart save them if Claude had not. ADR 0023 then screened those words for credentials, waited
for the session to end and kept only rule-shaped sentences. Two review rounds later, almost every
remaining defect came from that one choice, deterministic auto-capture:

- The hook has to guess what a secret is. The second review still found passwords with no
  credential shape ("correcthorsebatterystaple", "mysql -u root -phunter", "admin:swordfish")
  reaching the versioned CLAUDE.md.
- To guess safely the screen had to be wide, and it then refused about 30% of ordinary prompts
  (login, OAuth2, node18, SSH ...), so the fallback did not run for them anyway.
- It has to guess what a rule is: task sentences with "don't" or "never" were still captured and
  promoted as permanent rules.

These are not bugs one more round fixes: a regular expression in a hook cannot tell a password from
a word, or a standing rule from this turn's work, as well as the model reading the conversation can.
On `main` the model decides what to save and is told never to store a credential; that held.

## Decision

- **No auto-capture, no promotion.** The UserPromptSubmit hook writes no prompt text to disk:
  no `captured.json`, no promotion at SessionStart, no SessionEnd hook, no credential screen (it
  existed only to guard the capture). The session file holds counters only.
- **A reminder instead.** When a prompt carries a rule cue (a strong cue, or a weak cue in a
  rule-shaped sentence), the hook tells Claude in context that the prompt may state a rule and to
  save it with `say-once add`, never with a secret value in it. The Stop backstop (ADR 0011) still
  asks once per turn when a strong cue was seen and nothing was saved, as on `main`.
- **`say-once dismiss` is removed.** It only settled captured words; with nothing captured, the
  Stop backstop's "or say in one line why it is not a rule" is the way to decline, as on `main`.
- **What the reviews confirmed stays:** conventions saved with a command scope become global, the
  tidy advice, the quote-aware `;` split, weak cues only in rule-shaped sentences, file locking of
  the CLAUDE.md write, the early exit for Read, Glob and Grep and the backstop's tree mode, the
  counters-only session file, the managed CLAUDE.md block (ADR 0020, 0024), first-strike blocks
  only for precise checks (ADR 0025) and the reaffirmation rule.
- **Fixes from the second review.**
  - *CLAUDE.md fences (amends ADR 0024).* A fence opens on a line of three or more backticks or
    tildes indented by at most three spaces, and closes only on a line of the same character, at
    least as long, with nothing after it. A fence never closed is malformed: say-once does not
    write the file (before, every SessionStart appended another block after an unclosed
    ```` ```bash ````). A marker counts only when indented by at most three spaces: four spaces is an
    indented code block. On any such doubt the file is left byte for byte and the person is told.
  - *Lifting a block by wording (amends ADR 0025).* A permission in the prompt lifts a forbidding
    rule only when it names the action the rule forbids (edit, touch, change ...), not another
    action ("You can read legacy files") and not "anything else"; and a prompt that repeats the
    rule in any clause ("Never touch legacy.") lifts nothing.
  - *Qualified commands (amends ADR 0025).* A forbidden command followed by a qualifier the check
    cannot see ("in production", "on the prod cluster", "from your shell") is not precise: it keeps
    two strikes. Up to three subcommand or flag words are carried on ("never docker compose down
    -v" checks `docker compose down -v`, not `docker compose down`); a command cut short is not
    precise.
  - *One lock file.* The CLAUDE.md lock is one `claude-md.lock` per user, reused for every project,
    so lock files no longer pile up in `say-once-<uid>/`.

## Alternatives considered

- A third round on the screen and the sentence picker: the two reviews show the false negatives
  (a password with no shape) and the false positives (ordinary prompts refused) trade off against
  each other; neither reaches zero.
- Keep the capture in the data folder but never promote it: the words would still be on disk, and a
  later change could promote them (ADR 0023 rejected this for the same reason).
- A model call to word or screen the rule: ADR 0001 rules it out, and the model in the session is
  already there to do it.

## Consequences

- A rule stated once is saved only if Claude saves it, as on `main`; the reminder and the Stop
  backstop make that likely, not certain. The gap the comparison runs found (a rule never saved)
  is narrowed, not closed.
- No file say-once writes ever holds a prompt's words, so no credential reaches one through a hook.
- The tests that only existed for auto-capture went with it; the commit that removes them names
  each one.
- A CLAUDE.md with an unclosed code fence keeps its old block until the person closes the fence;
  the session is told the rules at SessionStart in the meantime.
