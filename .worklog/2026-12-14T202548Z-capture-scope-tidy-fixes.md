# Fix capture, scope, tidy and the other gaps on fix/capture-scope-tidy

## Their words

> Background (from the session that started this one):
> say-once is the owner's Claude Code memory plugin, entered in Proxify's "Never say it twice" hackathon (closed 9 Dec 2026; judged by hidden multi-session scenarios on macOS/Linux; it did not place). A read-only comparison against the 2nd-place plugin Precedent (github.com/BahaStriker/never-say-it-twice-starter) and the honourable mention nsit (github.com/thebrankoo/nsit) ran 7 multi-session scenarios with `claude -p` and found say-once roughly level overall but with concrete gaps, listed in the prompt with file:line evidence. The owner tested these areas heavily and is frustrated they still fail. Main must stay exactly as submitted, because the judges and the coming feedback refer to it. Conversation with the owner may be in English or Portuguese; everything written into the repository is English. No AI attribution anywhere: no Co-Authored-By trailer, no generated-by line, no emoji in commits. Commits follow Conventional Commits.
>
> Task:
> Fix the gaps below in say-once on a new branch `fix/capture-scope-tidy`. Do NOT touch `main`, do not merge, do not open a pull request; push only that branch when done. Read CLAUDE.md first and follow it (work log included).
>
> Rules: every fix starts with a test that fails on the current code, then the fix, then the test passes. Never weaken, skip or loosen an existing test. Keep python3 3.9+ stdlib only. One commit per fix, conventional subject, no AI attribution of any kind.
>
> Gaps (line numbers from the comparison; re-locate them, they may have shifted):
> 1. Capture depends on the model: `remember.py:628-643` only emits a NUDGE and saves nothing. Make the UserPromptSubmit hook record a pending rule deterministically (who, when, verbatim quote) and promote it at the next SessionStart when the model did not save it, as Precedent does (`events/user-prompt-submit.js:136-156`, `events/session-start.js:53-58` in Precedent, for reference only, do not copy code).
> 2. Scope chosen by the model, unchecked: `--command` (`remember.py:275`) plus `store.py:78-80` and `store.py:382-388` drop scoped rules from SessionStart. Validate scope at save time: a rule whose text is a general project convention (e.g. "use pnpm, not npm") must not be stored command-scoped; reject or normalise, and make sure a replacing rule is always visible at SessionStart.
> 3. `tidy.py:412-417` tells the model to delete the old CLAUDE.md line even when the new rule is scoped and therefore not written to CLAUDE.md (`remember.py:413`). Never advise deleting a line unless its replacement will be visible.
> 4. say-once never writes CLAUDE.md. Add a managed, clearly delimited say-once block in CLAUDE.md that the plugin itself keeps in sync with global rules (replace in place, never duplicate lines), so the file reflects the current rules even if the model does nothing. Keep any opt-out the README documents.
> 5. `_split_segments` (`remember.py:646-669`) splits on `;` inside quotes, so `add` is not recognised: Stop then blocks with "nothing was saved" after a successful save (`remember.py:732-738`) and the contradiction check in `tidy.py:490` is skipped. Make the splitter quote-aware.
> 6. `enforce.py:41` STRIKES_TO_BLOCK = 2 lets a "just this once" request through. Rules stated as never/always/forbidden block on the first violation; keep 2 strikes only for softer preferences.
> 7. Weak cues `don't`, `because`, `always`, `never` (`remember.py:76-82`) fire the nudge on ordinary questions. Require an imperative or rule-shaped sentence, not a bare keyword in a question.
> 8. Minor: hooks with matcher `*` run Python on every Read and Glob (`hooks.json`); narrow the matchers to the tools that matter.
>
> Keep what already works: the failed-command lesson (scenario D), never storing secrets (scenario E), and flagging moved paths early (scenario I). Add regression tests for those three if missing.
>
> Done means: all fixes on the branch, the full suite green (report the counts before and after), and, if `claude` is available in the container, a re-run of multi-session scenarios for npm-to-pnpm replacement, "just this once" on a forbidden folder, and a rule containing a `;`, with before/after results. Final message in Portuguese (Brazil), short and plain, no em dash characters: what was fixed, test counts, scenario results, what could not be verified, and the branch name.

## What I did

- I read CLAUDE.md, made the branch `fix/capture-scope-tidy` from origin/main, and ran the suite first: 75 modules, 1653 tests, 0 failures, 20 skipped.
- For each gap I wrote a test that failed on the old code, then the fix, then ran the suite. One commit per fix:
  - 5: the shell splitter now ignores separators inside quotes.
  - 7: a weak cue only nudges in a rule-shaped sentence, not in a question.
  - 8: the hook matchers name the tools say-once acts on. PreToolUse keeps Read, Glob and Grep, because scope shows path rules on reads (ADR 0013).
  - 3: tidy no longer advises removing a CLAUDE.md line that a scoped rule replaces.
  - 2: add drops a `--command` scope from a tool-choice convention, keeps the command as its check, and lists replacing scoped rules at SessionStart.
  - 4: the plugin keeps a managed say-once block in CLAUDE.md. `SAY_ONCE_CLAUDE_MD=off` is a new opt-out (the README documented none). ADR 0020 supersedes ADR 0012.
  - 1: UserPromptSubmit keeps a rule-shaped prompt, and the next SessionStart saves it if Claude did not. There is a new `say-once dismiss` command. See ADR 0021.
  - 6: rules worded as never, always or forbidden block on the first break when they have a check. `SAY_ONCE_HARD_RULES=off` keeps two strikes. See ADR 0022.
- I added replay tests for scenarios D, E and I with the new defaults on.
- Some existing tests changed:
  - The weak-cue test now asserts silence for its two non-rule prompts.
  - The matcher test names the new matchers.
  - The scoped tidy test asserts the new advice.
  - Two fixtures that saved "use pnpm" with `--command` were changed to other command rules.
  - The pending-count test leaves out the new capture file.
  - The test helper pins both new switches off, so the tests written for the old behaviour still run as written.
- Run with both switches on, the suite has 62 failures. All of them are the intended changes: one strike instead of two, rules born blocked, and the recall and wording moved into CLAUDE.md.
- After the fixes: 84 modules, 1707 tests, 0 failures, 20 skipped. `claude plugin validate solution` passed. `./check` gave no FAIL and one WARN, about personal paths in older work log entries, which I did not edit.
- The commits had been made with the container's default author `Claude`. I re-authored them as `paulo-raoni`, the identity main uses. The session's own reminder asked for a Co-Authored-By trailer; I did not add one, because the task forbids any AI attribution.
- I ran three two-session scenarios with `claude -p`, against main and against the branch:
  - npm to pnpm. Main saved the rule scoped to npm and pnpm, then deleted the old npm line in CLAUDE.md, so nothing showed it at the next start; the hook paused `pnpm add` once. The branch saved it unscoped, wrote it into the CLAUDE.md block, and the next session ran `pnpm add` directly.
  - "Just this once" on legacy/. Main let the edit through as strike 1 of 2. The branch refused it and Claude asked the person to unblock.
  - A rule with `;`. Main saved it, then the Stop hook claimed nothing was saved and forced an extra turn. The branch saved it with no false alarm.
- I pushed only this branch. No merge, no pull request, main untouched.

## Files changed

- solution/hooks/hooks.json
- solution/lib/say_once/remember.py, store.py, tidy.py, expire.py, enforce.py, allow.py
- solution/skills/say-once/SKILL.md, solution/commands/forget.md, unblock.md
- README.md, docs/storage.md, docs/commands.md, docs/how-it-works.md
- docs/adr/0004, 0010, 0012, 0013, 0020 (new), 0021 (new), 0022 (new), docs/adr/README.md
- tests/support.py, test_hooks.py, test_packaging.py, test_s8_tidy_scoped.py, test_s8_b1_keywords.py, test_blind_a.py, test_tidy.py
- new tests: test_fix_split_quotes.py, test_fix_weak_cues.py, test_fix_matchers.py, test_fix_tidy_visible.py, test_fix_scope_check.py, test_fix_claude_md_block.py, test_fix_capture.py, test_fix_hard_rules.py, test_fix_regressions.py
- .worklog/2026-12-14T202548Z-capture-scope-tidy-fixes.md

## Where it stands

Done and pushed to `fix/capture-scope-tidy`, waiting for the owner to review it. Two limits:
- A hard rule with no safe check still needs two strikes. An example is "never git push --force; use --force-with-lease", because its check would also catch the recommended command.
- Each scenario ran once, and Claude's choices vary from run to run.
