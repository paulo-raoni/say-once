# Audit: README short

README: 172 lines / 1,609 words before; see Revision 2 below for the final count. Merge of origin/main: already up to
date (88ae0c0). Test count measured fresh: 1,353 tests, 60 modules, 2 skipped (was 1,339).

## Facts: old README line, new home

| Fact (old line) | Home now |
|---|---|
| Title, 5 badges, pitch (1-11) | README 1-11 |
| Hero GIF, caption (13-15) | README; caption now "real sessions" (the task's and #109's wording) |
| One-line install (17-19, 31) | README Install |
| Needs macOS or Linux, Python 3.9+, new session (21) | README Install |
| Verified evidence: 2.1.336/2.1.337, empty CLAUDE_CONFIG_DIR, no sign-in, "Successfully installed", `claude plugin list` (27-29) | docs/verified.md "Install forms" (new) |
| Two-step form (32-33) | docs/verified.md "Install forms" |
| Unverified `/plugin` forms (35-38) | docs/verified.md "Install forms"; limits.md Troubleshooting link repointed there |
| Windows paragraph (40-44) | already in docs/verified.md table (Operating system row); README says "on Windows, use WSL2" |
| Tests on both OS in CI, live on WSL2 (46) | already docs/verified.md table |
| Python 3.9+ details link (47-48) | docs/limits.md Troubleshooting "Needs" (existing) |
| `./try-plugin` (50-51) | docs/design.md "How it is built" (new sentence) |
| Step 1: status shows Python, folder, counts (55-56) | README Try it 1; "Hooks ran this session" in docs/commands.md status row |
| "If it never runs, see Troubleshooting" (56-57) | README Troubleshooting heading; limits.md "`/say-once:rules` never runs" |
| Permissions pointer (57-58) | README Try it 1 and More |
| pnpm sentence, `say-once add` through Bash (59-60) | README Try it 2 |
| Rule file path and example id; accept CLAUDE.md change; scoped rule stays out (61-63) | README What it writes (path); how-it-works.md section 1 (new) |
| `/say-once:rules` and image (63-65) | README Try it 3 |
| Block walkthrough, strike forms, unblock (67-72) | docs/how-it-works.md section 6 "To see it" (new) |
| Most output goes to Claude (74-75) | docs/how-it-works.md intro (new) |
| Six jobs table (77-88) | README, unchanged |
| A rule's life, 5 steps (90-99) | docs/how-it-works.md#a-rules-life diagram plus line under it (existing); README links it |
| CLAUDE.md lines enforced too, "backticked command or path" (102-103) | README line under the table |
| Rule files committed (107) | README What it writes |
| Hooks state in data folder; `rulepaths.json` (108-109) | README (data folder); docs/storage.md table (existing) |
| `.say-once/written/` holds id, mode, strikes (109-110) | docs/storage.md table (existing) |
| Two lines to `CLAUDE_ENV_FILE` (110-111) | docs/storage.md table (existing) |
| Never writes CLAUDE.md; Edit or Write (111-112) | README (never edits; Claude proposes); "Edit (or Write, if there is no CLAUDE.md yet)" added at docs/storage.md:38 |
| What it writes link (112-113) | README What it writes |
| No network, no model calls (115-116) | README; docs/storage.md#network |
| Secrets scrubbed (116) | README; docs/secrets.md |
| Shell command copying a secret refused; disguised one reported after (116-118) | docs/secrets.md (existing, backstop section); README links it |
| Troubleshooting: no Python 3.9+, off message (122-126) | README Troubleshooting (shortened); docs/limits.md Troubleshooting (existing). The exact printed line "See Troubleshooting in the README" still points at a heading that exists |
| Python found but crashes; macOS Homebrew/Apple only (125-126) | docs/limits.md Troubleshooting (existing) |
| `/say-once:rules` never runs, `claude plugin list` (127-128) | docs/limits.md (existing) |
| Unexpected refusal: first-time reminder, block stays, refusal naming no rule (129-132) | docs/limits.md Troubleshooting (three facts added) |
| All cases link (134) | README Troubleshooting |
| Verified list: shell forms, live tests on Sonnet/Opus, one failure on Sonnet (138-139) | docs/verified.md (existing) |
| Fast suite 1,339 tests, Ubuntu/macOS, Python 3.9-3.13 (139-140) | docs/verified.md Tests paragraph, now 1,353 |
| Not verified: `/plugin` forms, interactive, macOS live, Windows (140-141) | docs/verified.md (existing table and Install forms) |
| Limit: always-obeyed rule never blocks (145-146) | README Limits, "command rule" wording as docs/limits.md:33 |
| Limit: wide folder (147) | README Limits |
| Limit: guard reads text, disguised commands, `timeout` wrapper (148-149) | docs/limits.md (existing; wrapper lines untouched, #106 rewrites them). Left out of README on purpose |
| Limit: plain-word secrets (150) | docs/limits.md (existing check below) |
| Limit: hash/UUID-named folder shown as `[secret]` (151-152) | docs/limits.md:45-50 (existing) |
| Limit: hold-until other than branch/date/path/PR/tag (153-154) | README Limits |
| Limit: `.say-once/` rules only, watcher deletes (155) | docs/limits.md "The files" and docs/storage.md:31 (existing, word for word); README gives advice only |
| Limit: native Windows unsupported (156) | README Install ("use WSL2"); docs/verified.md |
| Limits link (158) | README Limits |
| More links (160-168), License (170-172) | README More, License |

## Checks

- Links and anchors: relative-link and anchor check over README.md and docs/*.md, 0 broken (docs/adr untouched).
- Render: `gh api markdown -F text=@README.md -f mode=gfm` gave HTML with 5 badges, GIF, rules image, table and all headings.
- Gates: `./check` all good; `tests/run_parallel.py` 1,353 tests, 0 failures.
- Heading "Troubleshooting" and "Install" kept (`solution/bin/say-once:49`, `tests/test_s8_status.py:181`).

## For the author and owner

- Raise with the owner: the README no longer warns that the watcher deletes other files in `.say-once/`; it says only "Keep only rules in `.say-once/`". The warning is in docs/limits.md and docs/storage.md.
- Caption: #109 (open) has the same wording; expect a trivial conflict.
- feat/win-native: its Windows text belongs in docs/verified.md (Operating system row) and docs/limits.md Troubleshooting "Needs".
- The README is 91 lines, not 70: the six-jobs table (8 lines) and badges alone are 15.
- Not verified by me: the "Claude usually declines" behaviour (moved as written, a hedged claim).

## Revision 2

- Fixed the lost fact: docs/storage.md:38 now says Edit (or Write, if there is no CLAUDE.md yet).
- docs/limits.md Troubleshooting now quotes the exact "say-once is off: Python 3.9+ not found. See Troubleshooting in the README" line.
- README secrets line now says "scrubbed before anything is stored, and from what it shows" (docs/secrets.md: scrubbed before storing, and again before most output).
- Cuts: the "each job links" line, the permissions pointer in Try it, the lines after the table (now two), More folded to one paragraph (storage and secrets links kept inline only), "on purpose" folded into the limit line.
- Clarity: data folder named (`~/.claude/plugins/data/`, as docs/storage.md:42); "strikes" and "superseded" and "backticked" removed from the README (table rows 1, 5, 6 reworded: row 1 no longer uses pnpm, row 5 says "after an npm rule ... replaced"); pnpm now appears twice.

## Revision 3

- The six-jobs table is restored byte for byte from origin/main:README.md (rows 1, 5 and 6 had been reworded in e8c9492). It now uses pnpm in rows 1 and 5 as before; the "pnpm at most twice" limit does not apply to the table.
