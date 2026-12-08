# The owner's look (Monday 7 Dec 2026)

Steps for the owner to run by hand. Each says what to do and what should be seen. Added by the
author session on the owner's word (2026-12-06): the in-session install forms are tested by the
owner, not by an agent, because they need a signed-in interactive session and no agent may reuse
the owner's sign-in.

## 1. Install from inside a session

Already verified by the author session (2026-12-06, run for real with an empty `CLAUDE_CONFIG_DIR`
and no sign-in): the shell forms, on 2.1.336 and 2.1.337, both said "Successfully installed plugin:
say-once@say-once (scope: user)" and `claude plugin list` showed it enabled:
- `claude plugin marketplace add paulo-raoni/say-once`, then `claude plugin install say-once@say-once`;
- `claude plugin install say-once --marketplace paulo-raoni/say-once`.

**Verified (2026-12-08, by an agent on the owner's normal config, with the owner's leave to trust
/tmp/look-install only; Claude Code 2.1.339):** both in-session forms work.
- Folder trust: "Quick safety check: Is this a project you created or one you trust?", answered
  "Yes, I trust this folder" (the only approval).
- `/plugin marketplace add paulo-raoni/say-once`: "Added marketplace: say-once", then plugins were
  reloaded on their own.
- `/plugin install say-once@say-once`: a scope menu (user, project, local); user chosen; "✓ Installed
  say-once. Plugin is now active." No restart note.
- `/exit`, a new session, typing `/say-once` lists `/say-once:say-once`, `:rules`, `:forget` and
  `:status`; `/say-once:rules` answered "This project has no active rules saved yet."
- An unrelated "Teach auto mode about your environment?" prompt then appeared; it was declined.
- Afterwards say-once was uninstalled and its marketplace removed, as before the check;
  /tmp/look-install and the tmux session are gone. The trusted-folder entry for /tmp/look-install
  stays in the owner's `~/.claude.json`. `cc-plugin-easel@builtin` appeared in the plugin list during
  the check; it is a Claude Code built-in, not installed by the check.

The steps as written for the owner:

1. `mkdir /tmp/look-install && cd /tmp/look-install && claude`. If say-once is already installed
   for your user, uninstall it first (`claude plugin uninstall say-once@say-once`), so the test
   starts clean.
2. In the session, type `/plugin marketplace add paulo-raoni/say-once`.
   Expect: a line saying the marketplace `say-once` was added. No error.
3. Type `/plugin install say-once@say-once`.
   Expect: a line saying `say-once@say-once` was installed, perhaps with a note to restart. No
   error.
4. Leave with `/exit`, start `claude` again in the same folder, and type `/say-once:rules`.
   Expect: the command is known (it is listed when you type `/say-once`), and it answers that
   there are no rules yet in this project.
5. The README now leads with the verified shell form
   (`claude plugin install say-once --marketplace paulo-raoni/say-once`), so nothing here sets its
   first line. If both in-session forms above worked, the README can add them as verified in a
   one-line change.
6. Clean up: `claude plugin uninstall say-once@say-once` if you do not want it kept, and
   `rm -rf /tmp/look-install`.

Report back which of steps 2-5 worked, with any error text.

## 2. Windows without Git Bash (not verified by any agent)

The hook commands are now one line that PowerShell and sh both read (`docs/adr/0018-hooks-polyglot-line.md`).
Tests ran it in real PowerShell 5.1 and 7, never inside Claude Code on Windows. Only this step
shows it in the real product. `CLAUDE_CODE_GIT_BASH_PATH` pointing nowhere is not an honest test
(Claude Code may fall back to its own search or stop with a settings error instead of taking the
no-Git-Bash path). Use one of these two ways to have no Git Bash:
- a Windows user account or a virtual machine where Git for Windows was never installed; or
- on your own machine, close every terminal, rename the Git for Windows folder (for example
  `C:\Program Files\Git` to `C:\Program Files\Git-off`), open a new terminal, and check that
  `git` and `bash` are no longer found. Undo the rename when you are done.

0. This check needs the merged version of this change. If say-once was installed before, run
   `claude plugin marketplace update` first.
1. In that setup, make an empty folder, install say-once there (`claude plugin install say-once
   --marketplace paulo-raoni/say-once`), start `claude` in it, and ask for any tool call (for
   example "list the files here").
   Expect: the tool call runs. A notice like "Git Bash wasn't found, so a ... hook ran in
   PowerShell. Commands written for bash can fail there." is fine (it is Claude Code's own).
   Must not appear: "blocking because Git Bash wasn't found". Say-once itself is off here: no rules
   are recalled.
2. Put Git Bash back (undo the rename, or use the account that has it), open a new terminal, start
   `claude` in the same folder, and run `/say-once:rules`.
   Expect only this: tool calls are not blocked, and say-once reports itself off or fails quietly.
   Native Windows is not supported yet (it needs `fcntl`), so say-once working as on Linux is not
   expected here.
3. Clean up: undo the rename if you made one, and `claude plugin uninstall say-once@say-once` if
   you do not want it kept.

Report back what you saw in step 1 and step 2, with any error text.
