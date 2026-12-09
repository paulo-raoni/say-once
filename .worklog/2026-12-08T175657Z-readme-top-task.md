**Their words:**

[pasted: the owner's README top polish request drafted by their planning session and approved by them, about 15 lines: center the header (logo with light/dark switch, "paulo-raoni/say-once" in place of the H1, tagline, badges on one row), keep the video, GIF and Without/With table left-aligned below it, remove or cut the "You say a decision once ..." paragraph, report the result of running the one-line install on a clean config and switch to the two-step form if it fails, check the rendered page in light and dark after merging]

**What I did:**

- I checked the install question. The one-line command was already run exactly, on an empty config with no sign-in, on Claude Code 2.1.339, earlier today: plan/s8/addendum-2/checks.md, section 1 says exit 0, marketplace added, plugin installed and enabled. That is the version installed now, and its `claude plugin install --help` still lists `--marketplace`. I did not run it again, since that needs a new config folder.
- I wrote plan/s8/readme-top/TASK.md. It keeps the H1 as the centered tagline and leaves the install lines unchanged.
- I am holding its executor until the hook-cache lane has committed, because that lane also edits README.md and two lanes at once must not write the same file.

**Files changed:** plan/s8/readme-top/TASK.md (uncommitted, main checkout).

**Where it stands:** waiting: the README lane starts after the cache lane commits. Fix 2's fourth review and CI, UTF-16 and cache are running.
