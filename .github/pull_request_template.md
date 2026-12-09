## Problem

<!-- What was wrong or missing, and the issue this closes. One line on what ships whole here, and what is left
for later and where that is tracked. -->

## Approach

<!-- Why this way. Name the option you considered and dropped, and why. -->

## What could go wrong

<!-- Picture this breaking for someone a week after it ships. -->

- Weak spots: <!-- what might break, and how anyone would find out -->
- Way back: <!-- how to undo it (revert or follow-up fix) -->

## What you will see

<!-- Where a reviewer can watch it work: the command and its output, the hook message, the file written.
"Nothing to see, because ..." for a change with no visible effect. -->

## Proof

<!-- Every check CI runs on this change, run on your machine first: the command and the line it printed.
"Works for me" is not proof. -->

| Check | Command | Output line |
|---|---|---|
| | | |

## Review list

<!-- Each row: what was done (with path:line), or "skipped, because ...". An empty row means not ready. -->

| Item | Done, or skipped because |
|---|---|
| Docs updated | |
| Secrets and safety | |
| Style and lint | |
| Failure behaviour (nothing silently swallowed) | |
| Network and data (stays local) | |

## Regression test

<!-- For a bug fix: the failing run on the old code (command and failing assertion, or a CI link), or why no
such test is possible. Otherwise "Not a bug fix". -->

## Test changes

<!-- Each test file added, changed (and why), or left alone. No test was loosened to get this green. -->
