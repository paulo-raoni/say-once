# Critique (C-74) of plan/s8/win-w4/TASK.md

Critic model: Opus 5.5 (a fresh context that did not write the task). Read: the task, `plan/s8/windows/PLAN.md`,
and on `feat/win-native` (read-only, `git show`) `plan/s8/win-w3/audit.md`, `solution/lib/say_once/` common,
scope, guard, backstop, expire, remember, written, enforce, secrets, store, main, and the tests
`test_s8_redact_b.py`, `test_s8_redact_paths.py`, `support.py`. Nothing run on Windows; nothing run at all.

## Verdict: accept with changes

The direction is right (triage first, one place for path forms, forward-slash rule files, no test loosened,
mutations named). But the scrubber step rests on a cause that the code does not support, the case rule is left
to the executor, the "POSIX unchanged" promise is guarded only by tests passing, and both mutations would show
nothing on Linux as the task is written. Findings 1 to 4 must be fixed before dispatch; the rest are smaller.

## Findings

1. **The scrubber diagnosis is probably wrong; step 4 must wait for the triage.** The task says about 24
   failures are "the scrubber treating Windows temp-folder paths (`C:\Users\...\Temp\tmpab12cd`) as
   random-looking". The code does not bear that out: `_ENTROPIC` is `[A-Za-z0-9+/_=-]{24,}`, so a run stops
   at `\`; Windows temp segments (`tmpab12cd12`, `say-once-test-xxxxxxxx`, `RUNNER~1`) are under 24 characters
   and are not matched at all. What does happen on Windows: a long random segment reached through a `\` path
   (`...\proj\cache\k8f3...`) becomes a run with no `/`, so `_entropic_run` takes the `if _redacted(run): return
   SECRET` branch and never asks `_kept_path`. Separately, and more likely for most of `test_s8_redact_b`'s 22:
   `main._cli_data_dir` returns None on `os.name == "nt"` **by design** ("where owner and mode cannot be checked
   (Windows) there is no folder"), so `say-once add` never records the digest and every "kept because say-once
   wrote it" test of #92 fails on Windows. That is a deliberate secret-handling gate, not a path bug.
   Change wanted: replace the cause sentence with "cause unknown until the triage; W3 classified by module and
   message only". Add to step 1: each `test_s8_redact_b` failure is classified separately as (a) the `\`
   split, or (d) the nt gate of `_cli_data_dir`. Add a hard rule: the nt gate of `_cli_data_dir` (owner and mode
   check) is not touched, no trust is granted on Windows by any other route, and the tests that fail because of
   it are listed in the audit as a question for the owner (one plain line: "on Windows say-once cannot check the
   data folder's owner and mode, so a path it wrote is redacted again after its folder moves; keep that, or
   accept a weaker check?"). They are not skipped and not changed.

2. **The scrubber change must be Windows-only and fail closed; otherwise it weakens POSIX redaction.** On POSIX
   `\` is an ordinary file-name character. If the split on `\` runs everywhere and the existence check rebuilds
   the path with `/` (as `_kept_path` does today: `prefix + "/".join(head)`), then on Linux the text
   `cache\<token>` would be kept whenever a folder `cache/<token>` exists, where today it is redacted. That is a
   new keep in secret handling, outside the owner's decision of 2026-12-06 as it was applied. Change wanted, in
   step 4: (i) the `\` split applies only when `os.name == "nt"`; on POSIX the scrubber is byte-identical in
   behaviour; (ii) on nt the existence check asks the path as written (prefix + run, `\` kept), through the
   existing `_inside_root` / `_exists_in_root` / `_STAT_MAX` / realpath-inside-root code, no new stat route;
   (iii) no case folding anywhere in the scrubber: `_inside_root` stays a plain `startswith` on `normpath`, so a
   drive-letter or case mismatch means redacted (fail closed); (iv) `_env_collides` still runs first and
   `trusting()` is unchanged. State in the task that this rests on the decision of 2026-12-06 (an existing path
   in the root is kept) applied to Windows separators, and that anything beyond (i)-(iv) is the owner's call.

3. **The case rule must be decided in the task, not by the executor.** "Case-insensitive comparison on Windows
   only where the filesystem is (say how you decide)" invites probing per folder, which is more than the exit
   needs, and lets the executor pick a rule that loosens a guard. Change wanted, one fixed rule: on nt, root
   containment and the drive letter compare through `os.path.normcase` (NTFS default); glob matching on the
   relative path stays case-sensitive as `scope.glob_match` documents; no per-folder detection; nothing on
   POSIX changes. Add the direction check: a case-insensitive compare is allowed only where it makes the product
   stricter or only adds context (guard and enforce protect more, scope shows more); never in the scrubber
   (finding 2) and never where it would let a write through that is blocked today.

4. **"POSIX unchanged" must hold by construction, not only by tests passing.** `scope._clean` already turns `\`
   into `/` on every OS (existing behaviour, keep it), but expire, remember and written do not; routing them
   through one normaliser that replaces `\` everywhere would change POSIX behaviour for names holding `\`
   without any existing test noticing. Change wanted: the normaliser's Windows branches run only on nt (or with
   an explicit flavour argument); on POSIX it returns what each caller computes today, byte for byte. Make it a
   pure function with an injectable flavour (`ntpath` vs `posixpath`, as W3 did with `build_wrapper_argv(os_name)`)
   so new Linux tests feed it `C:\proj\src\a.py`, `c:/proj/src/a.py`, `C:/proj/../x` and a path outside the root.

5. **Name the real bugs and the one place, so the executor does not over-build.** From the code:
   `scope.relpath_of` tests `path.startswith("/")` for absoluteness, so `C:/proj/a.py` is joined onto cwd and
   never matches (this is likely most of the ~90); `remember` stores `os.path.normpath(tok)` as the anchor, which
   on Windows writes `\` into a rule file (breaks the forward-slash rule); `expire.path_token` and `written`
   use `startswith("/")`, `os.sep` and `relpath` in mixed ways. guard and backstop compare `realpath` with
   `os.sep`, which is already Windows-correct apart from case. Change wanted: the one normaliser is
   `scope.relpath_of` (already the entry for scope and enforce), fixed with `os.path.isabs` on the right flavour
   and a nt case rule, plus one small "to rule form" helper (`\` to `/` on nt only) for what is stored; expire,
   remember and written call these. guard and backstop are changed only where the triage shows a failure, with
   the failing test named; "every module that compares paths uses it" is dropped as a blanket order, since guard
   is a protection boundary and churn there is risk without a test asking for it.

6. **Bash command paths on Windows are MSYS form; say what is in and out.** Claude Code runs the Bash tool under
   Git Bash on Windows, so commands carry `/c/Users/...` paths and `cd /c/...`, which `scope.bash_touches`
   would treat as POSIX absolute paths outside the root. Change wanted: one line in step 2 saying whether `/c/...`
   in Bash commands is in W4 (map `/x/` to `X:/` on nt only) or left to W5, and if left, listed in the audit as
   a known gap with what a user would see (a scoped rule not shown for a Bash command).

7. **The test-change rule needs two more guards.** "May build the expected value with the product's own path
   form" allows a tautology: an expected value computed by the function under test cannot fail. Change wanted:
   (i) an expected value is built from literals and `os.path.join` / `posixpath.join` of test-known parts, never
   by calling the normaliser or the code under test; (ii) no new `skipIf`, `skipUnless`, `expectedFailure` or
   `subTest` removal in W4 (C-67; W3 needed skips, W4 does not); a test that seems to need one is listed in the
   audit as (c) or as an owner question; (iii) step 3 also covers a changed assertion method (for example
   `assertEqual` to `assertIn` or a regex): that counts as loosening and is forbidden.

8. **Twins for the scrubber: the task lists only the must-redact side, so the mutation cannot fail.** The
   must-redact twins pass today and also pass with the split ignored (ignoring `\` only redacts more). Change
   wanted: name the twins, each a `\` copy of a #88/#92 test, gated on nt: kept: existing middle segment,
   random folder at the root, absolute path under the root; still redacted: missing segment, token shape as an
   existing folder, `.env` value and part of one as an existing folder, a secret joined to an existing folder,
   another absolute path or `~` never stat'd (`_lstat` not called), the stat cap. Plus Linux tests that
   `cache\<RND>` with `cache/<RND>` existing is still redacted on POSIX (finding 2 (i)).

9. **Mutations: predictions must say where they can fail.** With findings 2 and 4 applied, mutation 1
   (normaliser keeps `\`) fails on Linux only through the new flavour-injected tests, and on the Windows loop
   through the path tests; mutation 2 (scrubber ignores `\`) fails nowhere on Linux and only in the nt "kept"
   twins on Windows. Change wanted: require the prediction to name both sides (Linux count, Windows tests), and
   to state that "zero on Linux" for mutation 2 is expected, not a finding. The revert is proved by `git diff`
   empty for the file and by the Windows clone being deleted.

10. **Inline what the executor needs from W3 (C-48).** "As in W3's audit" points to a committed file on the
    branch, which is fine, but W3's deviation matters for the counts: `CLAUDE_PROJECT_DIR` must not be set in the
    loop (with it, the in-process CLI tests wrote into the clone, 82 false failures). Change wanted: say so in
    step 1, and give the two before totals from W3 (loop 1288 tests, failures=97 errors=20; CI-style 105
    failures, 3 errors, 26 failed modules) as the baseline.

11. **The data-folder digest hashes the raw root string.** `main.build_ctx` names the data folder by
    `sha256(root)`; on Windows `C:\proj`, `c:\proj` and `C:/proj` give different folders. Change wanted: one line
    that W4 does not normalise the root before hashing (it would change POSIX digests if not nt-only, and it
    touches the #92 pairing); if the triage shows a failure from it, it is listed for W5 or the owner.

12. **Scope against W5 and PLAN.** PLAN's W4 row names scope, guard, backstop, expire, remember, written; the
    task adds enforce and secrets. enforce is fine (it calls `scope.relpath_of`). secrets is a secret-handling
    change in a lane whose plan row does not list it; with finding 2 it stays inside the owner's ruling. Change
    wanted: say in "Setup" that secrets.py is owned only for step 4's nt split, and that anything else in it is
    out of the lane. Symlinks, encodings, file modes and `make` stay W5, as written.

## Claims checked and true
- PR #88 (`fix/s8-redact-middle`) and PR #92 (`fix/s8-redact-b`) are on main as stated.
- W3's audit gives "Remaining 117", "about 90" paths and "test_s8_redact_b 22 and redact_paths 2" (24), approximate.
- `.env` values and token shapes run before the entropy pass; the password pass already refuses any token with
  `\` (`_NOT_PASSWORD_CHARS`), so step 4 cannot change it.
- The path exception's containment, cap and realpath check are as step 4 describes (`_inside_root`,
  `_exists_in_root`, `_STAT_MAX` = 1024).
