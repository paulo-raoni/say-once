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

## Landing review
Reviewer model: Opus 5.5 (fresh context, did not write the lane).

Verdict: **fix** (one added sentence; the rest is true and lands as written).

Checked in a scratch project (fake and real git), plugin data in a scratch folder, never ~/.claude:
| Claim | Result |
|---|---|
| `--path "<32-hex>/**"` stored as `[secret]` | true: scope and check glob read `[secret]**` (the `/` is lost too) |
| dashed UUID folder stored as `[secret]` | true |
| not shown | true: a Read in the hash folder gets no context; the same rule on `plain/**` is shown |
| not enforced | true: `say-once check` finds `eval(` in `plain/` but not in the hash folder |
| never marked stale | true: with real git, removing both anchored folders on main marks the `plain/a.py` rule stale and leaves the `[secret]/a.py` rule active (expire.py skips anchors holding `[`) |
| `build-output-folder-2024-final-v2` redacted | true: stored as `[secret]**`, so the same silent no-match hits a name a user would not call random-looking |
| no contradiction with other README lines | none found (Secrets section, stale lines 187, 557-575, 668) |
| `./check` | green ("All good") |

Exact wording to use (the owner's sentence kept; one sentence added before the last):

- A rule about a path with a long random-looking folder name (a content hash or UUID, 24 or more
  characters, such as `3f2504e04f8911d39a0c0305e82c3301` or a dashed UUID) is saved with that folder
  as `[secret]` and never matches: the rule is not shown, not enforced and never marked stale. A long
  name that mixes words and digits, such as `build-output-folder-2024-final-v2`, can be caught too.
  The same redaction hides such a folder, a macOS temp folder for one, in any path say-once shows.

Revision 1: added the sentence about long names that mix words and digits (the false positive above) to the README limit. ./check green.
