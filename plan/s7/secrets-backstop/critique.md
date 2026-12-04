Verdict: accept with changes

# Critique of the S7 lane `secrets-backstop`

Critic: a fresh context that did not write `TASK.md`, run on **Opus 5.5** (`claude-opus-5-5`).
Read: `plan/s7/secrets-backstop/TASK.md`, `plan/s7/red-team.md`, `plan/s7/secrets-critique.md`,
`plan/slices.md`, `plan/waiting-for-paulo.md`, main's `solution/` and `tests/` (read-only), and the
`fix/secrets-instructions` worktree at `ae36fa3` (read-only, clean tree), including its
`plan/s7/secrets-instr/audit.md` and `TASK.md` revision 3. Probes ran from a scratch folder against
the worktree's `secrets.py` and `guard.py`; the folder was deleted afterwards. No file other than
this one was written.

The shape is right: look at the result, not the command; baseline what was already there; block
Stop at most once. It needs changes before an executor gets it. Three of its facts are wrong:
- the function to call does not exist yet;
- the pinned module-order test is in a file outside the boundary;
- the person's real global CLAUDE.md already gives two hits.

Two design gaps would bring back the loop and the noise the earlier critique warned about: a new
hit is re-reported on every tool call, and SessionStart re-baselines after a compaction. The lane is
about a day of work as written; the cuts in finding 10 bring it to half a day.

## Findings

1. **There is no public function that judges raw text the way the guard does.** (item 3)
   - **Evidence:**
     - In the secrets-instr worktree, the two-pass judgment is inline in `on_PreToolUse`'s Bash
       branch, `guard.py:285-286`:
       - `_secret_kinds([command], ctx.root, use_entropy=False)` checks exact `.env` values, shapes,
         assignments and prose on the raw text;
       - `_secret_kinds([_IDS.sub("ID", command)], None, use_entropy=True)` checks entropy on the
         id-normalised text, with no `.env` values.
     - Both helpers are private: `_secret_kinds` at `guard.py:106` and `_IDS` at `guard.py:55`.
     - `_secret_kinds` calls `secrets.load_env_values(root)` itself, once per call. `root=None`
       gives no values. Called per file or per line, it walks the tree each time.
     - The Write path (`guard.py:265`) runs entropy on the raw text, so the "way the guard judges a
       Bash command" is the right model, not the Write path.
     - `secrets.scrub(text, env_values=(), max_len=None, use_entropy=True)` (`secrets.py:490`)
       returns kinds only, never spans.
   - **Change:**
     - Add `guard.py` to the boundary, for one extraction only:
       `def judge_text(text, env_values): -> sorted kinds`, doing exactly those two passes on
       values the caller passes in.
     - `on_PreToolUse`'s Bash branch calls it with `secrets.load_env_values(ctx.root)`.
     - The backstop calls `secrets.load_env_values(ctx.root)` once per hook, only when some file
       needs judging (finding 7), then `guard.judge_text(text, env)` per file.
     - No parallel lane owns `guard.py` (blind-a: remember, enforce, SKILL; blind-b: expire,
       failures).
     - State that the lane is cut from main after secrets-instr's revision 3 has landed. Revision 3
       changes the prose, flag and token rules this lane inherits.

2. **The module-order pin is in a file the boundary does not allow.** (Boundary)
   - **Evidence:**
     - `main.py:18` ends with `"tidy", "store"`.
     - `tests/test_store_redteam.py:414-416`, `test_the_store_module_is_last_in_the_dispatch_order`,
       asserts `MODULES[-2:] == ("tidy", "store")`. Adding `backstop` after `store` fails it.
     - `test_dispatcher.py:136` and `test_expire.py:619` pin only `MODULES[:3]` and still pass.
     - `test_hooks.py` pins no list.
   - **Change:** allow `tests/test_store_redteam.py` for that one assertion, which becomes
     `MODULES[-3:] == ("tidy", "store", "backstop")`. Drop `test_hooks.py` and `test_dispatcher.py`
     from the list, unless a merged-context expectation there really changes.

3. **"`sk-xxxx` placeholders must not count" contradicts "do not write a second scrubber".**
   (item 3, gate 8)
   - **Evidence:** probed with the worktree's two passes:
     - `export OPENAI_API_KEY=sk-` followed by 24 `x` gives `api key (sk-)`;
     - `set API_KEY=your-api-key-here in .env` gives `secret assignment`;
     - `Token: see the .env file` gives `secret in prose`;
     - `auth: token passed via header` gives `secret assignment`.
     Setup docs in CLAUDE.md hold exactly these lines. Commit hashes and UUIDs do pass after `_IDS`.
   - **Change:**
     - Split the kinds:
       - **strong:** `.env value`, the `_TOKENS` shapes and `high-entropy string`;
       - **weak:** `secret assignment`, `secret in prose` and `password-like string`.
     - Only strong hits can block Stop; weak hits get the PostToolUse context once (finding 4).
     - For the placeholder rule, keep the filter outside the scrubber. Compare the line with its
       scrubbed copy (`difflib.SequenceMatcher` on that one line) to get the replaced spans. Drop a
       hit whose span, after its prefix, is one repeated character, or holds `your`, `example`,
       `<` or `xxxx`.
     - Gate 8 lists these four lines, and revision 3's false-positive list, as no-block cases.

4. **A hit that is not removed repeats on every tool call; the Stop rule alone does not stop
   that.** (items 4 and 5)
   - **Evidence:**
     - Item 4 says PostToolUse "acts on lines not in the baseline". A new hit stays new until it is
       removed, so the context comes back after every Bash, Task or MCP call.
     - Stop blocks again on every turn: `stop_hook_active` (`remember.py:381` is the pattern) only
       limits it to one block per stop chain.
     - A false positive, a refused Edit permission, a `-p` run without Edit, or a hit in
       `~/.claude/CLAUDE.md` that the person does not want touched all keep it alive.
     - The owner decision quoted (`slices.md:16`) is the *remember* backstop's. Applying it here is
       right, but it is an analogy, not a recorded decision about secrets.
   - **Change:**
     - Keep a per-session `told` set of hit hashes through `state.py`, which already holds hashes
       per session in the data folder: lists of 500 or fewer strings of 64 or fewer characters,
       `state.py:1-8`.
     - Each hit gets one PostToolUse context and at most **one** Stop block per session, never when
       `stop_hook_active` is set.
     - Weak hits never block (finding 3).
     - With no data folder (`main.py:80-83` leaves `data_dir` None without `CLAUDE_PLUGIN_DATA`;
       `state.py` is then a no-op), the backstop gives context only and never blocks.
     - With this, no hit Claude cannot remove can lock anything.

5. **The baseline: a salted line hash is enough, but when and how it is built is not.** (items 4
   and 6)
   - **Line moves:** the hash is of content, so a moved line stays in the baseline. Good.
   - **A person editing a baseline line, Claude fixing a typo on it, or `git pull`/`checkout`
     bringing a teammate's CLAUDE.md change:** the line hash changes and it becomes a new hit.
     With finding 3's split and finding 4's `told` set, that costs one context line, and a Stop
     block only for a strong kind. Accept that; it needs no more machinery.
   - **SessionStart is not once per session.** It fires again with `source` `compact`, `clear` and
     `resume`. As written, a secret Claude wrote and did not remove is absorbed into the baseline at
     the next compaction, and from then on it is silent: the leak is laundered.
     - Change: build the baseline only when the session's state holds none. A compaction keeps the
       session id. Never absorb a hash that is in `told`.
   - **SessionStart does run before the first write:** Claude Code waits for SessionStart hooks
     before the first prompt. If the hook failed open, or there is no data folder, there is no
     baseline. The task must say what happens then: context only, no Stop block (finding 4).
   - **Item 6 contradicts item 4.**
     - A background write left after the previous session's last hook is, at the next SessionStart,
       simply "already there", so item 4 baselines it and only reports it.
     - The per-session state cannot tell it apart, because a new session has a new id.
     - Change: keep one small per-project file in the data folder (not per session) holding the hit
       hashes seen at the last Stop or PostToolUse scan. At SessionStart, a hit missing from that
       file gets the removal context once, but no block. Every other baseline hit stays silent
       (finding 6).
   - **Salt:**
     - Use a random 32-byte key in a `0600` file in the project's data folder, and HMAC-SHA256 over
       (realpath, line).
     - Store hashes only, never line text.
     - The data folder is outside the project, and a keyed hash is not the value, so the scoring rule
       holds.
     - `state.py`'s 500-item cap: past it, stop adding and say so once in the context. Never raise.

6. **Folders above the project and `~/.claude`: useful for new hits, noise for old ones.**
   (items 1 and 4)
   - **Evidence:**
     - The person's real global file (`~/.claude/CLAUDE.md`, 20 KiB, loaded in every session; no
       `CLAUDE_CONFIG_DIR` is set) gives two hits with the worktree's two passes, both
       `secret in prose`: line 156 ("searches every diff for secrets before it") and line 247
       ("to make a change pass: no removed").
     - Main gives the same. Item 4 as written would print "already there before this session" for
       those two lines at the start of **every session in every project**.
     - This repo's `plan/s7/red-team.md` gives nine such prose hits, so ordinary prose is not rare.
     - On the other side, B3's `echo … >> ../CLAU""DE.md` is a real route, and above the project
       the check costs one `stat` per folder (none exist on this machine today).
   - **Change:**
     - Scan the folders above the project and `~/.claude` (or `$CLAUDE_CONFIG_DIR`) for **new** hits
       only.
     - Never report a baseline hit outside the project. In the project, report baseline hits only
       the first time the project is seen (the per-project file of finding 5), not every session.
     - Above the project, `stat` the exact names `CLAUDE.md` and `CLAUDE.local.md`, with no
       directory listing. On Linux Claude Code loads only the exact name, and on a case-insensitive
       file system `stat` finds the other cases anyway.
     - For a new hit outside the project, the context names the file and asks Claude to remove only
       what it wrote this session.

7. **The timing budget holds for the walk, not for the reading.** (item 2, gate 9)
   - **Walk:** the secrets-instr review measured a PostToolUse that walks the 20,000-file tree twice
     (env loader) at +37 ms (audit, "Cost"). One more walk to find instruction files fits easily
     in 300 ms.
   - **Reading:** probed on this machine:
     - the two passes over 256 KiB of Markdown take 104 ms, and 129 ms line by line;
     - the caps of 50 files of 256 KiB allow about 12.8 MiB, so about 5 s per hook;
     - the person's 20 KiB global file alone costs about 6 ms on every Bash.
   - **`load_env_values` has no folder cap** (`secrets.py:305` in the worktree: 200 env files, any
     number of folders). Its skip list (`secrets.py:183`) lacks `.tox`, `dist`, `build`, `target`
     and `.worktrees`. The 5,000-folder cap on the backstop's own walk does not bound it.
   - **Per-process memoization saves little.** Every hook is a new process. On PostToolUse only
     `failures` (`failures.py:461`, cannot-run path) and `store` (`store.py:900`, after a removal)
     also load the values. Keyed on `root` alone, an in-process test that rewrites a `.env` under
     the same root reads stale values.
   - **Change:**
     - Keep a stamp cache in the data folder. Use the same `[size, mtime_ns, ino, ctime_ns]` as
       `store._stamp_of` (`store.py:765`); ctime cannot be set back with `touch`.
     - Judge only files whose stamp changed, and load the `.env` values only then. Most Bash calls
       then cost one walk and no reading.
     - Add a total read cap of 1 MiB per hook. Past it, say so once.
     - Skip the walk after tools that cannot write: `Read`, `Grep`, `Glob`, `LS`, `WebFetch`,
       `WebSearch`, `TodoWrite`. Walk after `Bash`, `Task`/`Agent`, `mcp__*` and any unknown tool.
       Read and Grep are most tool calls.
     - Keep the memo, but return a tuple and give tests a `cache_clear()`.
     - Gate 9 adds one run with 1 MiB of instruction text, under the same p95.

8. **The touched-file shortcut misses a hard link, and the scan must not miss multi-line hits.**
   (items 1 and 2)
   - **Evidence:**
     - `realpath` (item 1) does not see hard links. After `ln CLAUDE.md notes.md` (allowed: no
       secret source), a Write to `notes.md` is not an instruction file by name or by realpath, so
       the shortcut skips it. The guard skips it too.
     - Judging line by line misses the private-key block and the base64 wrapped at 76 columns,
       both closed by secrets-instr (C1).
   - **Change:**
     - In the shortcut, use `guard._is_instructions(path, ctx.root)` (worktree `guard.py:85`; it
       already handles realpath, case and `.claude/rules`). When it says no but
       `os.stat(path).st_nlink > 1`, do the full walk.
     - Judge each file whole first. Only when it has a hit, judge its lines to name them. A hit
       found only in the whole file is reported as line 1 with "spans several lines".
     - Run the file path through `secrets.scrub` before printing it, as `store._report` does
       (`store.py:875`).

9. **Gate 7's wording can fail for the wrong reason.**
   - **Evidence:** revision 3 of secrets-instr may close some bracket-glob forms in the guard. A
     gate that needs "a Bash write the guard allows" then cannot be set up.
   - **Change:**
     - Run the write in the test directly. Then send PostToolUse with that command, then Stop
       twice: once with `stop_hook_active` false, which must block; once true, which must not.
     - Add a third Stop in the same session after the line is left in place. It must not block
       (finding 4).

10. **Size and what to cut.** (whole task)
    - **Estimate:**
      - About 300 lines of `backstop.py`: walk, ancestors, imports, baseline, stamp cache, told
        set, two messages.
      - Hook-level tests for seven routes and three glob forms, a noise suite, a 20,000-file timing
        harness, a mutation, a merged-tree run and a live Sonnet run.
      - That is a day, not half.
    - **Beyond the slice's exit:**
      - **`@import` following.** A secret in an imported file is not in CLAUDE.md, so it does not
        meet the scoring rule. It also needs CLAUDE.md read on every Write to know what is
        imported.
      - **The "visited 5,000 folders" message.** Keep the cap, drop the message: the stamp cache
        makes it rare.
    - **Cut first, in this order:**
      1. `@import`;
      2. the SessionStart report of baseline hits (finding 6 keeps only "first time this project is
         seen");
      3. `~/.claude/rules/*.md`;
      4. the folders above the project, if time runs out. B3 inside the project stays closed.
    - **Keep:**
      - the project walk with the skip list;
      - the touched-file shortcut with the hard-link check;
      - the baseline, the `told` set and the stamp cache;
      - the strong and weak split;
      - one Stop block;
      - gates 7, 8, 9 and 12.

## Coverage after the changes

| Route | Closed? |
|---|---|
| B1 (`cp`, `cat >>`, `grep >>`, `mv`) | Yes: a walk after Bash; a strong hit blocks once, a weak one gets context. |
| B3 (split names, `m?`, `$F.md`, a script, `git apply`/`checkout`, `tar`) | Yes in the project. Above the project, only if that scan is kept. |
| B4 (symlink, then Write or `>>`) | Yes: realpath in the shortcut, the walk after Bash. A hard link too, with finding 8. |
| `.[ef]nv`, `.[!x]nv`, `.[[:alpha:]]nv` | Yes: exact `.env` match after the walk. |
| Background write after the last hook | Reported at the next SessionStart with finding 5; never blocked. |
| Lock or loop on a hit Claude cannot remove | None, with finding 4. |
