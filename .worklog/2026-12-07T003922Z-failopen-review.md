# failopen built; review started

**Their words:** none since the last entry.

**What I did:** The Sonnet executor told me what it built:
- the polyglot line on all six hooks, with the description pointing to ADR 0018 (onFailure deferred there);
- tests in tests/test_s8_failopen.py (13 failing first on the old hooks.json);
- Windows PowerShell 5.1 passing through WSL interop, and pwsh 7 by hand;
- a mutation (dropping `#>`) that matched its prediction with 37 failures;
- the look.md step 2 for the owner.

It reported that the live s1 and s4 tests passed on Sonnet (the s4 live refusal was not exercised). The suite took 57.9 s while other lanes were running, which is tight against 60 s. It did not run real Git Bash. I started a fresh Opus reviewer to run Git Bash, attack the POSIX pass-through and re-time the suite.

**Files changed:** none by me.

**Where it stands:** not finished. Running: the failopen and 8b reviews and the redact-middle executor. Waiting for the owner on redaction (b).
