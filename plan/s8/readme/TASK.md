# S8 lane "readme": the hand-in README (S8 item 6 plus the usability pass)

Read this file first. It is the only source of truth for this lane. If it disagrees with the repo's
CLAUDE.md, name the conflict in your audit, skip that part and report it as blocked.

Planner: Opus 5.5 (claude-opus-5-5), on main (read `git log -1` at start).

## Source (the owner's words, recorded)

- `plan/slices.md`:
  - S8 item 6 ("The README");
  - "Three additions" (Why Python, the six-jobs table, verified / not verified, the ADR link);
  - "Usability pass", items 1, 3 and 4 (install line, first-use approval, a readable top with
    Troubleshooting), plus the hook timings;
  - "Owner answers (~06:30 UTC)" and "(~07:15 UTC)" (the auto-mode, unblock, `add --supersedes`
    and tidy limits).
- `plan/status.md`, "Install, verified".
- `plan/look.md`, which names the README's one-line install form for the owner's Monday look.
- Every sentence is checked against the code by a fresh agent, which is the reviewer of this lane.

## Setup

- **Branch and worktree:** branch `docs/s8-readme`, worktree `.worktrees/readme`, from current
  main. This file is copied to the worktree root.
- **Audit:** `plan/s8/readme/audit.md`, committed. Record the model.
- **Scratch:** `/tmp/claude-1000/s/210135349012/scratchpad/readme-exec/`. Never use `git stash`.
- **Owns:**
  - `README.md`;
  - a new `LICENSE`;
  - `docs/adr/*.md`, only to refresh notes that the code has outdated;
  - a new `docs/img/.gitkeep`, if the GIF spot needs a folder.

  No code and no tests.
- Other lanes may land code while this lane runs. Before you finish, merge main in (never rebase),
  then re-check every sentence that names a behaviour those lanes touched.

## What the README must hold

Keep what is true in today's README. Restructure it; do not drop facts. Everything moved goes to
Troubleshooting or to a later section.

1. **The top.**
   - A short pitch: one or two sentences on what say-once does for a person.
   - Honest badges: Claude Code plugin, Python 3.9+, no network, MIT. Use static shields.io badges
     with no tracking query; none may claim CI or coverage that does not exist.
   - Install as one line, followed by "Needs macOS or Linux and Python 3.9 or later."
2. **Install.**
   - Lead with what was verified, and say which form was verified on which version: the shell
     forms on 2.1.336 and 2.1.337, without sign-in (from status.md).
   - Say the in-session `/plugin` forms are not verified yet.
   - The one-line form must be one of the verified shell forms. Link to Troubleshooting.
3. **Try it in five minutes.**
   - Today's walk-through, plus the first-use approval note: in Manual permission mode, Claude Code
     asks the person once to approve the skill's say-once call. Saving, listing and checking rules
     run without further prompts, because the skill pre-approves them. Forget, supersede and
     unblock always ask.
   - Check every word of this against `solution/skills/say-once/SKILL.md` `allowed-tools`,
     `solution/commands/*.md` and `plan/s8/permission-check.md`.
   - Step 1 uses `/say-once:rules` today. The status command does not exist yet, so do not mention
     it.
4. **A before/after:** one short example of a session without and with the plugin. Take it from
   the blind gradings' evidence (`plan/s7/blind-grading.md`, `plan/s8/blind-grading-2.md`), and
   keep it true.
5. **A Mermaid diagram of a rule's life:**
   - said, then saved (who, when, why);
   - brought back where it applies;
   - a strike when it is broken, and a block after two;
   - its end: a condition, stale, retired or superseded.

   Every arrow must exist in the code.
6. **One marked spot for the GIF:** an HTML comment plus a visible placeholder line,
   "Demo GIF: the block moment (to be added)", where the block-moment GIF goes.
7. **The six jobs as a table,** one example sentence each. Keep the per-job sections that follow.
8. **"Why Python":** short and true (stdlib only, no install step, 3.9+). Read
   `docs/adr/0002-python-stdlib-runtime.md`.
9. **Hook timings:** the before and after numbers from `plan/s8/perf/audit.md`, with the machine and
   the repo they were measured on, and the 200 ms target.
10. **Verified / not verified:**
    - Claude Code versions;
    - the models (Sonnet and Opus live e2e runs, and both blind gradings, with their scores from
      status.md);
    - the Python versions (3.9 via `tests/run-py39`, plus the system Python);
    - Linux (WSL2) verified;
    - macOS not run;
    - native Windows not supported.
11. **Known limits:** gather them from `plan/hardening.md`, from the S8 rows onward and the
    earlier rows still open, and from the audits of PRs #43 to #57 ("known limits" sections).
    Include at least:
    - auto mode and unblock (the hook needs the rule id and the word "unblock" in the person's
      message);
    - `add --supersedes` retires a rule without a prompt;
    - the shell-trickery limits;
    - the git-config limit;
    - `cat < /dev/tcp`;
    - the tidy wording limits (PR #49 audit);
    - the flag-rule limits (PR #55);
    - the secret limits (PRs #54 and #57);
    - the read-only list (which commands are trusted).

    Write each limit as one plain line. Do not list a limit that a landed PR has since fixed.
12. **Troubleshooting,** near the end:
    - the fcntl, PATH, Homebrew and Command Line Tools details;
    - the behaviour when Python is missing;
    - the git notes.

    Moved from the top, nothing removed.
13. **"Design decisions":** a link to `docs/adr/` and its index.
14. **LICENSE:** the MIT license text, copyright "2026 paulo-raoni".

## ADR notes

Read each ADR in `docs/adr/`. Where the code has since changed what an ADR states as current fact,
add a dated "Update (2026-12-06)" line under Consequences. Examples: the read-only list, the shared
helpers, refuse-once now ignoring `/dev/null`, written rules with flags. Never change a Decision.
List every update in the audit.

## Gates

- `./check` all PASS, and `claude plugin validate solution` passes.
- Every command shown in the README runs, or is clearly marked as an example. Run each `say-once`
  CLI example against a scratch project and record the output in the audit.
- Every link resolves: relative paths exist, and the ADR index lists every ADR.
- The Mermaid block renders: validate it with `npx -y @mermaid-js/mermaid-cli` if it is available
  offline. Otherwise say so, and keep the syntax to flowchart basics.
- Commits use Conventional Commits, with no attribution lines. Leave a clean tree.

---

## Revision 1 (author, after `plan/s8/readme/critique.md`; this section wins over anything above it)

Read the critique in full at `/home/raoni/projects/say-once/plan/s8/readme/critique.md` (main
checkout, read-only). Every finding's "Change wanted" applies. In particular:

- **The first-use approval note (finding 1).** Write it from the live evidence the critique cites,
  not from item 3 above, which was wrong:
  - a rule is saved with no prompt;
  - say exactly when a prompt does appear, and when it does not: typed `/say-once:forget` and
    `/say-once:unblock`, `add --supersedes`, and auto mode.
- **Landed features (finding 2).** Describe every feature on main that the README lacks, using the
  critique's list.
- **Pending decisions (finding 3).** None of these may be described as behaviour:
  - the status command;
  - letting the first `npm test` through;
  - the nested-secret fix (the leak of `config: DB_PASSWORD=...` and URL query tokens is a known
    limit until it lands);
  - the grading-2 features (the git-tag end, ImportError learning, renamed-file rules, credit for
    another person, wider CLAUDE.md contradictions, the repeated stale-line question);
  - the splitter refactor.

  The grading-2 gaps that are live today go in the known limits, in plain words. The three owner
  defaults already built go there too, as the critique says.
- **Timings.** State that SessionStart is still above 200 ms (about 270 ms), that the machine's
  noise is large, and that the numbers predate the later refactors.
- **The claim table and the grep gates.** Build both as the critique asks. The audit holds a table
  that ties each behaviour sentence to code, a test or a plan record. The reviewer checks it line by
  line.

---

## Revision 2: the fix round (author, after the landing review in the audit; this section wins)

Fix every finding from 1 to 13 of the landing review, using the truth the reviewer gives for each:
- a branch rule also ends when the branch is deleted, so fix the diagram, the limit and job 3;
- the tidy misses go the other way round;
- use the recorded secret examples;
- reword the untracked-file limit;
- the ImportError limit is narrower;
- only some redirects skip the scan;
- strikes happen once per turn, so the example spans two turns;
- the watcher does tell Claude;
- "off" is context for Claude, not a message to the person;
- the person asks Claude to run `strike`;
- add the four missing limits;
- the no-git losses are wider;
- the data-folder list is incomplete.

Re-check each changed sentence against the code yourself and update the claim table. Then run the
gates again and commit. Finding 14 stays as it is: the author looks at GitHub's render after the
push. This is the one fix round.
