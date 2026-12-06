# Critique of plan/s8/auto-anchor/TASK.md

Critic: Opus 5.5 (claude-opus-5-5), a fresh context that did not write the task. Read on main at
ddda2af, 2026-12-06 about 17:15 UTC. Read only; this file is the only write.

## Verdict: accept with changes

The feature is small and the main claims about the code are true. `remember.cmd_add` takes
`--anchor` with `action="append", default=[]` (remember.py:207) and stores it as given
(`"anchors": a.anchor`, remember.py:281). `expire._anchors` (expire.py:752-784),
`_likely_new_place` (712-723), `path_token` (875-910) and `_md_candidates` (913-936) exist under
those names. But one reuse the task suggests breaks a gate, and anchoring is not inert: once a rule
has an anchor, a missing file can turn the rule off. The task has to say what it wants in both
cases before it goes to an executor.

## Findings

1. **`_md_candidates` cannot be reused from remember.py.** It is private. The import and cycle check
   (tests/test_s8_cli_and_cycles.py, `problems()`) reports any `module._private` reach that is not
   on `KEPT_PRIVATE`, and `_md_candidates` is not on it. expire.py is read-only for this lane, so the
   name cannot be made public either. `path_token` is public and can be used.
   *Change wanted:* the task drops "and the CLAUDE.md check's candidate reader, if that is what the
   triage names" (the triage does name it). It says instead: write a small tokenizer in
   remember.py (backticked spans, `](target)` link targets, bare words that contain `/`, as
   `_md_candidates` does at 927-935), pass each token to the public `expire.path_token`, and keep
   test_s8_cli_and_cycles green. Importing expire from remember adds no cycle: expire imports
   common, gitrun, secrets, state and store, and none of these reaches remember. It also leaves the
   `own_text` load set unchanged, because `run_cli` loads the modules in `MODULES` order
   (main.py:19, 80-87) and so expire is loaded before remember's `add` is reached.

2. **An anchor changes more than the stale line.** It does not change scope matching or where a rule
   is shown: scope and enforce never read `anchors`. But `_anchors` sets `status: stale` when the
   path is missing from the default branch (expire.py:770-773). A stale rule then:
   - is no longer injected (enforce.py:78 lists only "active" rules);
   - no longer blocks (enforce.py:973, 1043, 1117);
   - leaves the CLAUDE.md block (store.py:325).

   Auto-anchoring therefore extends "a missing file turns the rule off" to every rule that names a
   path, including rules with a `--forbid` check or in block mode. For example, renaming a file on
   main silently ends enforcement of a block rule about that file, before the person answers the
   question. Separately, `_all_anchors` feeds the CLAUDE.md check's `_existed` (expire.py:840-863),
   so auto anchors also widen which CLAUDE.md paths count as "once existed". That widening is benign.
   *Change wanted:* the task states the decision and tests it. My recommendation is to skip auto
   anchors for a rule that ends up with a `check` (forbid, glob or prefix). If the author keeps them,
   the task names this consequence and the audit records it. This is a direction point for the
   author, and possibly the owner.

3. **The "stale line" only marks the rule stale after a commit on the default branch.** With an
   uncommitted `git mv`, `_in_default` is True. The line is printed, and the hint comes from
   `git status --porcelain` R lines (expire.py:704-709), but the rule stays active. Without git
   (`SAY_ONCE_TEST_NO_GIT=1`), `_likely_new_place` falls back to matching basenames, and
   `featureFlags.js` does not match `flags.js`, so the hint is missing.
   *Change wanted:* the test commits the rename on the default branch and asserts both the line
   (with "It may now be `src/featureFlags.js`.") and the stale status, as
   test_expire.py:444-455 does. It is decorated `@needs_git` (tests/support.py:31). The task
   also names what the no-git run must still show: the rule is saved with the anchor.

4. **Path traversal and symlinks.** `path_token` rejects only a leading `../` (expire.py:896). A
   token such as `src/../../etc/hosts` passes because its first segment `src` is a folder, and it
   exists, so it would be anchored to a path outside the project. A first segment that is a
   symlink to a folder outside the project also passes `os.path.isdir`. Absolute paths are already
   confined by realpath (887-892).
   *Change wanted:* before anchoring, require that `realpath(join(root, tok))` lies under
   `realpath(root)`. Store the normalised relative path. Test it with a `..` token and with a
   symlink that points out of the project.

5. **Directories versus files: decide files only.** `path_token("src/")` returns `src/`, and
   `_rel_exists` uses `lexists` (expire.py:449-452), so folders and dangling symlinks both count as
   existing. `_likely_new_place` gives no hint for a folder: the renames map holds file renames, and
   the index holds only files. A broad anchor such as `src/` adds noise for no hint.
   *Change wanted:* the task decides. My recommendation is to anchor only regular files (`isfile`
   on the confined realpath), and to test that a folder and a dangling symlink are not anchored.

6. **Bare file names.** For a quoted bare name with a known extension, `path_token` returns the name
   as it is (expire.py:905-910). Its existence is then checked against the project root only, so a
   rule naming `` `flags.js` ``, a file that lives in `src/`, gets no anchor. Unquoted words without
   `/` are never candidates.
   *Change wanted:* record this as a known limit. Do not resolve bare names through the index,
   because one name can match several files. The tests include one bare-name case that is not
   anchored.

7. **Secret-shaped tokens.** The store scrubs `anchors` (store.py:233), so a path segment that looks
   like a secret is stored as something like `[secret]`. `_anchors` skips any anchor that contains
   `[` (expire.py:765), so no false stale line appears, but the anchor is useless and it enters
   `_all_anchors`.
   *Change wanted:* drop an auto anchor that `secrets.scrub` would change, instead of storing a
   scrubbed one. Test it with a token-shaped path such as `keys/<high-entropy>.json` that exists.

8. **Hook-time cost and noise at SessionStart.** The cap of 3 bounds each rule but not the session.
   `_anchors` prints one line per rule with no overall cap (unlike `CLAUDE_MD_MAX`). Each missing
   anchor costs `_in_default`, `_ignored` and `_likely_new_place` git calls. These run once per
   session per rule and path, within `GIT_BUDGET`. A folder move with many auto-anchored rules
   gives N lines. expire.py is read-only, so this lane cannot cap it.
   *Change wanted:* the audit measures SessionStart time and line count in a scratch project with
   about 30 auto-anchored rules whose files were all moved, and records both. If the measurement is
   bad, the author decides on a follow-up in expire.

9. **Existing tests and add output.** No test compares a whole `add` record that holds `anchors`.
   The only literal is test_failures.py:160, a record built by hand, and test_expire.py:558 sets
   anchors explicitly. The fixture-update clause will therefore probably be empty. The real risk is
   different: a test that saves a rule naming an existing file, removes that file, and then
   compares SessionStart output or status would now get a new line or a stale status. Separately,
   the task says nothing about whether `add` tells the model which paths it anchored.
   *Change wanted:*
   - Any changed SessionStart or status expectation is a finding for the author, not a fixture
     edit.
   - The task decides on add output. My recommendation is one line, printed only when auto anchors
     were added, so that "explicit `--anchor` unchanged" also covers the printed output.

10. **Small precisions.**
    - The cap is a named constant in remember.py. When there are more candidates, it keeps the first
      3 distinct ones in text order, after dedupe.
    - Auto anchoring applies only when no `--anchor` was given. An explicit empty list is the same
      as none, because argparse gives `[]` either way, so "explicit `--anchor`" means at least one.
    - The triage's line numbers are out of date: `_anchors` is now 752-784 (not 693-725),
      `_likely_new_place` is 712-723 (not 653-664), and remember stores anchors at 281 (not 262).
      The task cites names only, so nothing breaks.
    - Python 3.9: nothing in this design needs a newer feature. The run-py39 gate is enough.
    - The status lane overlap is handled: the lane starts after that lane lands, and the merge-tree
      gate covers it.
