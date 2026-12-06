# Random-looking path segments and the secret scrubber: investigation

Investigator: a fresh read-only context, model Opus 5.5, 2026-12-06, on `main` at 934ca27.
Nothing in the repository was changed except this file. The runs used a scratch project at
`<scratchpad>/var/folders/q2/p1t6rgxj5fj32g1dc7dmd49r0000gn/T/proj` (a 30-character random
segment in the project root) holding a folder `cache/k8f3j2m9x7q4w1z6v5b0n3h8t2y7r4/notes.txt`
(a 30-character random segment inside the project), with `CLAUDE_PLUGIN_DATA` in the scratchpad.
A control project with `cache/gen/` in place of the random folder was run the same way. Both were
deleted afterwards.

## Verdict

**Stored too.** Every path field of a saved rule (`--path` scopes, `--anchor`, `--until-path-exists`,
`--until-path-absent`, the `--forbid` check glob, `--command`, `--fails`) is scrubbed with the
entropy step before it is written to `.say-once/rules/*.json`, so a random-looking segment is
stored as `[secret]`. The stored rule then never matches: the scope and the check never fire, the
anchor is silently ignored, and an `--until-path-absent` rule ends at the next session start.
Auto anchors and written rules (CLAUDE.md lines) are not stored redacted; they are dropped.

The per-person data folder is not affected: its name, the session files and the backstop state
all use the raw path or hashes of it.

What matters is where the random segment sits. A macOS temp folder above the project root
(`/var/folders/q2/<random>/T/proj`) only hurts display, because rule paths are stored relative
to the root. The one exception is a path the person or Claude passes as an absolute path, which
is stored redacted (finding 1c). A random segment inside the project breaks the stored rules.
Examples are a content-hashed cache or build folder, a UUID-named fixture folder, or a project
checked out under such a folder whose rules use absolute paths.

## Findings

### 1. What is stored, and whether it is scrubbed first

**1a. Rule path fields: scrubbed with entropy, stored redacted.**
`store._scrub_free_text` (solution/lib/say_once/store.py:219-246) runs `secrets.scrub` (entropy on
by default) over `scope.paths`, `scope.commands`, `scope.keywords`, `fails`, `anchors`,
`until.path_exists`, `until.path_absent`, `until.text`, `until.branch.name` and `check.glob/prefix/forbid`.
`Store._write` (store.py:429-437) calls `scrub_record` on every add and every update. The `add`
command passes `--path`, `--anchor`, `--until-path-*` and `--forbid` through unchanged
(remember.py:276-330).
Run: the stored records were:
- `scope.paths: ['cache/[secret]/**']`, `anchors: ['cache/[secret]/notes.txt']`
- `until: {'path_absent': 'cache/[secret]/notes.txt'}`
- `check: {'glob': 'cache/[secret]/', 'forbid': 'TODO'}`
- each `add` printed "secrets removed before saving (high-entropy string): stored as [secret]."

**1b. Re-scrub on every update and rescan.** `store.update` goes through `_write`, so every later
change re-scrubs all fields: strike, why, a status change to stale or expired, supersede. So does
`_rescan_file` (store.py:628-660, `use_entropy=True`). This matters for any fix: a field kept
because its path exists today is judged again when the rule is next updated. For an anchor that
is exactly when the path is gone (finding 4).

**1c. Absolute paths under a random root are also redacted.** With `--anchor` and
`--until-path-absent` given as the absolute path to `README.md` in the random-root project, both
were stored as `.../var/folders/q2/[secret]/T/proj/README.md`.

**1d. Auto anchors: dropped, not stored.** `remember.auto_anchors` (remember.py:39-63) skips any
token the scrubber would change (remember.py:57-58). Run: the rule "Read
cache/k8f3.../notes.txt before touching the build" was saved with `anchors: []`, even though the
file exists. An absolute path in the text is first turned into a project-relative path
(`expire.path_token`, expire.py:898-903), so a random segment only in the root does not drop it.

**1e. Written rules (CLAUDE.md lines): dropped.** `written.extract_line` (written.py:252-264)
returns None when `enforce.holds_secret` (enforce.py:947-950) finds the scrubber changes the glob.
Run: ``- Never edit `cache/gen/notes.txt`.`` gives `{'tool': 'Edit', 'glob': 'cache/gen/notes.txt'}`.
The same line with the random folder gives `None`, so no rule is enforced. The written rule's id
is a hash of the scrubbed line (written.py:292-297). That hash is stable, so it does no harm.

**1f. Data folder name: not affected.** `main.build_ctx` (main.py:62-65) hashes the raw root with
sha256. Run: the data folder `308f57313ebb0aa0` was created normally.

**1g. Session files: not affected.** `state._check` (state.py:83-104) allows only ids, counters
and strings of 64 characters or fewer, and every caller stores rule ids or digests. Failure
signatures are scrubbed and then hashed (failures.py:289, 605). Two different random paths
therefore give the same signature. That is harmless.

**1h. Backstop baselines: not affected.** `backstop.Book` stores the raw path and HMAC digests of
the raw path (backstop.py:334-338, 379-410). The session baseline `bs_base` holds those digests
(backstop.py:716). Run: no `[secret]` appeared anywhere in the data folder.

**1i. Tidy:** the only `scrub` call is `Quoter` (tidy.py:262-270), which is display only. Tidy
stores only a rule id in the session state (tidy.py:471).

### 2. Matching after storage: what breaks

Each case was run, and the control project gave the opposite result.

| Stored field | Effect | Seriousness |
|---|---|---|
| `until.path_absent` | `_rel_exists(root, "cache/[secret]/notes.txt")` is false (expire.py:449-452, 469-471), so at the very next SessionStart the rule **ended**: "rule ended: ... (cache/[secret]/notes.txt is gone)", status `expired`. | **High**: a live rule is retired silently while the file is still there. |
| `until.path_exists` | Never true, so the rule never ends by itself (expire.py:465-467). Read from the code, not run. | Medium |
| `scope.paths` | `glob_match` escapes `[`, so `cache/[secret]/**` matches nothing. Run: a Read and a Write under the folder got no context and no refusal. In the control, the Write was denied with "the rule for `cache/gen/`". | **High**: a scoped rule is dead. |
| `check.glob` (`--forbid`) | Same: the Write that adds `TODO` under the folder was not refused. In the control it was refused. | **High**: a block or check rule is dead, even though `add` said "backed by a check". |
| `anchors` | `_anchors` skips any anchor holding `*?[` as a glob (expire.py:771-772), and `[secret]` holds `[`. Run: no "talks about ... which no longer exists" line. In the control it was printed. | Medium: no false stale, but anchor protection is lost without a word. |
| `scope.commands`, `fails` | Stored with `[secret]`, so a command prefix holding the random path cannot match. Read from the code (store.py:229-231), not run. | Medium |
| auto anchors / written rules | Dropped (1d, 1e): no anchor, and no enforcement of a CLAUDE.md line about that folder. | Medium |

The guard also refuses an honest instruction line. A Write to CLAUDE.md of "- Read
cache/<random>/notes.txt before the build." was **denied** ("this would put a secret (high-entropy
string) into CLAUDE.md"; guard.py:240-262). When the same line was written by shell, the
backstop flagged it at PostToolUse. The `add` output also tells Claude to copy the managed block
"exactly as printed, marks included". So `[secret]` ends up in the project's CLAUDE.md, which is
persistent text.

### 3. What is display only

- `status`: "Project root: .../var/folders/q2/[secret]/T/proj" and "Rules folder: ..." (run).
  These go through `remember.say` (remember.py:213-220).
- Backstop lines: `_shown` scrubs the path it prints (backstop.py:455-467).
- Refusals and context: every hook string is scrubbed in `main.build_output` (main.py:111-119),
  plus the field scrubbers in `scope.field_scrubber` (scope.py:566-575), enforce, written and usage.
- Tidy quotes (tidy.py:262-270), the store tamper report (store.py:947) and `expire._scrub`
  (expire.py:591-594).
- Rule text and why: stored redacted, but only shown to people and to Claude, never matched.
  It is a stored loss of meaning, not a matching break.

For a project whose only random segment is in its root (the macOS temp case), with relative rule
paths, the effect is display only: status, backstop lines and context show `[secret]` where the
root is printed.

### 4. The fix the owner's rule implies

**Where it goes.** In `secrets._entropic_run` (secrets.py:446-457), the path-shape branch. Today
`_redacted(seg)` (secrets.py:442-443) is `_looks_entropic(seg) and not _is_commit(seg)`. The
exception follows the commit-hash pattern: `_redacted(seg)` becomes "entropic and not a commit
and not an existing path prefix". It is decided only for segments that already look entropic,
so ordinary text costs nothing.

**The .env and token-shape part of the rule already holds by order.** `_scrub_once`
(secrets.py:898-981) runs `.env` values, `_TOKENS`, assignments, prose and flags before the
entropy pass. A folder named with a `.env` value or a `ghp_...` token is already `[secret]`
before the existence check sees it. The new check should still reuse `_env_collides`
(secrets.py:387-393), as `_is_commit` does, against a `.env` value of 7 or more characters inside
the segment.

**How a segment is known to be a path segment.** The run is already split on `/` when it "has path
shape" (secrets.py:281-282, 449-452). But `_ENTROPIC` (secrets.py:283) stops at `.`, `~`, spaces
and quotes, so the run alone is not the full path:
- `cache/<x>/notes.txt` gives the run `cache/<x>/notes`.
- `/Users/me/my.app/<x>` gives the run `app/<x>`.
- `~/<x>` gives the run `/<x>`, with `before == "~"`.

The fix must take the whole whitespace- or quote-delimited token around the match from the
`text` that `ent()` sees (it already reads `text[m.start() - 1]`). It then checks the prefix up
to and including the entropic segment, resolved like this:
- an absolute path as it is;
- `~` against the home folder;
- anything else against the project root that `set_project_root` already records (`_GIT["root"]`).

With no root set (unit tests, library callers), relative paths stay redacted, the same rule as
commit hashes. A glob before the segment (`*/x`) cannot be checked and stays redacted.

**Callers that pass paths.**
- Hooks and commands set the root (main.py, via `set_project_root`), so all of these benefit
  without change: `store._scrub_free_text`, `remember.auto_anchors`, `written.extract_line` via
  `enforce.holds_secret`, the guard's `judge_text`, backstop `_shown` and `judge_file`, `status`,
  and `build_output`.
- The guard's entropy pass runs on `_normalise_ids(text)` with `()` as the env (guard.py:254-255).
  The existence check must use the original segment. It should be unaffected unless the
  normalisation rewrites hex or UUID runs inside a path: check this in the tests.

**Cost.**
- One `os.lstat` per entropic path prefix, and only when an entropic segment is found. That is
  zero calls for normal text and one or two for a path like the macOS temp folder.
- Cache the answers per hook, like `_GIT["cache"]`, and cap the calls (for example 16 per hook)
  so that a pasted log full of hashes cannot turn into hundreds of stats.
- A stat on a hung network mount can block. Use `lstat` on the prefix and the same time budget
  as git.

**A gap for stored fields (decision for the owner).** By the rule as stated, a stored path is
kept only while it exists, and every `store.update` re-scrubs (1b). An anchor or
`until_path_absent` whose folder is later removed is redacted at the next update, and
`_anchors` itself calls `store.update(status=stale)` when the path is gone (expire.py:779-781).
So the stale status gets written with the anchor already redacted, and the rule can never
reactivate (expire.py:763-764 needs every anchor to exist). An `until_path_exists` naming a
random folder that does not exist yet is redacted at intake. The fix needs one more
step: judge stored path fields with the existence exception at intake, and on a later re-scrub
leave a path field that has not changed out of the entropy step. It would still go through the
`.env` and token passes. That extends the owner's rule, so it is a question for the owner, not
something settled here.

**Risks.**
- A real secret used as a folder or file name (a per-token cache folder, `mkdir "$TOKEN"`) that
  is neither a `.env` value nor a known token shape would now be shown and stored. The
  existence test lowers the bar only for paths that are on disk.
- A token in the text that happens to share an existing path prefix is kept. That needs the
  path to exist, so an attacker who could create it could already read it.
- Relative-path ambiguity: a Bash command's relative path is relative to its cwd, not the root.
  If it is resolved against the root only, a path that exists may still be redacted, which errs
  on the safe side.
- Backstop baselines hash the scrubbed spans, so changing what is redacted changes the hit keys
  once. Lines that were flagged before no longer exist, which is the intended effect.

### 5. Estimate

- **Display only** (the existence exception in secrets.py for absolute, `~` and root-relative
  paths, with token reconstruction, a stat cache and cap, and unit tests including a failing
  case for each resolution form, a planted `.env` value as a folder name and a token-shaped
  folder name): **about 0.5 to 1 day.** Because display and storage share one scrubber, this
  also fixes intake for paths that exist when the rule is saved.
- **The stored case done properly** (the above, plus re-scrub stability so that a path field
  survives its folder's removal on update and rescan, and end-to-end hook tests for scope, check,
  anchor going stale and reactivating, `until_path_absent`, auto anchors and written rules in a
  project with a random folder, plus mutation checks): **about 2 to 3 days in total.** This
  depends on the owner's answer to the stored-field question in finding 4.
