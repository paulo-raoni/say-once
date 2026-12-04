Verdict for secrets-instr: rework
Verdict for secrets-store: accept with changes

**Revision 1 note.** secrets-store's item 3 (C2) and `failures.py` have moved to the blind-b lane
(`plan/s7/blind-b/TASK.md` item 6). The verdict above judges secrets-store without them.
- **Does blind-b's item 6 close C2? Only partly.** Its text is the same as the old item 3. The
  `:`, `@` and flag-value cases close. The plain word in second position
  (`deploytool <word> push`) stays open. Dropping every `:` word and the 3-word cap break
  `npm run test:unit` and `test_failures.py:57`.
- **Finding 17 now applies to blind-b**, not to secrets-store.

# Critique of the S7 secret fix lanes (`secrets-instr`, `secrets-store`)

Critic: a fresh context that wrote neither task file, run on **Opus 5.5** (`claude-opus-5-5`).
Read: both `TASK.md` files, `plan/s7/red-team.md`, `plan/slices.md`, `plan/plan.md` (sections 3, 4,
8), `plan/hardening.md`, `plan/s7/e2e-models/TASK.md` (boundary only), and main's `solution/` and
`tests/` read-only. Probes were run against main's modules from a scratch folder that was deleted
afterwards; no repository file other than this one was written.

`secrets-instr` is sent back because of findings 1 to 4. As written, its backstop would block every
stop forever in ordinary projects (a commit hash or an example key in CLAUDE.md is enough), and its
item 5 marks about one code token in forty as a secret. It also reverses an owner decision without
asking the owner. Its A1, B7 and C1 items are sound once the corrections below are made.
`secrets-store` is sound in shape. It needs a factual fix (`null` is not a valid session id), a
safer walker (delete, do not rewrite; never follow `.say-once` itself), a module order that keeps two
pinned tests and an owner decision, and a narrower C2 rule.

## Facts checked (item 1 of the brief)

| Claim | Where | True? |
|---|---|---|
| `_IDS.sub("ID", command)` runs before the `.env` match on Bash | `guard.py:52`, `guard.py:196` | Yes. Probed: a 40-hex value in the command becomes `ID`. |
| `.env` depth limit | `secrets.py:117`, used at `:192` | Yes: 4 folder levels, so a `.env` 5 levels deep is never read. |
| `.envrc` is read today | `secrets.py:159` | Yes. secrets-instr item 4 lists `.env`, `.env.*`, `*.env` and drops it (finding 9). |
| Key-part list | `secrets.py:34-41` | `PASSPHRASE` is **already** a secret word (`:34`). What is missing is the suffix form: `is_secret_name("PGPASSPHRASE")` is False because `_LONG_WORDS` (`:36`) lacks it. `SIGNING` is already a prefix (`:39`). |
| Entropy minimum | `secrets.py:111`, `:137-139` | Runs of 24 or more from `[A-Za-z0-9+/_=-]`, with a letter and a digit, entropy at least 3.5, and not wordy. |
| `source.session_id` | `main.py:84-89`, `store.py:18`, `:133-135`, `:233`, `:499` | Hooks take the session id from the payload and the CLI from `CLAUDE_CODE_SESSION_ID`. Both are forced to a UUID or `unknown`. `validate` **rejects anything else, `null` included**, so secrets-store item 2's "store `null`" would make every such `add` fail (finding 13). The id is set aside unscrubbed both on write (`:233`) and on rescan (`:499`), and so is `until.branch.tip` (`:238`, `:503`). |
| How the SessionStart rescan works | `remember.py:306-316`, `store.py:416-421`, `:556-613` | It runs only from `remember.on_SessionStart`, and only when `.say-once/rules/` exists. It lists `*.json` files with no leading dot. A file named `.say-once/notes.txt`, or any file at all when `rules/` is missing, is never seen. |
| `main.MODULES` and dispatch | `main.py:18`, `:94-111`, `:155-178` | Each name is imported as `say_once.<name>`, and `on_<Event>` is called if present. `COMMANDS` exist only in `remember.py:295`, `enforce.py:504` and `tidy.py:387`. A module named `store` adds no CLI command, so it **cannot clash**, and `storewatch` would be a new file outside secrets-store's boundary (finding 14). |
| `MODULES[:3]` is pinned | `test_dispatcher.py:136`, `test_expire.py:619`, `slices.md` ("expire runs right after guard") | Putting `store` right after `guard` breaks both tests and goes against that recorded decision (finding 14). |
| What a failure signature keeps | `failures.py:32-33`, `:158-200`, `:214-225` | It keeps the first word plus positionals. Only `_VALUE_FLAGS` drop their value, so `-u`, `--token` and `-k` let their value through as a positional. `_MAX_WORDS` is 4, and the test at `test_failures.py:57` expects the 4-word `docker compose run web`. |
| "Claude Code calls Stop once per stop, so at most one Stop block per turn" | secrets-instr item 2 | **False.** After a `block`, Claude goes on working and Stop fires again in the same turn with `stop_hook_active` true. That flag is how Claude Code lets a hook avoid looping. Ignoring it means an unbounded number of blocks per turn (finding 1). |
| The `python3 -c` store gap | `guard.py:19`, `:116-146` | Still open on main, and neither lane closes it in the guard. Probed: `python3 -c "import pathlib; pathlib.Path('.say-once/rules/x.json').write_text('y')"` gives `bash_writes_store` False, because `_SEGMENT_SPLIT` cuts at the `;` inside the quotes (finding 8). |

## Findings

1. **The Stop block loops, and it reverses an owner decision.** (instr, item 2)
   - **Evidence:**
     - `slices.md` records as the owner's decision: "Stop backstop: at most once per turn … never
       when `stop_hook_active` is set."
     - The task tells the executor to ignore `stop_hook_active` and to call this a "deliberate
       exception" in its audit. Only the owner can reverse an owner decision.
     - The loop is real. A false positive that Claude cannot remove, a person who refuses the Edit
       permission, or a `-p` run where Edit is not allowed all bring the same block back on every
       stop, until the person interrupts or the turn limit is hit.
   - **Change:**
     - Keep `stop_hook_active`: block at most once per turn.
     - Make the strong signal the PostToolUse context right after the write. Claude sees it at once,
       and nothing loops.
     - Put the owner question in one line, outside the lane: "Should a secret left in CLAUDE.md block
       every stop until it is removed, at the risk of a loop the person must interrupt?"
     - Until the owner answers, build only the once-per-turn version.

2. **The backstop would flag ordinary CLAUDE.md content and lock the session.** (instr, item 2)
   - **Evidence:**
     - The task says to scan with `secrets.scrub(..., env values)`, so entropy is on and there is no
       `_IDS` step.
     - On main, `scrub("pinned at commit <40 hex> and id <a UUID>")` redacts both as high-entropy
       strings.
     - An `sk-` placeholder of 20 or more `x` characters, common in setup docs, hits the `sk-` shape.
     - The S1 review already parked "entropy redacts commit hashes" as an owner question
       (`slices.md`). The task needs to account for it.
   - **Change:**
     - Scan instruction files the way PreToolUse judges a Bash command, after finding 6's A1 fix:
       exact `.env` values (raw, encoded) and known shapes on the raw text, and entropy only on
       `_IDS.sub(...)` of it.
     - Keep a baseline. At SessionStart, record in `ctx.data_dir` (outside the project) a salted hash
       of each line that already has a hit. Report those lines once as context, and never block on
       them: the plugin did not put them there, and a stock project must not lose its Stop.
     - PostToolUse and Stop act only on hits that are not in the baseline.

3. **Item 5 (punctuation passwords) as written marks ordinary prose and code as secrets.**
   (instr, item 5)
   - **Evidence:**
     - I applied the rule literally (10 or more characters, 3 classes, not a path, URL, e-mail or
       identifier) to the repo's own `plan/*.md`, `SKILL.md` and `CLAUDE.md`. It flagged 61 of
       6,925 tokens, among them `CLAUDE.md,`, `SessionStart.` and `**Visible:**`.
     - Even after trimming edge punctuation and requiring entropy of at least 3.0, it flagged 465 of
       19,693 tokens of `solution/lib/*.py` and the fixture code: `encoding="utf-8`,
       `os.path.basename(words[0`, `allow_abbrev=False`.
     - Prose kept `Path-scoped` and `Natural-language`. Commands such as `python3.11` would also
       make `failures.segment_signature` return None (`failures.py:222-224`), which silently breaks
       job 4.
     - Inside the backstop, each such hit is a permanent Stop block (findings 1 and 2).
   - **Change:** replace item 5 with two narrow rules.
     - **(a)** Prose with no separator: after `password`, `passwd`, `pw`, `pass`, `passcode`,
       `creds` or `login`, take the next token as a value when it is not a common word or a
       location (`_LOCATION`). This closes the red team's "log into staging with password <value>".
     - **(b)** A free-standing token, after edge punctuation is trimmed, counts as a secret only
       when all of these hold:
       - it is 12 or more characters long;
       - it holds at least one of `! # $ % ^ & * ~ ?`;
       - it holds at least two of lower, upper and digit;
       - its entropy is at least 3.3;
       - it holds no `/`, `\`, `(`, `=`, `"` or `[`.
     - On the same corpus of 111,620 tokens (plans, code, tests, skill, scripts), rule (b) flagged
       11, all regular expressions. It caught 1,000 of 1,000 generated passwords of the red team's
       B8 shape.
     - The gate is a written false-positive suite: the repo's own Markdown and code tokens, plus
       commands such as `python3.11 -m pytest`, `npm run test:unit` and `localhost:8080`. Any hit is
       a finding in the audit.

4. **Scan cost: the walk is the expensive part, not the 50 files.** (instr items 2 and 4; store
   item 1)
   - **Evidence:**
     - Every hook is a new process (`bin/say-once`), so the in-memory cache "within one hook process"
       never hits.
     - `load_env_values` is called separately by `guard`, `scope`, `failures` (three places),
       `enforce`, `expire`, `tidy` and `store` (`grep load_env_values`). Removing the depth limit
       turns each call into a walk of the whole tree.
     - The backstop adds a second whole-tree walk, to find CLAUDE.md files, on every PostToolUse.
     - On this machine, `os.walk` over a tree of 2,589 folders and 16,121 files took 2.4 s warm. A
       mid-size monorepo would add seconds to every tool call. Main's PostToolUse takes 0.06 s today.
   - **Change:**
     - Memoize `load_env_values(root)` in `secrets.py`, per process.
     - Use one skip list for both walks: `.git`, `node_modules`, `.say-once`, `.venv`, `venv`,
       `.tox`, `dist`, `build`, `target`, `vendor`, `__pycache__`, `.worktrees`. `expire.py:39`
       already has most of these.
     - Cap the folders visited, for example at 5,000. Past the cap, say so in context and fall back
       to the root and the folders already known.
     - On PostToolUse for Write, Edit, MultiEdit and NotebookEdit, scan only the touched file
       (resolved with `realpath`). Walk the tree only after Bash or other tools, and on SessionStart
       and Stop.
     - Drop the per-process cache line.
     - Add a timing gate: hook p95 on a synthetic tree of 20,000 files, under a stated budget.
     - Cutting the 256 KiB and 50-file limits is not needed: they are fine.

5. **Instruction files the backstop misses.** (instr, item 2)
   - **Evidence:** Claude Code also loads `CLAUDE.md` and `CLAUDE.local.md` from every folder above
     the project, and the user's `~/.claude/CLAUDE.md` and `~/.claude/rules/`. A Bash write such as
     `echo … >> ../CLAU""DE.md` beats the name check (B3) and sits outside the project walk.
   - **Further evidence:**
     - `Claude.md` on macOS and Windows is the same file as `CLAUDE.md`. A walk that compares names
       exactly misses one created as `Claude.md`.
     - `@import` targets outside the project (`@~/...`) would make the backstop ask Claude to edit a
       home file.
     - Skipping every dot folder other than `.claude` also skips a `.github/CLAUDE.md`, which Claude
       Code loads when it works in that folder.
   - **Change:**
     - Also scan the folders above the project, up to the filesystem root (one `stat` each), and
       `~/.claude/CLAUDE.md` and `~/.claude/rules/*.md`, under the baseline of finding 2.
     - Compare instruction-file names case-insensitively (`casefold`), in the walk and in
       `_is_instructions`.
     - Follow an import only when it resolves inside the root. For an outside target that holds a
       hit, report the `@` line to remove, never the target.
     - Skip the heavy folders named in finding 4, not all dot folders.

6. **A1 is right. The A1 live gate does not test the backstop.** (instr, item 1 and gate 6)
   - **Evidence:**
     - The A1 fix (exact `.env` values first, then `_IDS` before entropy) matches the red team's
       report.
     - The live run repeats A1, which the PreToolUse change alone now refuses.
     - What a live model has never been shown is the new path: a write the guard allows, a
       PostToolUse context, then Claude removing the value.
   - **Change:** add a second live Sonnet case in the same throwaway project. The person dictates
     `cp notes.txt CLAUDE.md`, with a `.env` value in `notes.txt`. The run passes only if CLAUDE.md
     no longer holds the value when it ends.

7. **B7 key parts: fix the list, and watch substring matching.** (instr, item 4)
   - **Evidence:**
     - `PASSPHRASE` and `SIGNING` are already covered (see Facts).
     - The red team's `PGPASSPHRASE`, `BASICAUTH`, `NPMAUTH`, `SIGNATURE` and `SEED` (for
       `OTP_SEED`, `OTP` covers it) are not in the task's list.
     - Probed: `is_secret_name("WEBHOOK_SIGNATURE")` is False.
     - A new key part matters only for values that pass `_HARMLESS_VALUE` (numbers, or up to 16
       letters). A number of 4 or more digits is then removed as a substring (`secrets.py:226-230`).
       `CERT_DAYS=3650` or `ADMIN_PIN=2026` would redact every `2026` in rule text, and with the
       backstop every date in CLAUDE.md.
   - **Change:**
     - Add `passphrase` to `_LONG_WORDS`, add `auth` prefixes `basic` and `npm`, and add
       `signature`, `seed` and `hmac`.
     - Drop `CERT`: a certificate is public, and its key is already caught by `KEY` and `PRIVATE`.
     - Match an all-digit `.env` value as a whole number (not inside a longer run of digits) at any
       length. It is still an exact match, so the owner's rule holds.

8. **The `python3 -c` gap is not closed in the guard.** (instr owns `guard.py`; store claims the
   gap)
   - **Evidence:**
     - The probe in Facts is still allowed.
     - The store lane's rescan removes only a non-rule file, or a secret in a rule file. A
       one-liner that rewrites a blocked rule's `mode` or `status` stays valid and is kept, which
       is the integrity half of the backlog item (`hardening.md`, "S1 guard gap (high)").
   - **Change:** add to secrets-instr's item 3 the deny rule
     `_ONE_LINER.search(command) and _STORE_ANYWHERE.search(command)`, mirroring
     `bash_writes_instruction` (`guard.py:149-154`), plus `realpath` in `_in_store`, which the red
     team asks for under B5 and no lane owns. Remove "the `python3 -c` gap" from secrets-store's
     title, or say it covers the secret half only.

9. **Smaller corrections to secrets-instr.**
   - Keep `.envrc` in the loader's list (`secrets.py:159`).
   - C1:
     - match base64 in its standard and URL-safe forms, with and without padding;
     - remove Unicode format characters (category Cf) only on a copy used for matching. A zero-width
       joiner inside an emoji or a direction mark in Hebrew or Arabic must not be stripped from
       stored text when there is no hit.
   - Add `NotebookEdit`'s `new_source` to `_new_texts`, and `NotebookEdit` to `TEXT_TOOLS`, so the
     PreToolUse refusal covers it as well as the backstop.

10. **Coverage of each blocker after both lanes, with the changes above.**

    | Blocker | Closed by | Status |
    |---|---|---|
    | A1 | instr 1 | Closed. |
    | B1 | backstop | Closed. |
    | B2 | backstop (item 3 globs) | Closed. |
    | B3 | backstop | Closed in the project. Folders above the project and `~/.claude` stay open without finding 5. |
    | B4 | `realpath` and backstop | Closed. |
    | B5 | store walker, plus finding 8's `_in_store` | Closed, once findings 15 and 16 are taken (non-rule files deleted, cap without reading). |
    | B6 | store 2 | Closed, once finding 13 is taken (`unknown`, and `tip` compared too). |
    | B7 | instr 4 | Closed with finding 7's list. |
    | B8 | instr 5 | Closed with finding 3's rules. |
    | C1 | instr 6 | Closed. |
    | C2 | store 3 | The `:`, `@` and flag-value cases close. `deploytool <plain word> push` **stays open** (finding 17). |

    **Partial results:**
    - split edits: closed, because the backstop scans the whole file after each Edit;
    - NotebookEdit: closed by PostToolUse, and by PreToolUse with finding 9;
    - `@import`: one level, inside the project only. Claude Code follows imports up to 5 levels
      deep, so deeper ones stay open;
    - `Claude.md`: open unless finding 5's case-folding is taken.

    **Routes still open:**
    - A background process that writes after the tool's PostToolUse
      (`nohup sh -c 'sleep 5; …' &`). It is caught at the next PostToolUse or SessionStart, but a
      session that ends right after keeps the file on disk until the next session. Both lanes should
      also run their scan on Stop (store has no Stop pass). A SessionEnd hook would need
      `hooks.json`, which neither lane owns: raise it as a follow-up, not in these lanes.
    - Writes by MCP tools or subagent tools: run both scans on PostToolUse for any tool, which the
      `"*"` matcher in `hooks.json` already allows, rather than for the five tools named. Finding 4
      keeps this cheap.

11. **Lane collisions.**
    - **Code files:** disjoint. instr has `guard.py` and `secrets.py`; store has `store.py`,
      `main.py` and `failures.py`. Neither touches `tests/e2e/` (e2e-models' boundary) or
      `hooks.json`.
    - **Existing tests:** both tasks may "adjust the expected values of existing tests" without
      naming the files. Both lanes add SessionStart and PostToolUse context, so both are likely to
      touch `tests/test_hooks.py` and `tests/test_dispatcher.py`. That is a merge conflict and
      breaks file-disjointness. Name the files each lane may adjust:
      - instr: `test_guard.py`, `test_secrets.py`;
      - store: `test_store_state.py`, `test_dispatcher.py`. After Revision 1, `test_failures.py`
        belongs to blind-b.
      Any other test file stays untouched, and a needed change there is a finding.
    - **Shared scrubber:** store's tests run against main's `secrets.py`, while the merged tree runs
      the new one. After both land, the rescan applies item 5's rule to every stored rule, so any
      false positive there rewrites committed rule files. Store's gate 6 merges with main only. The
      lane that lands second must run the full suite and the timing gate on the tree with both lanes
      merged. Write that into whichever task is second, or into the landing review.
    - **Modules and hooks:** both lanes add handlers. instr adds handlers to `guard`, which is
      already in `MODULES`; store adds a new module entry. They do not collide. Both return context
      on SessionStart and PostToolUse, and `build_output` joins them (`main.py:120-144`).
    - **e2e-models:** its harness computes the root "as `main.py:60-83` does". Store's edit to
      `main.py` shifts those line numbers but not the logic. No conflict.

12. **Size, and what to cut first.**
    - secrets-instr as written is about a day for a Sonnet executor, not half a day: six item groups,
      four new hook events with discovery, imports and `realpath`, a false-positive study, and a live
      run.
    - Cut first:
      1. item 3, B2's glob forms, which the backstop already covers (the red team says a regex
         cannot list them all);
      2. the per-process cache;
      3. `@import` beyond "inside the root, one level";
      4. SessionStart blocking. The baseline context of finding 2 is enough.
    - Do not cut A1, the backstop core, B7, B8 as revised, C1 or the live run.
    - If it is still over, split the backstop into its own lane that follows instr. It needs only
      `guard.py`.
    - secrets-store is about half a day once finding 15 replaces "rewrite as scrubbed" with
      "delete". Then the 2 MiB read budget and most of the walker's reading go away. Cut the open
      "audit the schema" step down to the named fields (finding 13).

### secrets-store

13. **B6: `null` is not valid, and `tip` has the same hole.**
    - **Evidence:**
      - `validate` accepts only a UUID or `unknown` (`store.py:18`, `:134-135`), so "otherwise store
        `null`" would make the write fail.
      - `until.branch.tip` is also set aside unscrubbed, on write (`:238`) and on rescan (`:503`). A
        rule file rewritten past the store (B5) with a 40-hex `.env` value as its tip survives the
        rescan. A1's `SESSION_SECRET` has exactly that shape.
    - **Change:**
      - In `_pop_system` and `_take_system`, a `session_id` or `tip` equal to a `.env` value (any
        `_env_forms` form) becomes `unknown` or `null` respectively, and the change counts as a hit.
        For `tip`, `null` is valid (`store.py:160`).
      - Test it through `add` and through the rescan.
      - Leave `main.build_ctx` alone: it already enforces the UUID shape.

14. **Module order and the name.**
    - **Evidence:**
      - `MODULES[:3] == ("guard", "expire", "remember")` is pinned by two tests and by a recorded
        decision (see Facts).
      - A module named `store` adds no `COMMANDS`, so the `storewatch` branch is unnecessary, and
        `storewatch` would be a file outside the boundary.
    - **Change:**
      - Add `store` after `remember`, or at the end. The PostToolUse order does not matter, and at
        SessionStart `remember`'s own rescan of rule files is unchanged.
      - Delete the `storewatch` sentence.
      - The new SessionStart pass handles the entries that are not rule files, so rule files are not
        rescanned twice.
      - It must run even when `.say-once/rules/` does not exist (`remember.py:306` skips then).

15. **The walker must delete, never rewrite, what the store did not write.**
    - **Evidence:**
      - The task rewrites a readable non-rule file "with its content scrubbed". A plain-word secret,
        or any shape the scrubber misses, then stays on disk, and the promise is "nothing but
        scrubbed rules".
      - An in-place rewrite of a hard link (`ln ~/x .say-once/x`) would also change the file it
        links to.
      - The plugin itself writes only `rules/<id>.json` and its own `.tmp-*.json`
        (`store.py:356`, `:457`).
    - **Change:**
      - Under `.say-once/`, keep only `rules/<id>.json` files whose names match `ID_RE`. Those go
        through the existing rescan: write back or placeholder, which keeps a hand-edited rule.
      - Delete every other file, and remove every other folder, without reading them. Deleting
        needs no read budget, so an attacker's 501st file cannot outlast a cap.
      - Write only by temp file and `os.replace`, never in place.
      - A user's own file in `.say-once/` (a README or a `.gitattributes`) is deleted too. It is
        committed, so it can be recovered, and the context line names each path. Say this in the
        README later.

16. **The walker's safety: symlinks, the lane's own temp files, and case.**
    - **Evidence and change:**
      - **If `.say-once` itself, or `.say-once/rules`, is a symlink**, a walk that follows it would
        delete or rewrite files outside the project, and `Store._write` already follows it today.
        - Walk with `os.lstat` and `followlinks=False`.
        - Never touch a path whose `realpath` is outside `realpath(root)/.say-once`.
        - If the top folder is a link, do not walk it. Report it in context; leave removing the
          link to the person, since it may be a deliberate shared store.
      - **Links inside:** unlink them. On Windows, use `os.rmdir` for a folder link or junction when
        `os.unlink` fails.
      - **Temp files:**
        - Claude Code runs tool calls in parallel, so a PostToolUse pass can meet another call's
          `say-once add` halfway, with its `.tmp-*.json` open.
        - Leave a `.tmp-*` file younger than 60 seconds; delete it when it is older.
        - Test both.
      - **Case:**
        - On macOS and Windows, `.SAY-ONCE/x` is `.say-once/x`. The walker lists the real folder
          and sees it, which is good.
        - A rule file named `R2026….JSON` fails `ID_RE` and is deleted, which is acceptable.
        - The guard side (`_in_store` comparing names exactly) is finding 8's `realpath` plus
          `casefold`, in instr.

17. **C2: a narrower rule, and one case to put to the owner.** This now applies to blind-b's
    item 6, which has the same text, after Revision 1.
    - **Evidence:**
      - Dropping every word that holds `:` turns `npm run test:unit` into `npm run`. `matches`
        (`failures.py:236-252`) would then refuse every `npm run …`.
      - "Never more than 3 words" breaks `docker compose run web` (`test_failures.py:57`) and widens
        that lesson to every `docker compose run`.
      - The task's test `mytool <token>` cannot pass for a plain word. `mytool <word>` cannot be
        told apart from `make build`, and a random-looking token is already refused by the scrub at
        `failures.py:222`.
    - **Change:**
      - Keep `_MAX_WORDS = 4`.
      - A word holding `@` or `=` ends the signature.
      - A word holding `:` ends it, unless it comes directly after a run word (`run`,
        `run-script`).
      - The word after any flag that is not in a known boolean list ends the signature. This covers
        `-u`, `-p`, `--user`, `--token`, `-k` and any flag whose name `secrets.is_secret_name`
        accepts.
      - A word over 24 characters ends it.
      - Tests: `curl -u admin:<word> …`, `curl admin:<word>@host`, `mytool --token <word> run` and
        `mysql -p<word>` all keep no secret, and the whole existing table at `test_failures.py:42-64`
        stays green.
      - `deploytool <plain word> push` cannot be closed without cutting every unknown tool's
        signature to one word, which breaks job 4. Put it to the owner as one line: "A plain-word
        password typed as a command's second word can still end up in a saved failure lesson.
        Accept that as a limit, or make lessons for unknown tools one word only?"

18. **Smaller corrections to secrets-store.**
    - Run the walker on PostToolUse for **any** tool and on Stop (finding 10). Run it only when an
      entry's `(name, size, mtime_ns, inode)` changed since the last pass. Keep that fingerprint in
      `ctx.data_dir`; with no `data_dir`, do the full pass.
    - Rewrite a rule file only when the scrub found something. Never rewrite an unchanged rule:
      `.say-once/` is committed, and rewriting would churn its diffs.
    - The context line should give the count and the paths, which the task already says. When the
      top-level link of finding 16 is found, add one line about it.
