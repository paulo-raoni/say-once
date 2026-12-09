# Install check redone without the owner's sign-in

**Their words:** [pasted: the owner's instructions, drafted by their planning session and agreed by them, about 20 lines. The owner declined the install agent's copy of their sign-in file. Never copy or reuse their tokens. Test only the shell form, with an isolated config and no credentials. Leave the in-session /plugin forms for their Monday look in plan/look.md. Kill the soinstall tmux session, delete the scratch folder, and confirm no copy of .credentials.json is left. Check whether the repo is public and report it without changing it. Answer the permission question from the docs and the plugin schema.]

**What I did:**
- I stopped the install agent, killed the `soinstall` tmux session and deleted its scratch folder. A search of /, /tmp, /home, /root and /var/tmp found only the original ~/.claude/.credentials.json.
- I checked the repo through `gh` and an anonymous request to its page: it is public.
- I ran the shell install forms myself, each with an empty CLAUDE_CONFIG_DIR and no credentials, on 2.1.336 and on 2.1.337 (the CLI updated itself). Both forms installed: the two-step one, and the README's `--marketplace` one. `claude plugin list` showed say-once enabled each time. I deleted those configs afterwards.
- I wrote plan/look.md with the in-session forms as a step for the owner.
- I started an Opus helper agent to answer the permission question from the docs and `claude plugin validate`, with no sign-in.

**Files changed:** plan/look.md (new, uncommitted on the main checkout).

**Where it stands:** not finished. I'm waiting for the permission check and the hook speed fix critique.
