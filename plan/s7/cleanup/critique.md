Verdict: accept with changes

# Critique of plan/s7/cleanup/TASK.md

Critic: a fresh context that did not write the task, running on Opus 5.5 (model id
claude-opus-5-5).

What I read: the task; main at f881197, which already includes ext-retire (PR #17, `usage.py`);
`plan/s7/judges-read.md`; the two cleanup rows of `plan/hardening.md`; and the owner decisions in
`plan/slices.md`.

What I ran: every experiment ran on a `git archive` copy of main in my scratch folder, never in the
repo.
- The suite on main: 524 tests, OK, about 18 s.
- A central output scrub patched into `main.dispatch`.
- A process-wide `.env` memo.
- `scope._applies` with a plain import.
- remember's and enforce's git calls given expire's git environment.
- tidy's `Quoter` on a long line.

I edited nothing but this file. The scratch folder was deleted afterwards.

The lane's core is right. Items 1, 3, 6, 7, 8 and 11 are worth doing and safe with the changes
below. But four sub-items of item 4, and one of item 6, cannot be done under the lane's own rule
that every test passes unchanged; each would fail a named existing test. Item 1 as written mangles
the plugin's own SessionStart instruction, and no existing test notices. Those are fixes to the
task, not a redesign, hence "accept with changes".

## Findings

### 1. Item 1, as written, corrupts the instruction sent at every SessionStart, and no test catches it

**Evidence.**
- I scrubbed every output string in `main.dispatch` with `secrets.scrub(text, load_env_values(root))`.
  All 524 tests still passed.
- But 48 SessionStart outputs changed, all in the same way. `remember.PROTOCOL`
  (remember.py:79-84) ends with "Never save a credential: save where it lives instead." The
  `_ASSIGN` rule (secrets.py:127-129) reads `credential: save` as a secret assignment, so Claude
  would be told "Never save a credential: [secret] where it lives instead." That is in every
  session.
- I scanned every module-level string constant of every module with the scrubber. `PROTOCOL` is
  the only one that changes. In the suite's outputs, nothing else changed: rule ids, `say-once ...`
  commands, globs, paths, backstop wording and deny reasons all came through intact.

**Change.**
- Under item 1, reword that sentence so it no longer looks like an assignment: "Never save a
  credential; save where it lives instead." I checked that this scrubs to itself.
- Name the rewording in the audit as part of item 1.
- Add two tests to `tests/test_cleanup.py`:
  - SessionStart's context contains `remember.PROTOCOL` verbatim;
  - every module-level `str` constant longer than 20 characters in `say_once.*` satisfies
    `scrub(s)[0] == s`.

  The second guards against the next sentence the scrubber eats.

### 2. Item 1: where the scrub goes, its order, and what it does not cover

**Evidence.**
- `main.build_output(event, answers)` (main.py:120) receives no root, so it cannot load `.env`
  values.
- `tests/test_failures.py:151-153` calls `main.build_output(event, [answer])` with two arguments,
  and the lane may not edit that test.
- `_cap` (main.py:114-117) cuts text. Scrubbing after a cut can miss a secret split by the cut.
- The plugin also prints through three CLI `_say` functions, which never pass through
  `build_output`: remember.py:162, enforce.py:537, and tidy.py:341, which delegates to remember.
  So "every line the plugin prints" stays false for the CLI even after item 1.

**Change.**
- Give `build_output` an optional `env_values=()`. `dispatch` passes `load_env_values(ctx.root)`,
  loaded only when an answer has text.
- Scrub each answer string before joining and before `_cap`.
- Keep the per-module scrubs. `test_failures` reaches failures' output through `build_output`
  with no `.env` values, so removing failures' own `.env` scrub would lose coverage that the
  tests rely on.
- Either route the CLI's printed lines through one scrubbing `_say` (merging the remember and
  enforce copies, judge B9), or tell readme-2 that the true sentence is "every line a hook
  outputs". Pick one in the task.
- The test needs the judge's symlink case with a GitHub-token-shaped `why`, built by
  concatenation as `tests/support.py` does, so that `./check` stays clean.

### 3. Item 1: loading `.env` there is affordable only together with item 5, and item 5's memo must be reset on every dispatch

**Evidence.**
- `load_env_values` (secrets.py:305) walks the whole project tree on every call.
- It is called from guard.py:107 and 371, scope.py:468, failures.py:557, 576 and 608, enforce.py:71,
  expire.py:489, remember.py:158, 258 and 309, store.py:367, 721 and 900, backstop.py:353, 407
  and 431, and tidy.py:202 and 432.
- Measured: under 2 ms on this repo, but 0.4 s on a tree of 2,885 folders (WSL). Item 1 adds one
  more walk on every event that has output.
- I memoized `load_env_values` by root for the whole process. One test then failed:
  `test_backstop.Rules.test_value_added_to_env_after_it_was_written`
  (tests/test_backstop.py:318-326). It runs `main.dispatch` several times in one process and
  edits `.env` in between.

**Change.**
- Do item 5 before item 1, in the same or an earlier commit.
- The memo is keyed by root and cleared at the start of `main.dispatch` and `main.run_cli`. A
  cache on `Ctx` also works, but callers that only have a root (store, tidy, guard) would need
  plumbing.
- Return a copy, or a tuple, so that no caller can mutate the cached list.
- State in the task that a process-wide memo with no reset is wrong, and name the test that
  proves it.

### 4. Item 2: one git helper changes behaviour unless the task says which environment it uses

**Evidence.** Today there are three call shapes:
- `remember._git` (remember.py:105-113): `git -C root`, 5 s timeout, inherited environment, output
  stripped, None when the exit code is not 0.
- `enforce._git_out` (enforce.py:310-315): 3 s timeout, raw output, None when the exit code is not 0.
- `expire._git_run` and `_git_alone` (expire.py:112-142): `cwd=root`, a timeout of
  `min(GIT_TIMEOUT, remaining)` against a 2 s shared `GIT_BUDGET` kept on `ctx._expire_cache`,
  optional stdin, `(returncode, stdout)`, and `_git_env` (expire.py:101-109).

`_git_env` does more than `GIT_OPTIONAL_LOCKS=0`. It also sets
`GIT_CEILING_DIRECTORIES=dirname(root)` and `GIT_TERMINAL_PROMPT=0`, and drops `GIT_DIR`,
`GIT_WORK_TREE` and `GIT_INDEX_FILE`.

If remember and enforce get that environment, then in a project whose root is a subfolder holding
`.say-once/` under a repository higher up:
- `rev-parse` for the `--until-branch` tip (remember.py:216) stops finding the repository;
- `enforce._untracked` always answers False.

I ran the whole suite with remember and enforce on `_git_env`. It passed, with and without
`SAY_ONCE_TEST_NO_GIT=1`, so no test pins either behaviour.

Two more points:
- Routing remember and enforce through expire's budget would ration their calls too.
- `GIT_TIMEOUT = 3.0` never takes effect, because `min(3.0, remaining)` with `remaining <= 2.0` is
  always the budget.

**Change.** Write the contract into the task:
- `git(root, args, timeout, input_text=None) -> (rc, stdout) | None`, always with `_git_env(root)`.
- Each caller keeps its own timeout value, named: `REMEMBER_GIT_TIMEOUT = 5`,
  `ENFORCE_GIT_TIMEOUT = 3`, and expire's budget logic stays in expire as a wrapper.
- Return shapes are adapted in thin wrappers, so callers do not change.
- Name the ceiling change for remember and enforce in the audit as part of item 2, with one test
  in `tests/test_cleanup.py` for the subfolder case.
- Add a comment that `GIT_TIMEOUT` is capped by the budget, or remove it. Do not change any value.

### 5. Item 3: the fix is right; state its side effect and close the second route

**Evidence.**
- Without a session baseline, `_after_tool` scans in `tree-above` mode and saves the hits above
  the project into the book (backstop.py:480-509). The book then reads `seen: True`.
- The next SessionStart takes `previous = book.known()` (backstop.py:540) and reports only hits
  not in `previous` (backstop.py:560-561). A secret written above the project during that session
  is therefore never reported, as the hardening row says.

The fix: without `bs_base`, do not walk above the project (mode `tree`, `above=False`). The
existing branch at backstop.py:385-390 keeps the stored entries above the project as they were.
It works, with two consequences the task should name:

1. **A one-time report of old secrets.** After any mid-session turn-on, the book is `seen` with no
   entries above the project. So the next SessionStart reports *every* existing hit above the
   project once, the person's own `~/.claude/CLAUDE.md` included, where today a first run
   baselines those silently. Under the owner's rule that losing a secret is worse than noise, this
   is the right trade, but it is a behaviour change. Name it in the audit and pin it with the test.
2. **The file route.** An Edit or Write straight to an instruction file above the project goes
   through mode `file` (backstop.py:486-497) and is recorded the same way. The guard refuses a
   strong secret in a file tool's new text first, so this is narrow. Still, the rule "no baseline:
   record nothing above the project" should hold for both modes.

**Change.**
- Write the rule as "without `bs_base`, neither mode records an entry above the project".
- Test both the Bash route and the Edit route, then SessionStart. Assert one report, then none at
  the following SessionStart.
- Leave the "no data folder" gap from the same hardening row out of scope, and say so.

### 6. Item 4: three of its five sub-items fail existing tests that the lane may not change

**`_who`.** There are three copies with two formats:
- remember.py:116 and failures.py:545 give "Ada";
- scope.py:435 gives "the person (Ada)", or "Claude (Ada)";
- `store.rule_line` (store.py:295-302) inlines the "Ada" form into the CLAUDE.md block.

`tests/test_enforce.py:160` asserts `"the person (Ada)"` in a deny reason built by scope. So the
task's choice, "keep the one rule files store", fails that test. The other choice changes the
CLAUDE.md block in every user's repository, a committed diff.

**Change:** drop `_who` unification from this lane, or make it one shared module with two named
functions (`who_short`, `who_long`) and no change to output.

**`_applies` through a plain import.** `tests/test_scope.py:253-264` patches
`sys.modules["say_once.expire"]` and needs the lookup to happen at call time. I replaced
`importlib.import_module` with `from say_once import expire as mod`, and
`test_scope.Hooks.test_expire_applies_hook` failed. There is no import cycle: expire imports only
secrets, state and store. The importlib call is the test's seam.

The two copies also differ on error handling:
- scope.py:316-323 treats any exception, at import or at call time, as "applies";
- failures.py:526-537 swallows only a missing module and lets a crash in `applies` propagate, so
  failures is skipped.

**Change:** one `_applies` in one place, still through `importlib`, with a comment saying why.
Name the error-handling choice in the audit; keeping scope's fail-open form is the safer one.

**The read-only command lists.**
- `scope.READ_COMMANDS` (scope.py:21-22) means "cannot write".
- `failures._READ_ONLY` (failures.py:51-53) means "its failure is an answer". It adds `command`,
  `type`, `which`, `echo`, `printf`, `test`, `sed`, `more`, `egrep` and others.

The two lists mean different things. Merging them into the union makes `command rm api/x` a read
in scope (scope.py:253-262), so a write in a rule's scope would no longer be refused.

**Change:** merge only the git lists, `GIT_READS` (scope.py:23) and `_READ_ONLY_GIT`
(failures.py:54), which are identical. Keep the two command lists, each with a comment that says
what it means.

**The atomic write.** There are five copies, not four: store.py:375-389, 477-489 and 744-762,
state.py:54-68, and backstop.py:234-247, which the task's "store and state" misses. Any shared
`atomic_write(path, text)` must keep:
- the prefix `.tmp-` and suffix `.json` (the store watcher deletes `.tmp-*.json`, store.py:656);
- `mkstemp`'s 0600 mode;
- each caller's own `makedirs` mode (0o700 for data folders, the default for `.say-once`).

It belongs in `state.py`, which imports no other say_once module, so no import cycle can form.

**`WRITE_TOOLS`.** There are three equal definitions: enforce.py:35, scope.py:20, and
`guard.FILE_TOOLS` at guard.py:9 (`TEXT_TOOLS` at guard.py:10 is the same tuple). One definition
is safe.

**`_scrubbed` and `_answer`.** The copies are at scope.py:470-481, enforce.py:74-85, failures.py:555
(`_scrubbed` only), expire.py:513-523, where `_answer(ctx, lines)` scrubs line by line and drops
empty lines, and remember.py:127 (`_scrub(text, env)`). The signatures differ: expire's form is
not the same function. Merge scope's and enforce's (identical), point failures at the same
`_scrubbed`, and leave expire's alone or make it a second named helper.

### 7. Item 6: scope's `REFUSED` is read, so it is not dead

**Evidence.**
- `"refused"` is asserted in `tests/test_scope.py:186`.
- It is reset by remember's `COMPACT_RESETS` (remember.py:96) and checked in
  `tests/test_hooks.py:69`.
- `failures.REFUSED` (failures.py:23, `"fails_refused"`) is a different, live key.

The other three dead items hold on main:
- `"learn"` in `SAVE_WORDS` (remember.py:93); no `learn` command exists (remember.py:355, the
  COMMANDS of enforce, tidy and expire);
- `FILE_TOOLS == TEXT_TOOLS` with the always-true test at guard.py:350;
- the reparse-point code: `_REPARSE_POINT` (store.py:662), `_is_link` (store.py:676-683) and the
  `rmdir` fallback in `_remove_link` (store.py:686-691). Every caller checks `_is_link` first, and
  `st_file_attributes` does not exist on POSIX.

**Change.**
- Strike `REFUSED` from item 6, or rewrite only the comment at scope.py:32-33 so that it no longer
  points at "the S4 lane".
- Name in the audit that dropping `learn` changes `is_save_command("say-once learn ...")` to
  False. That command does not exist, so the change is unreachable in practice.

### 8. Item 10: the two one-liner regexes do not mean the same thing; do not merge them

**Evidence.** The two patterns (guard.py:34-36 and 51-53) differ:

| | `_STORE_ONE_LINER` | `_ONE_LINER` |
|---|---|---|
| Path prefix such as `/usr/bin/python3` | accepted | not accepted |
| Backtick as a boundary | yes | no |
| Interpreters | no shells | adds bash, sh, zsh and dash |

A union would make both rules stricter, which is a behaviour change. Note for `plan/hardening.md`,
not this lane: `_ONE_LINER` misses `/usr/bin/python3 -c ...` naming CLAUDE.md. The backstop
catches it afterwards.

**Change:** "Do not merge them. Comment each with what it matches and one example, and note the
differences." Reading `_PROSE` by group name (secrets.py:460-473) is safe; the prose tests pin it.

### 9. Item 9 carries risk for little value

The hash cuts look the same but are stored values:
- main.py:82 names the data folder;
- failures.py:502 gives the signature key;
- expire.py:499 and backstop.py:283 give stored hashes.

A shared constant set to a wrong length would orphan every user's state. `[:10]` on `said_at` is
a date, not a magic number.

**Change:**
- One constant per meaning (`DATA_DIR_HASH_LEN`, `SIGNATURE_HASH_LEN`, ...). Never share a
  constant across meanings, and never change a value.
- Leave date slices alone.
- Put this item first in the cut order (finding 11).

### 10. Missing: what a judge reading the code would notice and the task leaves out

1. **tidy's `Quoter` cuts before it scrubs** (tidy.py:204-209), so it leaks a token prefix. With a
   hand-written CLAUDE.md line of 80 characters followed by a GitHub-shaped token, `say-once tidy`
   printed the token's prefix and 12 more characters, and stopped there. A central scrub cannot
   catch that fragment.
   **Change:** add it to item 1 as `secrets.scrub(text, env, max_len=QUOTE_LEN - 3)`, then the
   ellipsis. It is the same "every printed line" claim, and a one-line fix.
2. **The two system-field mechanisms in store.py** (judge B2): `_pop_system`/`_put_system`
   (store.py:238-272) and `Store._take_system`/`_put_back_system` (store.py:491-547), with the
   field list typed three times. It is not in the task. Add it to item 4, or list it as out of
   scope.
3. **`_say`/`_fail` duplicated** in remember.py:162-168 and enforce.py:537-543 (judge B9). It
   fits finding 2's CLI route.
4. **The name splitter repeated four times** in secrets.py:72-73, 88-90, 95-97 and 107-109 (judge
   B11). Item 11 only adds parentheses. A `_name_parts(name)` helper is a small, pure refactor,
   and it sits at the exact lines item 11 already edits.
5. **remember.py:96 hard-codes other modules' state keys** (judge B9). One comment that names their
   owners is enough.
6. **Process.** `plan/slices.md` names main.py, store.py, secrets.py, guard.py and state.py as
   shared files that are "written in slice 1 only ... or the edit is called out in their task
   file". The boundary line covers them only generically. Call them out by name.
7. **Gates.**
   - "The suite must not be slower" needs a rule, because the run-to-run noise is about 0.5 s of
     18 s: take the median of three runs, within 5 %.
   - Gate 8's "diff their outputs" needs a form: `-v` test names and results.

### 11. Size: too big for a few hours as written; rank and cut order

Twelve items and ten gates, against a feature freeze on 6 December. Ranked by value to a judge per
hour, my estimates:

| Rank | Item | Why | Estimate |
|---|---|---|---|
| 1 | 1 + 5 (with findings 1-3 and 10.1) | makes a false README claim true; a secret path | ~1.5 h |
| 2 | 3 | a secret is silently lost | ~45 min |
| 3 | 8, plan codes out of comments | the first thing a reader trips on; mechanical | ~20 min |
| 4 | 7, lying comments | | ~10 min |
| 5 | 11 + 10.4, `_name_parts` | | ~20 min |
| 6 | 6, without `REFUSED` | | ~20 min |
| 7 | 12, splitter comments | the judge's first readability point; comments only | ~30 min |
| 8 | 4, safe parts only | atomic write, `WRITE_TOOLS`, git-read list, scope and enforce `_answer`, one `_applies` with importlib | ~1 h |
| 9 | 2 | accuracy of the README's git sentence, which is already true in effect | ~45 min |
| 10 | 10, comments only, no `re.VERBOSE` rewrite | | ~30 min |
| 11 | 9 | | — |

**Never cut** ranks 1 to 6.

**Cut order, first to drop:**
1. item 9;
2. `re.VERBOSE` and regex rewrites in item 10;
3. item 4's `_scrubbed`/`_answer` and the system-field merge;
4. item 2;
5. item 4's atomic write;
6. item 12.

Drop from the lane outright, since each fails a named test: `_who` unification, `_applies` as a
plain import, the merged read-only command lists, and `REFUSED` removal.
