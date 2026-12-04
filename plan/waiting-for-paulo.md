# Waiting for Paulo

One line each. Lanes are parked only where they truly need you; the rest keeps going.

- Commit hashes and long ids written in rule text are redacted as random-looking strings (S1 review finding 9). Exempting 40-hex hashes would make rules more readable but loosens the secret guard, so it is yours: keep redacting (my recommendation, nothing is blocked by it), or exempt exact 7–40 character hex hashes?
- A secret found in CLAUDE.md after the fact: should Claude be stopped from finishing **every** time until it is removed (it can loop until you interrupt; this reverses your once-per-turn Stop decision), or **once per turn** (the default being built now)?
- A plain word typed as a command's second word (e.g. `deploytool <password> push`) can end up in a saved failure lesson. Cutting unknown tools' lessons to one word would close it but breaks job 4. Accept it as a known limit (the default, nothing changes), or cut?
- Claude itself copies a secret into CLAUDE.md (e.g. you dictate `cp notes.txt CLAUDE.md`): the plugin now tells Claude at once and stops it once, and Claude tells you the line and offers to replace it; in a live run it did not remove it on its own. Keep it this way, where the plugin never writes CLAUDE.md itself and you accept the fix (my recommendation), or let the plugin replace the secret's line in CLAUDE.md itself?

