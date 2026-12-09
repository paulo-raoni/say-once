**Their words:**

(none since the last entry)

**What I did:**

- **#85:** it gets no CI run, since the workflow ignores `.worklog/**`. I wrote its description in the template, with the ./check WARN about earlier entries explained, marked it ready and merged it (db644ca). I started chore/worklog-release from main for the entries after it.
- **#121:** I merged main into it (no rebase) and pushed it. CI went 16/16 on all three systems. I rewrote its description in the owner's template; it stays a draft.
- **Live suite:** the Sonnet agent ran it on the final main code (96b5daa, Claude Code 2.1.340). Sonnet passed 14/15; Opus passed 15/15 after one re-run. test_s3_failures is the only failure, steady on Sonnet and flaky on Opus, as before.
- **Release notes:** I drafted them for the owner from the reviewed changelog and sent them.

**Files changed:** none in the repo from me (main has #85; #121 has main merged).

**Where it stands:** waiting for the owner to approve the release notes; then the changelog date, merging #121, the tag v1.0.0, the GitHub release and the list of stale branches.
