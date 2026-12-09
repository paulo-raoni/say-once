# said-by fix round done; re-review started

**Their words:** none since the last entry.

**What I did:** The Sonnet executor reported that a `--said-by` name with any non-printable character is now refused, with nothing saved. Its test covers newline, CR, ESC, tab and BEL, and failed first. All gates pass, including py39 and validate, with the suite at about 47 s. I asked the same Opus reviewer to re-review it, adding the unicode line and paragraph separators and zero-width characters.

**Files changed:** none by me.

**Where it stands:** not finished. The said-by re-review, the secret re-review and the learn-import review are running.
