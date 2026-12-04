Verdict: accept with changes

Critique of `plan/fix1/TASK.md`, read against main (95473f8) and, for S4, `.worktrees/s4` at
`8a6e4cb` (branch `feat/s4-enforce`, read only). Line numbers are main's unless marked S4.

## Claims checked and true

- `remember.cmd_add` prints the overlap list raw: `remember.py:215-221`, each line built by
  `_describe` (`remember.py:101-103`, text, why and said_by_name straight from disk). It prints the
  block report raw at `remember.py:224` through `_block_report` (`remember.py:106-126`), which renders
  every stored global rule via `store.render_block` / `rule_line` (`store.py:273-298`). `store.get`
  (`store.py:408-414`) and `store.list` (`store.py:423-433`) never scrub on read, so a file
  hand-edited after SessionStart's re-scan comes out as written. The leak is real.
- `scope._scrubbed(ctx, text)` is at `scope.py:425-427` and does
  `secrets.scrub(text, secrets.load_env_values(ctx.root))`, taking the clean text from the returned
  pair.
- `secrets.scrub(text, env_values=(), max_len=None, use_entropy=True)` returns `(clean, hits)`
  (`secrets.py:276-286`); `load_env_values(root)` is at `secrets.py:177-213`. Both are in
  `solution/lib/say_once/secrets.py`.
- `scope.rules_for_call(payload, ctx)` is at `scope.py:363-390`. Verified by running main's
  `bash_touches`: `say-once strike <id> --path 'web/legacy/**'` gives
  `('write', ['web/legacy/**'], [...])`, and `in_scope('web/legacy/**', 'web/legacy/**')` matches, so
  the once-refusal in `on_PreToolUse` (`scope.py:441-461`) fires. Problem 2 is real (also for
  `say-once add --path ...`, which exists on main).
- `tidy.cmd_supersede` is at `tidy.py:355-383`; its only stored-content output is
  `remember._block_report` at `tidy.py:381`. `cmd_tidy` (`tidy.py:345-352`) prints `report()`, which
  already quotes every rule text and CLAUDE.md line through `Quoter` (`tidy.py:198-207`), so it is
  clean.
- `RuleError` messages (`store.py:64-403`) and `Parser.error` (`main.py:38-52`) never hold a value.

## Findings

1. **False claim: `is_save_command` does not match `say_once_run.py`.** `remember.is_save_command`
   (`remember.py:340-354`) splits with `remember._split_segments` (`remember.py:336-337`), drops
   leading assignments, and matches only `os.path.basename(words[0]) == "say-once"` with a verb in
   `SAVE_WORDS`. It never sees `python3 .../say_once_run.py`, and it answers for the whole command
   (any segment), not per segment, so it cannot be reused as the exemption test. The
   `say_once_run.py` name comes from S4's own `_CLI_NAMES` (S4 `enforce.py:38`), which matches the
   name anywhere in a segment.
   Change: replace the sentence with: "A segment runs the CLI when, after `strip_assignments`, its
   first word's basename is `say-once`, or its first word's basename starts with `python` and its
   second word's basename is `say_once_run.py`. Write this as a new helper in `scope.py`; do not call
   `is_save_command`." Any verb counts, not only `SAVE_WORDS`.

2. **The exemption, as written, opens a dodge through redirects in the CLI segment.**
   `bash_touches` merges path words and redirect targets into one `rels` list (`scope.py:293-296`);
   verified: `say-once list > web/legacy/y` gives `('write', ['web/legacy/y'], ['say-once','list'])`.
   Exempting "any Bash segment that runs the say-once CLI" from path matching drops that target, so
   `say-once list > web/legacy/y` (or `say-once add ... 2> api/f`, `>>`, `&>`) writes into scope with
   no refusal. Segment-level mixing (`say-once add ...; echo x > api/f`, `&&`, `|`, `&`, `$(...)`
   unquoted) stays safe because `split_segments` (`scope.py:204-218`) splits on all of them;
   heredoc bodies are dropped by `_lines_without_heredocs` either way, so a heredoc fed to say-once
   adds no new hole.
   Change: "In a CLI segment, only the say-once arguments are exempt: its redirect targets are still
   judged as writes." Add a test: `say-once list > web/legacy/y` is refused once.

3. **Matching the name anywhere in a segment would be a second dodge.** If the executor copies S4's
   `_cli_name` style (any word), `cp x/say_once_run.py web/legacy/y` is exempt (verified that its
   `rels` hold `web/legacy/y`). Finding 1's first-word rule closes this.
   Change: add a test: `cp x/say_once_run.py web/legacy/y` is still refused once. Note in the task
   that a basename match also trusts any executable named `say-once` (e.g. one Claude writes outside
   the project); that is no wider than `bash script.sh`, which scope cannot see into either, so accept
   it and say so in the audit.

4. **The edit boundary lets fix2 change helpers that S4 imports.** "`scope.py` (only
   `rules_for_call` or a helper it calls)" covers `_touches`, `bash_touches`, `split_segments`,
   `strip_assignments`, `_split_redirects`, `prefix_matches`, `relpath_of` and `in_scope`. S4 calls
   all of these directly (S4 `enforce.py:159-160, 200-201, 223, 228-230`) and unpacks
   `bash_touches`' 3-tuples. S4's deny (`lift_targets` and `breaks`, S4 `enforce.py:132-233,
   298-332`) never calls `rules_for_call`, so an exemption confined to `rules_for_call` cannot weaken
   it once both land; a change to `bash_touches`' shape or to `split_segments` could.
   Change: "Change only `rules_for_call` and a new private helper. Do not change the signature,
   return shape or behaviour of `bash_touches`, `split_segments`, `_split_redirects`,
   `strip_assignments`, `prefix_matches`, `relpath_of` or `in_scope`: S4 imports them." To keep
   redirect targets (finding 2) without touching `bash_touches`, the helper re-walks
   `split_segments` for Bash commands, as `bash_touches` does, and for a CLI segment yields only
   `("write", target relpaths, [])` when there are targets. It must keep `cd` tracking (a CLI segment
   never changes cwd).

5. **Fix 1 misses the `list` scope line and should name the shared choke points.** Beyond
   `_describe`, `cmd_list` prints `scope paths/commands/keywords` raw (`remember.py:241-245`); a
   keyword or path can be hand-edited to hold a secret. `_block_report` is the shared path for `add`
   (`remember.py:224`), `forget` (`remember.py:271`), `block` (`remember.py:280`) and `supersede`
   (`tidy.py:381`), so scrubbing it in `remember.py` fixes `supersede` with no edit to `tidy.py`.
   Change: name the four points to scrub: `_describe` output, the `list` scope line, the
   `_block_report` result, and nothing in `tidy.py` (say it needs no edit). Load
   `load_env_values(ctx.root)` once per command (it walks the tree to depth 4, `secrets.py:189-213`;
   the suite is near its budget) and pass it in, rather than reloading per line. Extend the test to
   `block` and `supersede` with a hand-edited global rule, and put the secret in a keyword too, not
   only in text.

6. **A scrubbed block can disagree with `block_matches` until the next SessionStart.** The printed
   block will read `[secret]`, but `block_matches` / `block_on_disk` (`store.py:300-334`) compare
   CLAUDE.md with the raw render. If Claude applies the scrubbed block, `say-once block` says
   "Replace the say-once block" again, and SessionStart reports `BLOCK_DIFFERS`, until the next
   re-scan rewrites the file. Fixing that needs `store.py`, which is out of bounds, and leaking is
   worse.
   Change: tell the executor this is accepted, not to be fixed here, and to state it in the audit.

7. **Test setup needs one precision.** `load_env_values` skips values that look harmless under a
   non-secret key (`secrets.py:204-210`).
   Change: "Write the `.env` value under a secret-looking key (e.g. `API_TOKEN`) with a non-word
   value, built at runtime." The hand edit must keep the file valid for `store.validate` (text under
   300 characters), or `store.get` returns None and the test passes for the wrong reason; assert the
   edited rule's id appears in `add`'s overlap output.

8. **Ambiguities.**
   - Which commit holds `plan/fix1/audit.md`? Say "a third `docs(plan)` commit", matching the repo's
     earlier audits (e.g. `8a6e4cb`). (The canon's C-07 keeps audits out of history; this repo
     commits them as part of the hand-in. Not a change, only a note.)
   - The fix2 test names `strike`, which exists only on S4's branch. Since the test calls the hook,
     that works, but add the `say-once add --path 'web/legacy/**'` case so the test holds on main for
     a command that exists there.
   - "No e2e" is plausible: the e2e scenarios (`tests/e2e/test_s2_scope.py` and the others) save the
     first scoped rule before any is active, so no refusal was in play. Say it is a judgment, so the
     audit reports it as not run, not as passed.
   - Note for later, not this task: S4's `breaks` skips a CLI segment whole (S4 `enforce.py:219-220`),
     so a redirect in it (`say-once list > <blocked path>`) is not denied by S4. Same hole as
     finding 2, on the S4 lane; raise it with S4's review.
