# auto-anchor built; landing review started

**Their words:** none since the last entry.

**What I did:** The Sonnet executor told me auto-anchor is built:
- `add` without `--anchor` anchors up to 3 regular files named in the text, kept inside the project by a realpath check;
- rules with a check get none, so a rename never turns enforcement off;
- 9 tests, a mutation that matched a prediction written first, and green gates (suite 49.2 s).

After 30 renames, SessionStart showed 31 stale lines (30 rules plus one extra), in 0.21 s, with no cap in expire. It asked the owner to confirm that a no-check rule naming a file now goes stale on a rename. That is what grading finding 7 and the owner's "renamed-file rules" ask for, so I treat it as covered and will mention it. I started a fresh Opus reviewer.

**Files changed:** none by me.

**Where it stands:** not finished. Running: the auto-anchor review and the readme-3 review. CI is held, waiting for the owner.
