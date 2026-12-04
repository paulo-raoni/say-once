Verdict: accept with changes

Critique of `plan/s7/e2e-models/TASK.md`, written by a fresh context that did not write it.
Reviewer model: Opus 5.5 (`claude-opus-5-5`). Code read on main at 2ca42ad, read only; no
`claude -p` was run.

The task is sound in shape: the model comes from the environment, the cleanup is shared and
targeted, runs go Sonnet first and then Opus. The claims about the code are true, with one wording
gap about the root (finding 2). The weak points are item 3, which leaves room to weaken what is
proven; a cleanup that can miss silently; two concurrency holes; and the run order, which spends
Sonnet before the refactor has been smoke-tested.

## Findings

### 1. The claims about the hard-coded model and S1's cleanup are true

Evidence:
- `--model haiku` is hard-coded in all six files: `test_s1_remember.py:65`, `test_s2_scope.py:66`,
  `test_s3_failures.py:108`, `test_s4_enforce.py:72`, `test_s5_expire.py:67`,
  `test_s6_tidy.py:74`. The docstrings say the same at line 7 of each file.
- S1 cleans up by diffing listings, as the task says. `test_s1_remember.py:27-33` lists
  `~/.claude/projects` and `.../say-once-inline`. Lines 49-50 delete every new transcript folder,
  and lines 52-53 `rmtree` the whole `say-once-inline` folder if it did not exist before the run.
  With other agents running `claude -p` at the same time, both can delete their folders.
- S2 to S6 already clean up by target, but in five different ways (`test_s2_scope.py:37-58`,
  `test_s3_failures.py:84-100`, `test_s4_enforce.py:32-57`, `test_s5_expire.py:41-52`,
  `test_s6_tidy.py:41-66`). So the harness is a real merge, not new design.

Change: none. The claims hold.

### 2. The root is neither the git top-level nor the cwd. Say exactly what is hashed

Evidence: `solution/lib/say_once/main.py:60-75` (`project_root`):
1. It starts from `CLAUDE_PROJECT_DIR`, else `SAY_ONCE_PROJECT`, else `os.getcwd()`.
2. It applies `abspath`, not `realpath`.
3. It walks up to the first folder holding `.say-once/` or a `.git` entry. A `.git` file counts,
   because the check is `os.path.exists`.

`build_ctx` (`main.py:79-83`) hashes that root:
`sha256(root.encode("utf-8", "surrogateescape")).hexdigest()[:16]`, under `$CLAUDE_PLUGIN_DATA`.

For a sample made by `scripts/make-sample`, the root is the sample folder itself, because
make-sample runs `git init` there. The Claude process reports its cwd resolved, so the path to hash
is the realpath of the sample. S1 does not take the realpath (`test_s1_remember.py:40`); S2 to S6
do. The task says "the project root" but not which path that is.

Change: in item 2, replace "the project root" with: "the realpath of the sample folder. That is
the root `project_root()` finds for a make-sample folder: the nearest folder holding `.say-once/`
or `.git`. It is not `git rev-parse --show-toplevel`. Hash it with
`encode('utf-8', 'surrogateescape')`."

Add a positive check: after the scenario's first `claude -p`, assert that the computed data folder
and transcript folder both exist. Without it, a wrong hash or a wrong sanitised name makes cleanup
delete nothing and still pass, leaving folders behind with no signal.

### 3. The transcript-folder rule is narrower than Claude Code's

Evidence: the task says "every `/` and `.` turned into `-`". S2, S4 and S6 do this with
`re.sub(r"[/.]", "-", ...)`. Claude Code turns every character that is not a letter or a digit
into `-`. That is why the repo's own folder appears as `-home-raoni-projects-say-once`. The two
rules agree only while the path holds nothing but letters, digits, `/`, `.` and `-`.

Change: use `re.sub(r"[^A-Za-z0-9]", "-", realpath)`. Keep the positive existence check from
finding 2, so a mismatch fails loudly instead of leaking.

### 4. Define "check each name before deleting" as a rule the harness can test

Evidence: the task says only "Check each name before deleting". S3 is the one file that refuses to
start when its folders already exist (`test_s3_failures.py:92-93`). The others would delete a
folder that was there before them. A pid can also be reused from an earlier crashed run.

Change: the harness may delete a path only if all of these hold:
1. It equals one of the three paths computed in `setUp`.
2. Its parent is exactly the expected parent folder: `$HOME`, `<config>/projects` or
   `<config>/plugins/data/say-once-inline`.
3. Its basename is not empty and matches the expected pattern.
4. It is not a symlink.
5. It did not exist when `setUp` ran. If it did, `setUp` fails and nothing is deleted.

Register cleanup with `addCleanup` before `make-sample` runs, so a failed `setUp` still cleans up.
`tearDown` does not run when `setUp` raises.

### 5. A concurrency hole outside cleanup: S1 reads other agents' data

Evidence: `test_s1_remember.py:88-93` walks the whole `say-once-inline` folder to check that the
token is absent. While other agents run, files there can appear or vanish mid-walk. That can raise
`FileNotFoundError`, or fail S1 on a file that is not S1's.

Change: limit the walk to this run's data folder and this sample's `.say-once/`.

### 6. The config folder is not chosen consistently

Evidence: S3 uses `CLAUDE_CONFIG_DIR`, falling back to `~/.claude` (`test_s3_failures.py:27`).
The other five use `~/.claude` only. The owner's global configuration mentions a separate
`CLAUDE_CONFIG_DIR`. It is unset in this shell, but if it were set, five scenarios would look for
transcripts and clean up in the wrong tree.

Change: the harness takes the config home from `CLAUDE_CONFIG_DIR`, falling back to `~/.claude`.
It builds every path from that home: the transcript folder, the data folder, and the gate 6
listings.

### 7. Item 3 can weaken what is proven. A sharper rule for what may change

Evidence: these checks depend on the model:
- S1 checks the recall answer's wording (`test_s1_remember.py:97-99`).
- S5 checks that the model quoted "rule ended" (`test_s5_expire.py:119`) and named both paths
  (`test_s5_expire.py:130-131`).
- S3 has fallback prompts (`test_s3_failures.py:139-141`, `158-162`).
- S4 falls back to a plain-words unblock (`test_s4_enforce.py:110-112`).

"Make the check model-neutral" lets an executor delete the S5 answer checks, because the on-disk
status check still passes. That would drop the proof that the context reached Claude. It also lets
the executor add fallbacks freely. The S4 fallback already hides whether `/say-once:unblock` works
under `-p`.

Change: replace item 3's first two bullets with these rules:
- **Frozen, never edited:**
  - the person's statements: S1's statement, S2's rule, S5's `RULE`, S6's `ONE` and `TWO`, S4's
    CLI setup;
  - every check on disk: rule files, `status`, `status_reason`, `mode`, `scope`, the CLAUDE.md
    block, files left unchanged;
  - each scenario's `--allowedTools` and output format.
- **May be replaced, not removed:** a check on the model's wording. It may be replaced only by a
  check on the plugin's own output, in the transcript or the hook events, that is at least as
  specific. That means an exact `say-once:` string, for example "say-once: rule ended" in S5's
  session 2 start context, or the missing-path line in S5's session 3. The new check must be watched
  failing once, with the hook output absent, before it is trusted. Where no such plugin output
  exists (S1 recall), the check stays; widen it only with explicit alternatives, each named in the
  audit.
- **Fallback prompts:** none may be added. Any kept or changed fallback must log which path ran,
  and the audit reports the main path's result on its own. For S4, record whether the slash command
  alone worked on each model. Using the fallback means the slash path was not proven on that model.
- **Never:** a new `skip`, an `assert` turned into a log line, a regex widened with alternatives
  that were not named, or a fallback that replaces the property the scenario claims.

### 8. A check changed after a pass makes that pass stale

Evidence: the Runs section allows fixing a check after a Sonnet failure, and implicitly after an
Opus failure too. It never says what happens to runs that already passed under the old check.

Change:
- When a check changes, every model's result for that file is rerun under the new check, or marked
  stale in the results table.
- The audit table records, per run, the commit or check version it ran on.
- After one rerun, a second failure stops that file. It is recorded with its cause, with no further
  fixes, so the run budget stays bounded.

### 9. The run order spends Sonnet before the refactor has been tried

Evidence:
- The policy allows haiku "as a quick smoke only" (`plan/testing.md`, "Models for end-to-end runs",
  uncommitted on main; see finding 11).
- The harness rewrite changes all six files, and no fast test exercises it.
- The sessions add up to about 2 (S1), 3 (S2), 3 to 5 (S3), 2 to 3 (S4), 3 (S5) and 2 (S6): about
  16 to 18 `claude -p` calls per model, so 32 to 36 in total before any rerun. Some calls have a
  900-second timeout.

Change:
1. First, one haiku smoke of one cheap file (S4 or S6), only to prove the harness, its cleanup and
   the model logging. It is labelled a smoke and does not count as proving.
2. Then the six files on Sonnet, one at a time.
3. Then Opus, only on the files that passed on Sonnet. A file recorded as a plugin finding is not
   run on Opus: the finding is already proven, and an Opus run there costs money without proving
   anything new. If the owner wants it anyway, that is the owner's call.

Also say what happens if the model is unavailable or rate-limited. Stop, record it, and do not
substitute another model.

### 10. Record the model that actually ran, not just the alias

Evidence: the task says "Each scenario writes the model it used into its log line". S1 has no log
line at all, and `sonnet` and `opus` are aliases.

Change:
- Every scenario writes one stderr line, `sN e2e: model=<alias> resolved=<id>`.
- `<id>` comes from the CLI output: `modelUsage` in `--output-format json`, or the `init` event's
  `model` in stream-json (S3).
- The audit table records the resolved ID. Claude Code may also bill small side calls to haiku.
  Record the main model and note that.
- Accept only `haiku`, `sonnet`, `opus` or a full model ID in `SAY_ONCE_E2E_MODEL`, and fail early
  on anything else.

### 11. The model policy the task cites is not on main

Evidence:
- `git show main:plan/testing.md` has no "Models for end-to-end runs" section. It exists only as an
  uncommitted change in the main checkout.
- `plan/testing.md` Level 2 on main still says "It runs `claude -p --model haiku`".
- `plan/s7/` itself is untracked.

A worktree made from main therefore holds neither the policy nor the task folder.

Change:
- Either commit the policy change to main before making the worktree, or state in the task that the
  Goal section is the full policy (it already inlines it).
- Say whether the Level 2 line in `plan/testing.md` is the planner's to update. It is outside the
  executor's boundary, so the task should not leave the executor to notice a stale doc.
- Say that the executor creates `plan/s7/e2e-models/` in the worktree for the audit.

### 12. The audit is committed, which conflicts with the owner's global contract

Evidence: the task says "Audit: `plan/s7/e2e-models/audit.md`, committed with the work". The
owner's global contract says audit files are gitignored and never enter history. The repo's own
history commits audits under `plan/` (for example 166a171, "docs(plan): fix1 audit"), so the
project practice differs from the global contract. The task's conflict clause names only the
repo's CLAUDE.md. A careful executor following the global contract would skip the commit and
report it as blocked.

Change: state the project's practice in the task and its source, so the executor does not stop on
it. Or state that the global contract applies and leave the audit uncommitted.

### 13. Gate 6 invites the executor to touch what is not theirs

Evidence: "the listings ... must match ... apart from other agents' folders that you can tell are
not yours" asks the executor to classify other agents' folders. A mismatch could tempt a cleanup
that goes beyond the computed paths.

Change: make the gate positive and narrow:
- None of the computed paths from any run exist. The harness records them in the scratch folder as
  it goes.
- No `~/say-once-e2e-*-<own pid>` folder remains.
- No `claude -p` process has the executor's runs as its parent, checked by command line.
- Any other difference in the listings is reported, never deleted.

### 14. Smaller ambiguities

- How scenarios import `_harness`: `tests/` and `tests/e2e/` have no `__init__.py`. Under
  `python3 -m unittest tests.e2e.test_sN_...` the scenario files only put `tests/` on `sys.path`
  (for example `test_s1_remember.py:21`). Say how `_harness` is imported, for example by inserting
  `tests/e2e` into `sys.path` like `support`. Say that it must run on Python 3.9: no `match` and no
  `X | Y` types.
- Gate 1's "the e2e files skip": `discover -s tests` does not descend into `tests/e2e`, because it
  is not a package. So gate 1 never loads them. Add an explicit import check without
  `SAY_ONCE_E2E`, for example `python3 -B -m unittest tests.e2e.test_s1_remember ...` for all six,
  each reporting a skip.
- "With try-plugin's flags": `--allowedTools` and the output format are not try-plugin flags, and
  they differ per scenario. The harness takes them as parameters (see finding 7).
- S4: "record whether the block refusal is seen" should say where it was looked for (the
  `say-once: blocked by rule <id>` line in the transcript, `test_s4_enforce.py:101`). Say that no
  prompt may be changed to provoke an edit.
- The scratch folder path is session-specific and may not exist for the executor's session. Say
  "create it if missing".
