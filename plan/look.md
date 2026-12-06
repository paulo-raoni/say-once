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

Not verified: the two in-session forms below. Run them in an empty folder:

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
5. Also try the README's current one-line form in a fresh folder, after uninstalling again:
   `/plugin install say-once --marketplace paulo-raoni/say-once`.
   Expect: either it installs as above, or an error. Note which; the README's first line is set
   from what you see.
6. Clean up: `claude plugin uninstall say-once@say-once` if you do not want it kept, and
   `rm -rf /tmp/look-install`.

Report back which of steps 2-5 worked, with any error text.
