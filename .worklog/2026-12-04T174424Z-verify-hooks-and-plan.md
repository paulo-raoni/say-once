**Their words:**

Before we start, how I'm working on this: I also use a separate Claude session, outside this repo,
as a planning partner. It read the challenge and my notes and drafted an architecture and a slice
list. I'll bring its drafts in here when I use them, say so each time, and the decisions and edits
are mine. I want the actual planning, the critique and the choices to happen here, in this session,
so they're in the work log.

Some ideas I had before kick-off, no code: "block a rule after it keeps being broken" and "every
rule keeps a pointer to where and why it was made" come from my own working notes. They're ideas
only; nothing from earlier code goes into this repo.

What I want first, no code yet:
1. Read README.md, check and try-plugin. Then check what Claude Code 2.1.336 actually offers a
   plugin: which hook events exist (is there a PostToolUseFailure?), which can inject context and
   which can block, how a plugin's hooks find their own folder, and whether a plugin has a data
   directory. Use the docs linked in the README or `claude --help`; tell me what you verified and
   what you only read.
2. Here is the draft architecture from the planning session:
   [paste section 1 of say-once-plan-draft.md, or my edited version]
   Write your own plan for the six jobs, using or changing the draft, and say where you disagree.
3. Then have a fresh subagent that did not write the plan critique it: is each claim about Claude
   Code true, does anything get built beyond what the six jobs need, where can a secret get into
   the store, and what breaks on an empty folder or a clean macOS/Linux machine. Verdict: accept,
   accept with changes, or rework.
4. Bring me the decisions that are mine as one line each. Don't start building.

**What I did:**

- I read README.md, check and try-plugin.
- A helper agent read the hooks, plugins-reference and memory docs and summarized them for me. It said it skipped the tail of the hooks page.
- I built a throwaway probe plugin in the session scratchpad, outside the repo, and ran three headless `claude -p` sessions on haiku to check the docs. Confirmed: PostToolUseFailure exists and carries the error text. SessionStart context reaches the model. A PreToolUse deny blocks the call. `CLAUDE_PLUGIN_ROOT` and `CLAUDE_PLUGIN_DATA` are set, with the data folder at `~/.claude/plugins/data/<name>-inline`. Not seen: a path-scoped `.claude/rules` file never loaded, and InstructionsLoaded never fired.
- The draft architecture was not in the message, only its placeholder. So I wrote my own plan from the README, in the session scratchpad (plan.md). It is not in the repo.
- I started a fresh helper agent to critique the plan. It was still running when this entry was written, so there is no verdict yet.

**Files changed:** none in the repo. Scratchpad only: the probe plugin, plan.md.

**Where it stands:** not finished. Waiting for the critique. After that, the decisions go to the person. The planning draft still has to be pasted before I can compare it with my plan. Nothing is built.
