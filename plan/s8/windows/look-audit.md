# Audit: native Windows look

- README.md:23-26: old "(Git for Windows and Python 3.9+; not yet run inside Claude Code; WSL2 also works), Python 3.9+"; new "(with Git for Windows; WSL2 also works), Python 3.9+; native Windows was checked by hand in Claude Code on one machine (Verified)". Python 3.9+ now once.
- docs/verified.md OS row, Verified: added the by-hand native Windows check (Desktop app, Claude Code 2.1.336, Python 3.13, jobs 1, 2, 5, 6, secrets, python.exe through Git Bash).
- docs/verified.md OS row, Not verified: removed "A live run inside Claude Code on native Windows (...not seen)"; added jobs 3 and 4 on Windows as CI only and other Windows machines.
- docs/verified.md OS row: "not yet seen inside Claude Code" (no-Git-Bash PowerShell sentence) now "not seen"; no-Git-Bash stays not verified.
- docs/verified.md line 27: "has not been run inside Claude Code" now "was checked by hand inside Claude Code on one machine (jobs 1, 2, 5 and 6 and secrets)".
- docs/verified.md line 42: "1,486 tests in 66 modules" now "1,513 tests in 69 modules" (run_parallel output).
- docs/limits.md:233 (extra false sentence found by grep): "this has not been run inside Claude Code on Windows yet" now "this was checked by hand inside Claude Code on one Windows machine (see Verified)". Note: docs/limits.md is in docs/*.md, so in scope.
- Revision 1, docs/verified.md OS row, Verified: old "the hooks ran with `python.exe` through Git Bash"; new "the hooks ran with a real `python.exe`" (Git Bash was not observed by the owner).
