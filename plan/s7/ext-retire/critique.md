Verdict: accept with changes

Critic: a fresh context that did not write TASK.md, on Opus 5.5 (claude-opus-5-5). Read main's code
read-only, the brief's Extensions section at 56e0151, plan/slices.md and the secrets-backstop
worktree's diff against main. Nothing was run, and nothing was edited except this file.

The idea fits the brief, and most hook points exist as described. Two claims are wrong in a way
that would sink the lane: the CLI cannot see the data folder, and failure lessons are mostly
project-wide rules. The "acted on" signal also counts the wrong things in expire and enforce. Each
of these has a small fix, so the verdict is not rework.

## Findings

1. **Blocker: `say-once tidy` has no data folder, so it cannot read the usage log.**
   Evidence: `main.py:80-83` sets `data_dir` only when `hook` is true. `run_cli` calls
   `build_ctx(False)` (`main.py:211`). `state.py:6-7` says it outright: "Without a data dir (the
   CLI from Claude's Bash, tests) every call is a no-op". `tests/test_dispatcher.py:113` pins it.
   So TASK item 3 and visible result 10 (paste tidy's output) cannot work as written, and
   `main.py` belongs to secrets-backstop.
   Change: let the hook carry the list. At SessionStart (which has `ctx.data_dir`), the nudge
   lists the unused rules itself: id, text scrubbed and cut to about 80 characters, sessions since
   last use, and the `say-once forget <id> --why "never came up in N sessions"` line, with at most
   5 rules and "and K more". Drop the tidy CLI section, or keep it only behind an explicit
   fallback: a line saying "use is counted only inside a Claude Code session; not available
   here". Do not export the data path through `CLAUDE_ENV_FILE` from tidy:
   `tests/test_hooks.py:81-87` asserts the env file's exact content, and the hook tests run with
   `CLAUDE_PLUGIN_DATA` set (`tests/support.py:110`). Changing the file would mean editing a test
   outside the boundary. Change visible result 10 to the SessionStart hook's JSON output.

2. **Blocker: most failure lessons are project-wide rules, and Claude following one makes it look
   unused.**
   Evidence: `store.is_global` looks only at `scope.paths/commands/keywords`
   (`store.py:57-59`), not at `fails`. `cmd_add` saves `--fails` apart from the scope
   (`remember.py:232-233`), so a `--fails`-only lesson is global. It is therefore written into
   the CLAUDE.md block or recalled at SessionStart (`store.py:305-311`, `remember.py:378-386`).
   Claude reads it and never runs the failing command, so `failures.on_PreToolUse` never refuses
   it (`failures.py:626-637`). That is the best outcome, yet the rule would be listed as unused,
   and retiring it brings the failure back. Failure lessons are not a rule kind: they are just
   active rules with a non-empty `fails` (`failures.py:521-523`).
   Change: the candidate set is active rules where `not store_mod.is_global(r)`, the same test
   the recall and block use. A lesson qualifies only when it also has a scope. Replace gate test
   7.4 with two tests: "a `--fails`-only lesson is never listed" and "a scoped lesson that refused
   a command is not listed".

3. **Expire's "asked about its end" is not a use, and it would make every until-text rule look
   used.**
   Evidence: `expire._ask_text` runs from `on_SessionStart` in every session
   (`expire.py:912-927`). It asks about each active rule with a text condition once per session
   (`expire.py:563-583`, with the `asked` key per session). Counting that means such a rule is
   "acted on" in every session and can never be listed. `_nudges` (`expire.py:940-986`) is about
   the rule ending, not applying. Expiry already proposes `forget` on its own path.
   Change: remove `expire.py` from the boundary. Recording nothing there is the right signal.

4. **Enforce needs no hook. Instead, exclude rules that are blocks or have been struck.**
   Evidence: a strike counts only when the rule was in context, meaning `scope.was_shown` or named
   by the person (`enforce.py:379-381`, `500`). A shown rule was already recorded through
   `scope._mark_shown`. A blocked rule is lifted only by the person: `forget` of a block-mode rule
   is refused unless the person asked that turn (`enforce.py:36`, `452-464`). A tidy line telling
   Claude to run `say-once forget` on a blocked rule would then be refused. A rule that was struck
   and then obeyed is the plugin working as designed.
   Change: exclude `r["mode"] == "block"` and `r["strikes"] > 0` from the candidates, and drop
   `enforce.py` from the boundary. The boundary is then `scope.py` (one call), `failures.py` (one
   call), `tidy.py`, the new `usage.py` and `tests/test_retire.py`.

5. **Where scope and failures act: the claims are true. Add one failures point, and correct the
   "nudge names it" claim.**
   Evidence:
   - `scope._mark_shown` is at `scope.py:456-464`. It returns True only with a data folder and
     with the mark read back. It is called from `on_PreToolUse` (`scope.py:489`, before the write
     refusal at `490-495`) and from `on_UserPromptSubmit` (`scope.py:516`). One call inside it,
     when it returns True, covers "shown" and "first write refused", once per rule per session
     (`was_shown`, `scope.py:331-335`, 487).
   - The failures refusal is at `failures.py:634-637`, after the read-back check. The task's
     "or a nudge names it" is false: `_nudge` never names a lesson. When a lesson covers the
     failing signature it returns None (`failures.py:586-588`), and that is the moment the lesson
     comes up.

   Change: record at `failures.py:637`, just before the deny. Optionally also record at
   `failures.py:588` (covered failure, rule id in hand). Fix the wording to say so.

6. **SessionStart and the session id: there is a session id, but "unknown" must be skipped, and
   the log needs a timeline.**
   Evidence: hooks take `session_id` from the payload and replace anything that is not a UUID
   with "unknown" (`main.py:84-89`). SessionStart runs every module's `on_SessionStart` in
   `MODULES` order (`main.py:18`, `162-170`). `tidy.py` has no `on_SessionStart` today, so the
   lane adds one there and `usage.py` stays a library: it is not in `MODULES`, and `main.py` is
   not this lane's. "Sessions since it was saved" and "sessions since last acted on" cannot come
   from a bare session counter plus a date per rule. The log needs to know when each session
   started.
   Change: specify the schema. `{"v":1, "sessions":[[<stamp>, <sid hash 12 hex>], ...] (newest
   last, at most 300), "rules":{<id>:{"last":<stamp>, "n":<int>}}, "nudged":<stamp>,
   "nudged_ids":<hash>}`. Then:
   - sessions since saved = sessions whose stamp is at or after `said_at`;
   - sessions since last use = sessions whose stamp is after `last`;
   - `record_session` skips `sid == "unknown"` and any sid already in the list (resume and
     compact reuse an id).

   Use `ctx.now` for every stamp, so tests can set the clock. The demo needs no clock override:
   back-date the rule file's `said_at` by hand, then run 10 SessionStart hooks with fresh UUIDs.

7. **The nudge keeps firing on a person who said "keep it".**
   Evidence: nothing records a decision to keep a rule. TASK item 4 repeats the nudge every 7 days
   for as long as the rule exists. A rule for a rarely touched path, such as migrations or release
   scripts, is the honest false positive of "acted on": it matters, but rarely.
   Change: fire the nudge only when the set of unused ids differs from the set last nudged
   (`nudged_ids`, a hash). Keep the 7-day minimum. Add "a rule for rarely touched files may still
   be worth keeping" to the nudge's wording.

8. **The usage file: locking, cap order and file name.**
   Evidence: PreToolUse hooks can run in parallel. `state.py:30-43` takes an `fcntl` lock around
   each read-modify-write for this reason, and an atomic replace without a lock loses updates.
   Dropping "the oldest ids" at 64 KiB can drop the entry of a live rule, which then looks never
   used. The data folder already holds `session-*.json/.lock` (`state.py:26`) and `storewatch.json`
   (`store.py:661`), and backstop adds `backstop.json` and `backstop.key` (backstop.py:43-44 in the
   worktree).
   Change: name the file `usage.json`, and lock it the way `state._locked` does (reuse it or copy
   its pattern). When over the cap, drop entries of ids that are no longer active first, then the
   oldest sessions, then the oldest rules.

9. **No collision with secrets-backstop.**
   Evidence: `git diff main...HEAD` in the worktree touches `backstop.py`, `guard.py`, `main.py`
   (only `MODULES` gains "backstop", at line 18), `tests/test_backstop.py`,
   `tests/test_store_redteam.py` and its audit. The changed lane (findings 3 and 4) touches
   `scope.py`, `failures.py`, `tidy.py`, `usage.py` and `tests/test_retire.py`, none of which
   overlap. The data file names do not clash (finding 8). Backstop adds SessionStart work, so keep
   the lane's SessionStart cost to one file read and write. Gate 9 (merged-tree suite) covers the
   rest.

10. **Brief fit and demo: it fits; make the demo concrete.**
    Evidence: the brief lists "Retire instructions that never matter" as an extension and asks
    that each be shown in the video (`56e0151:README.md:85-92`). The thresholds (14 days, 10
    sessions) cannot occur live in a 3-minute video.
    Change: visible result 10 becomes a short terminal script in the audit that a video can
    replay:
    - add two scoped rules;
    - back-date their `said_at`;
    - run 10 `say-once hook SessionStart` calls with `CLAUDE_PLUGIN_DATA` set;
    - one PreToolUse on rule A's path;
    - an 11th SessionStart prints the nudge listing only rule B.

    Paste the hook's JSON output.

11. **Size and scope: fine after the cuts.**
    Evidence: with expire and enforce removed and the CLI section dropped or reduced to a fallback,
    the work is:
    - a library of about 150 lines;
    - two one-line calls;
    - one `on_SessionStart` in tidy;
    - about 9 tests.

    A Sonnet executor can do that in a few hours. Nothing in the task is built beyond the need
    once findings 1, 3 and 4 are applied. Keep the "per machine" note in the nudge's wording
    rather than in a tidy header.
