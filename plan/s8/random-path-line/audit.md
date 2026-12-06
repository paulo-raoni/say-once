# Audit: random-path-line

Executor model: Sonnet 5.5.

## Change
README.md, known limits: the old "[secret]" folder-name limit is replaced by one item in the owner's
wording (saved as `[secret]`, never matches: not shown, not enforced, never marked stale).

## Claims, checked in a scratch project (`say-once add --path "<folder>/**"`, then the rule file)
| Folder form | Stored as |
|---|---|
| 32-hex hash `3f2504e04f8911d39a0c0305e82c3301` | `[secret]` (redacted) |
| dashed UUID `3f2504e0-4f89-11d3-9a0c-0305e82c3301` (36 chars, dashes count) | `[secret]` (redacted) |
| 44-char hex hash | `[secret]` (redacted) |
| 20-char hex `3f2504e04f8911d39a0c`, `0123456789abcdef0123`, 11-char | kept (under 24) |
| 32 chars, repeated pattern (low entropy) | kept |
| `build-output-folder-2024-final-v2` (33 chars, words, a digit) | `[secret]`: a false positive, not mentioned in README |

Not run: that a redacted rule is not shown or enforced (taken from the task's investigation).
Gates: `./check` green ("All good").
