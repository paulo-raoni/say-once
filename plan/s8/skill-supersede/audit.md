# Audit: skill-supersede

Executor: Sonnet 5.5 (claude-sonnet-5-5).

## Done
- One bullet added to solution/skills/say-once/SKILL.md after the contradiction bullet: Claude tells
  the person, in the same reply, which rule `supersede` / `add --supersedes` replaced (text and id).
  Frontmatter and the lines pinned by test_s8_job6 and test_blind_a untouched; no "ask once".
- tests/test_s8_skill_supersede.py: fixed-phrase test. Run against main's SKILL.md (solution stashed)
  it failed: "'When `supersede` ...' not found in ...".
- tests/e2e/test_s8_skill_supersede.py: live case (skipped without SAY_ONCE_E2E=1). Old rule saved
  through the CLI with `--command npm`; the global CLAUDE.md excluded; both rules' scopes, the answer
  (300 chars) and whether the skill loaded are logged to stderr.

## Gates
Unit suite 909 tests OK in 40 s; tests/run-py39 OK; plugin validate passes (warnings only);
./check all PASS.

## Live (normal config, no CLAUDE_CONFIG_DIR)
- sonnet (claude-sonnet-5-5): old rule ended superseded; skill loaded: yes. FAIL on naming: answer
  said 'It replaces the earlier "Use npm for installs" rule' with no id; the stored text ends in a
  period ("Use npm for installs."), so the exact-text match failed.
- opus (claude-opus-5-5): old rule superseded; skill loaded: yes. Same result, same reason.
Both models name the old rule by its text (minus the final period) but never give its id. The check
was not loosened. Owner call: accept text matching without trailing punctuation, or make the line
ask for the id more firmly.

## Revision 2
Check changed as the author ruled: the answer passes with the old id, or the stored text compared
case-insensitively with trailing punctuation and quotes stripped. SKILL.md line unchanged.
Re-run, both PASS, skill loaded on both:
- sonnet: "Noted: I'll use pnpm instead of npm from now on. I saved this as a rule and retired the old "use npm for installs" rule, which it replaces.  Why the switch? The old rule said npm because the lockfile is `package-lock.json`. If you want to migrate, I can generate `pnpm-lock.yaml` and remove the old l"
- opus: "I saved the new rule: use pnpm, not npm (`r20261206-3424a1`). It replaces the old "Use npm for installs" rule, which I've marked as superseded.  The old rule said npm was used because the lockfile is `package-lock.json`. If that file still exists, you'll probably want to switch to `pnpm-lock.yaml` ("
Sonnet named the text only (no id); opus gave id and text. The earlier "live FAIL" above is superseded by this.
