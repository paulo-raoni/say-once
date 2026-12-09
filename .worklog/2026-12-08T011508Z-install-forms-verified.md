**Their words:**
(none since the last entry; only a helper-agent report arrived)

**What I did:**
- The install-check agent reported both in-session forms working on Claude Code 2.1.339:
  - it answered the folder-trust prompt "Yes, I trust this folder" for /tmp/look-install, the only approval;
  - "Added marketplace: say-once";
  - "✓ Installed say-once. Plugin is now active." at user scope;
  - a new session lists the say-once commands, and /say-once:rules answers "This project has no active rules saved yet.";
  - an unrelated "Teach auto mode" prompt was declined.
  It uninstalled say-once and removed its marketplace, as at the start, and removed the folder and the tmux session.
- I checked myself: no say-once plugin or marketplace, no tmux server, no folder, and the trust entry still in ~/.claude.json. cc-plugin-easel@builtin is in the plugin list; the agent says it appeared during the check and is a built-in.
- Wrote the exact outputs into plan/look.md (main checkout, to go in the next plan PR), and removed the agent's scratch results file. Marking the forms verified in the README and docs/verified.md waits until #111 lands, since #111 changes the same files.

**Files changed:** plan/look.md (main checkout, uncommitted).

**Where it stands:** Not finished. Waiting for #111's CI; then the install-forms docs change.
