# S7 lane "readme": replace the challenge brief with the plugin's README

Read this file first; it is the only source of truth for this lane. If it disagrees with the repo's
CLAUDE.md, name the conflict in your audit, skip that part and report it as blocked.

## Setup

- **Branch:** `docs/readme`, in worktree `.worktrees/readme`, made from main. This file is copied to
  the worktree root as `TASK.md`.
- **Audit:** `plan/s7/readme/audit.md`, committed with the work. It records the model you ran on.
- **Scratch:** never use `git stash`. Keep scratch files in
  `/tmp/claude-1000/s/822785692779/scratchpad/readme-exec/`.
- **Parallel lanes:** `blind-b` (`expire.py`, `failures.py`) and `secrets-backstop` (a new
  `backstop.py`, `guard.py`, `state.py`, `main.py`) are still in flight. Describe main as it is now.
  The backstop gets one sentence marked as coming, which the person who lands it will update.
- **Sources:** the upstream challenge brief is the current `README.md`. Read it for what the README
  must hold. Its "Submission checklist" and "Rules reminder" are what a judge checks.

## Boundary

- Rewrite `README.md` only. Nothing else, except the audit.
- Do not change any code.

## What the README must hold

It is judged twice: by a person reading it before they run the plugin, and by a later "judge's read"
that checks whether every claim matches the code. Every sentence must be true of main. Check each
claim against the code and its tests, and list in the audit the file:line that backs each claim.

1. **Title and one paragraph:** what say-once does, in the person's words: you say something once,
   and Claude keeps it, with who, when and why, brings it back where it belongs, ends it when its
   condition is met, learns from failures, keeps CLAUDE.md short, and blocks a rule that keeps
   being broken.
2. **Install,** in one step: `/plugin install say-once --marketplace paulo-raoni/say-once`. Check the
   exact syntax against the brief's submission checklist and `.claude-plugin/marketplace.json`.
   - The requirements: Python 3.9 or later on PATH, macOS or Linux, and git, which is optional
     (say what works without it).
   - How to try it: `./try-plugin <folder>`.
3. **The six jobs, one short section each.** Each section says:
   - what the person says or does;
   - what the plugin does, naming the hook event;
   - what the person sees.

   Use the real commands (`say-once add`, `forget`, `why`, `strike`, `block`, `unblock`, `tidy`,
   `list` and the rest in the CLI registry) and the slash commands in `solution/commands/`. One
   example each. No marketing words.
4. **What it writes, and where.** A table:
   - `.say-once/rules/<id>.json`, one rule per file, meant to be committed. List the fields.
     Nothing else may live in `.say-once/`: the plugin deletes anything else, including a person's
     own notes, and unlinks symlinks.
   - The managed block in CLAUDE.md between the markers. Claude applies it with Edit when told;
     the plugin never writes CLAUDE.md itself.
   - The plugin data folder (`~/.claude/plugins/data/say-once-inline/<hash>/`, or as Claude Code
     sets `CLAUDE_PLUGIN_DATA`), per project: session state, strikes, failure counts, and
     fingerprints. Check the real path in `main.py`.
   - Nothing else. Say whether anything is written outside these, and check it.
5. **Secrets.** In five or six lines, how secrets are kept out:
   - one guarded write path;
   - the scrubber with `.env` values and known shapes;
   - the guard refusing writes to CLAUDE.md and `.say-once/`;
   - the store watcher deleting anything that is not a scrubbed rule.

   Name the known limits honestly, in one line each, from `plan/hardening.md`. Do not claim it is
   perfect.
6. **Network.** It makes no network calls. Check this: `grep` for urllib, http, socket and
   subprocess calls to curl or wget. `urllib.parse` is used only for encoding, so say so.
7. **Commands reference.** A compact table of every CLI command and slash command, one line each,
   taken from the code.
8. **How it is built.** A short paragraph:
   - hooks, then one dispatcher, then modules in order (name them from `main.MODULES`);
   - plain Python standard library;
   - tests (`python3 -B -m unittest discover -s tests`) and the live e2e (`SAY_ONCE_E2E=1`);
   - the `plan/` folder holds the design, the critiques and the audits.

   Keep it to 6 lines.
9. **No AI attribution line,** and no emoji.

Keep the whole README under about 200 lines, in plain English, short sentences, and second person.

## Gates

1. `./check` passes README (no longer "still the challenge brief"), and its secret scan PASS.
2. Every command or flag the README names exists. Prove it in the audit with
   `solution/bin/say-once --help` output and a grep for each.
3. Every install, try and test command in the README was run once. Say where, and what it printed.
   For `/plugin install`, check the syntax against the docs and say you could not run it from
   inside a session.
4. The audit lists claim → evidence (file:line), and any claim you dropped because it was not true.

## Finish

- One commit, `docs(readme): describe what say-once does, how to install it and what it writes
  where`. No attribution or trailer line.
- Push nothing.
- Clean tree, and `TASK.md` untouched.

---

## Revision 1: from the critique (`plan/s7/readme/critique.md`, verdict "accept with changes")

Where this revision and the text above disagree, this revision wins. Read the critique: each finding
has the file:line evidence.

1. **Data folder (finding 1).**
   - Hooks keep state in `$CLAUDE_PLUGIN_DATA`, one subfolder per project named by a hash of its
     path. A marketplace install puts it under `~/.claude/plugins/data/<plugin id>/`; only
     `try-plugin` and `--plugin-dir` use `say-once-inline`.
   - The CLI keeps no state there.
   - Describe it by kind of content, not as a file list: per-session state and the store watcher's
     fingerprints. Say that session files are not pruned yet.
2. **Strike counts live in each rule file (finding 3).**
3. **The guard (finding 2).** It refuses every write into `.say-once/` except through `say-once`
   itself. It refuses a write to CLAUDE.md or other instruction files only when the write would put
   a secret there.
4. **Command descriptions (finding 4).**
   - Take each command's description from its own `--help` and the code.
   - `block` prints the CLAUDE.md block, and `why` sets a rule's reason. A rule becomes a block on
     its second strike.
   - Include `supersede`, and use the `/say-once:` slash forms.
5. **What else it writes or reads (finding 5).**
   - At SessionStart it adds a line to Claude Code's session environment file. Say what, and why.
   - It reads `.env` files and keeps their values in memory only, to keep them out.
   - "Nothing else" must be literally true.
6. **Add an Uninstall section (finding 6).** It covers `claude plugin uninstall say-once`, which
   removes the data folder unless `--keep-data` is passed. In a project, delete `.say-once/` and the
   lines between the say-once markers in CLAUDE.md.
7. **No "coming" sentence about the backstop (finding 7).** Describe main only. The lane that lands
   later adds its own line.
8. **Wording that is about to change (finding 8).**
   - Describe expiry and failure learning by behaviour.
   - Quote no refusal or nudge text.
   - Use `--until-branch` and `--until-date` examples, not "after <command>".
9. **The skill and the hook events (finding 9).**
   - Name the skill (`SKILL.md`): it is how a spoken sentence becomes a rule.
   - List the six hook events, and say which run on every tool call.
10. **Without Python or git (finding 10).**
    - Without Python 3.9+, hooks and CLI calls do nothing and exit 0. Say so plainly; do not claim
      an error message.
    - Without git, say what still works.
11. **Gate 3, replaced (finding 11).** Run:
    - the unit suite;
    - the six e2e files, which skip without `SAY_ONCE_E2E=1`;
    - one haiku smoke: `./try-plugin <throwaway folder under /tmp> -p "say hi" --model haiku`, then
      remove that folder, its transcript folder and its data folder;
    - `claude plugin install --help` for the install syntax.
12. **Order (finding 12):**
    1. title and paragraph;
    2. Install;
    3. Network: none;
    4. What it writes, and where;
    5. the six jobs, about 8 lines each;
    6. Secrets;
    7. Commands;
    8. Uninstall;
    9. How it is built.

    Cap: 200 lines.
13. **Pointers (finding 13).**
    - Rule fields, statuses and end-condition kinds are at `store.py:26-32`.
    - `.say-once/` is meant to be committed, by owner decision in `plan/slices.md`.
    - A symlinked `.say-once` loses the link, not what it points to.

---

## Revision 2: fix round from the judge's read (`plan/s7/judges-read.md`, verdict "rework")

Read that file from the main checkout, `/home/raoni/projects/say-once/plan/s7/judges-read.md`.
Where this revision and the text above disagree, this revision wins.

1. **Fix every finding in section A, 1 to 12, exactly as the read proposes.**
   - A2: remove the sentence "every line the plugin prints goes through the scrubber". A code lane
     will make it true later, and that lane will put it back.
   - A6: say what the guard refuses for Bash: a command that writes an instruction file is refused
     when it expands a variable or reads the environment, or when it holds a secret shape.
   - A10: the repo is public; the planner checked it with `gh repo view`. Keep the shell form as the
     verified one, and give the in-session form as the brief gives it.
2. **Add the omissions A14 to A25 that a person needs.**
   - In "What it writes": your git user.name, the session id and the quote go into files you
     commit; when hooks rewrite rule files; what the watcher deletes; and the data folder's lock
     files and fingerprints.
   - In the jobs:
     - the stale-path proposal at SessionStart;
     - "until X is merged" in rule text;
     - that recall shows project-wide rules at SessionStart and scoped rules where they apply.
   - In Secrets: `NAME=value` and prose, and the limit that a harmless-looking short `.env` value
     under an ordinary name is let through.
   - A one-line note that `_NETWORK` in `failures.py` classifies error text and makes no call.
3. **Add a "Try it in five minutes" section (section C)**, right after Install. Cover:
   - check that it is on (`/say-once:rules`);
   - whether to restart after install: check this in the Claude Code docs or `claude plugin --help`,
     and if you cannot verify it, say "start a new session";
   - one sentence to say, and what you will see;
   - the Bash permission prompt on the first save;
   - that most output goes to Claude, not to you;
   - how to see a block, two strikes;
   - that `./try-plugin` needs a clone of this repo.
4. **Cap: 230 lines.** Cut words, not facts.
5. **Audit.** Make sure `plan/s7/readme/audit.md` is committed on the branch; the judge's read could
   not find it. Add a `## Fix round` section with claim → file:line for every changed sentence.
6. **Section B is not this lane's.** It goes to a later code lane.

Gates: as in revision 1, plus re-running `--help` for every command named. One amended or new
commit, `docs(readme): …`, with no attribution or trailer line.

---

## Revision 3: the follow-up lane `readme-2` (recorded in `plan/slices.md`)

The README did not land after its fix round, because the judge's re-check found three wording
errors. This revision is a new, small lane on the same branch. Main has moved to `480ac07`. It
landed secrets-backstop (PR #16) and the ext-retire extension (PR #17). **Rebase `docs/readme` onto
main first**; the branch is yours alone and unpushed. Where this revision and the text above
disagree, this revision wins.

1. **The judge's re-check, findings F1 to F4** (`plan/s7/judges-read.md`, "## Fix-round check",
   main checkout):
   - **F1:** in step 4, "if the rule is project-wide, accept the CLAUDE.md change; a scoped rule
     stays out of CLAUDE.md";
   - **F2:** in step 5, "say-once shows Claude the rule (or refuses the first write once), and
     Claude usually declines";
   - **F3:** "values under secret-looking JSON and YAML keys";
   - **F4:** add that a Bash command that only names CLAUDE.md, and holds a secret shape, is refused
     too.
2. **The re-check's readability notes:**
   - wrap the long lines;
   - replace the reviewer-style notes (README:17-18 and the "(not verified: …)") with "Start a new
     session after installing.";
   - describe the store watcher once, not twice.
3. **The backstop** (now on main: `solution/lib/say_once/backstop.py`). In "Secrets", add 3 or 4
   lines:
   - what it checks, and when;
   - that it names file and line, never the value;
   - that it stops Claude at most once per session, for a strong hit;
   - that the plugin still never writes CLAUDE.md.

   Add `backstop` to the module list, and its data files (a stamp cache, a baseline of hashes and a
   random key) to "What it writes". Check every claim against the code.
4. **The ext-retire extension** (now on main: `usage.py` and `tidy.on_SessionStart`):
   - in job 5, add 2 or 3 lines on the "never came up" nudge;
   - add `usage.json` to the data folder's contents.
5. **A short "Extensions" section** before "Uninstall". It lists the brief's extensions that are
   built, one line each, stating only what is true:
   - "Retire instructions that never matter": the nudge above;
   - "Turn a command that keeps failing into an instruction": failure lessons, saved from what the
     tools report, not only from what the person types. Check that this is true, and how.
   - "Back an instruction with a check": a rule that keeps being broken becomes a hook check that
     refuses the action. Say plainly that it is a hook check, not a test or a lint rule.
6. **Cap: 250 lines.**
7. **Audit:** add a `## Follow-up (readme-2)` section with claim → file:line for each new or changed
   sentence.

Gates: `./check` with no FAIL; `--help` for every command named; the unit suite. One new commit,
`docs(readme): …`, with no attribution or trailer line. Push nothing.

---

## Revision 4: readme-2's fix round, from the judge's follow-up check

The check is in `plan/s7/judges-read.md`, "## Follow-up check (readme-2)", in the main checkout.
Where this revision and the text above disagree, this revision wins.

1. **G1, required.** README:139-141 is false on main: the save-time hint reads only "once …" and
   "after …" clauses. Replace it with the wording proposed in the check, and verify it against
   `expire.py`.
2. **G3 to G6, only if they fit within the line limit.** Replace words, do not add lines.
   - **G3:** `backstop.json` also stores each scanned file's path.
   - **G4:** the backstop reads `CLAUDE.local.md` above the project as well. For files outside the
     project, it tells Claude not to edit them and to tell you instead.
   - **G5:** in the retire nudge, "10 sessions" counts sessions since the rule was saved, and the
     nudge waits until the set of unused rules changes.
   - **G6:** the lost blank line at README:67-68, and wrapping lines 180 and 194.
3. Add a line to the audit's `## Follow-up (readme-2)` with claim → file:line for each change.

Gates: `./check` with no FAIL. One new commit, `docs(readme): …`, with no attribution or trailer
line. Push nothing.
