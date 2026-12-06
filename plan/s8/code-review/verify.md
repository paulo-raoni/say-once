# Verification of the code-review claims (S8)

Read-only check of each claim against `main` at `d2cad04`. Paths are under
`solution/lib/say_once/` unless stated. Walk and call counts were measured by instrumenting
`os.walk`, `gitrun.run`, `Store.list` and `secrets._read_env_values` in-process on a shallow
clone of microsoft/TypeScript (69,794 tracked files, 735 folders) with a `.env` holding a
random value.

## a. Performance: walks per event

**Verdict: the PreToolUse half is true; the PostToolUse half is partly true.**

There are two whole-tree walks that run on hooks. The env walk is
`secrets._read_env_values` (secrets.py:446). The backstop walk is `backstop._walk_project`
(backstop.py:76). The env walk is cached per process (`secrets._ENV_CACHE`). So it runs at most
once per hook, whichever module asks first. The backstop walk is never shared with it: when
both run, the tree is walked twice.

The env walk's only bound is 200 `.env` files (`_ENV_MAX_FILES`). It has no cap on folders,
files or depth. On a project with few `.env` files it is effectively unbounded. The backstop
walk stops at 5,000 folders (`MAX_FOLDERS`). It has no cap on files, so a flat folder with
60,000 files is walked whole.

Per event, measured:

- **PreToolUse (every tool, matcher `*`).** `scope.on_PreToolUse` (scope.py:512) calls
  `field_scrubber(ctx)` first. That loads the `.env` values (scope.py:477) before
  `rules_for_call` looks at a rule. So the env walk runs on every tool call: with no rules,
  with no `.say-once/` folder, and for tools that touch no file. It cost about 43 ms of the
  ~45 ms the modules took. The claim is true.
- **PostToolUse and PostToolUseFailure.** `backstop._after_tool` (backstop.py:487) walks the
  tree after Bash and after any tool that is neither in `READ_ONLY_TOOLS` nor a file tool. That
  includes Agent, Skill and MCP tools. It does not walk after Read, Grep or Glob. It does not
  walk after Write, Edit, MultiEdit or NotebookEdit unless the file is an instruction file or
  has more than one hard link. So "most PostToolUse calls" is too strong: a Read/Edit-heavy
  session walks on its Bash calls only. The walk does not depend on rules. The cost was about
  50 ms. With rules saved, `store.on_PostToolUse` also triggers one env walk after a rule file
  changes (seen once, ~43 ms).
- **UserPromptSubmit.** `expire.on_UserPromptSubmit` (expire.py:1011) builds
  `_store(ctx)`. That evaluates `env_values=_env(ctx)` (expire.py:516) before the
  `os.path.isdir(store.dir)` check. So the env walk runs on every prompt, also with no rules
  (~42 ms).
- **SessionStart.** It runs the env walk (via `expire._store`) and then the backstop walk
  (`backstop.on_SessionStart`, backstop.py:547). That is two full walks (~50 ms each), with or
  without rules.
- **Stop.** It runs the backstop walk (`backstop.on_Stop`, backstop.py:591), with or without
  rules (~50 ms).

Other walks exist but did not run on these hooks:

- `expire._index` (expire.py:608) uses `git ls-files -co` in a git repository. It falls back to
  a walk capped at 2,000 files and depth 6. It runs only when CLAUDE.md names a missing path.
- `enforce._listed_files` (enforce.py:733) runs only for `check` and `add --forbid`. It is capped
  at 5,000 files and a time limit.
- `store._count_files` (store.py:715) only walks an entry it is removing from `.say-once/`.

### Skip sets

There are four skip sets, and they differ:

| Set | Folders skipped |
|---|---|
| `secrets._ENV_SKIP_DIRS` (secrets.py:224) | .git, node_modules, .say-once, vendor, vendored, third_party, site-packages, venv, .venv, bower_components, `__pycache__` |
| `backstop.SKIP_DIRS` (backstop.py:23) | .git, node_modules, .say-once, .venv, venv, .tox, dist, build, target, vendor, `__pycache__`, .worktrees |
| `expire.SKIP_DIRS` (expire.py:43) | .git, node_modules, .say-once, .venv, venv, dist, build, target, `__pycache__`, .next |
| `enforce._SCAN_SKIP` (enforce.py:730) | .git, .say-once, node_modules. Applied as a path filter, not a prune. |

The env walk and the backstop walk cover different trees. The backstop walk records `.env`
stamps (`found.env`, backstop.py:87) to detect `.env` changes. It does that with its own skip
set, not the one used to read the values. So a `.env` under `dist/` or `build/` is read but
never stamped. A `.env` under `third_party/` or `site-packages/` is stamped but never read.

## b. Copied helpers

**Verdict: true.** `_who` gives different results.

- **`_who` has three copies** (scope.py:443, remember.py:115, failures.py:551). For a person rule
  whose `said_by_name` is "Ana", the scope copy returns `the person (Ana)`. The remember and
  failures copies return `Ana`. For a Claude rule with a name, scope returns `Claude (X)` and the
  other two return `Claude`. `add` never stores a name for Claude, so that case comes only from a
  hand-edited rule. The scope copy also feeds `enforce` through `scope._body`. So enforce and
  scope lines say "the person (Ana)", and `list`, `why`, SessionStart and failures lines say
  "Ana".
- **`_store` has three copies** (enforce.py:101, remember.py:100, expire.py:515). Store is also
  built inline in scope.py:335, failures.py:527, usage.py:70 and tidy.py (4 places). Only the
  expire copy passes `env_values`.
- **`_scrubbed` has three copies.** In scope.py:492 it uses `use_prose=False`. In
  enforce.py:77 and failures.py:561 it uses the default prose pass. Near-copies with other
  signatures exist: `remember._scrub(text, env)` and `expire._scrub(ctx, lines)`.
- **`_answer` has three copies with different signatures.** scope.py:499 always marks
  `fields_scrubbed`. enforce.py:82 has a `fields_scrubbed` flag. expire.py:543 takes a list of
  lines.
- **`SKIP_DIRS`.** Two sets have that name (backstop, expire), plus the two variants in
  section a.
- **Reads of the active rule list per hook** (measured `Store.list` calls). Each call re-reads
  and re-parses every rule file:
  - PreToolUse: 2 calls (scope and enforce), and 3 on Bash (plus failures).
  - UserPromptSubmit: 3 calls with no rules (scope 1, enforce 2). With rules it is 4 (plus
    expire).
  - SessionStart: 1 call with no rules (remember). With rules it is 5 (expire 4, remember 1).
  - PostToolUse: 1 call (enforce).
  - Stop: 0 calls.

## c. Parser, imports and cycles

**Verdict: true.**

`Parser` is defined in `main.py:40`. `remember.py:17`, `enforce.py:27` and `tidy.py:17` import
it from the dispatcher.

There are two import cycles:

1. **main and three domain modules.** `main` loads remember, enforce and tidy at run time with
   `importlib.import_module` (`main._load`, main.py:96). Each of them imports `main` at the top
   for `Parser`. It works only because `main` imports nothing of theirs at the top.
2. **remember and enforce.** `enforce` imports `remember` at the top (enforce.py:25). `remember`
   imports `enforce` inside three functions (remember.py:222, 274, 310), with the comment "lazy:
   enforce imports this module". `tidy` reaches the same cycle through `remember`.

`scope` and `failures` load `expire` at run time, but `expire` imports neither, so that is no
cycle. `secrets.own_text` (secrets.py:403) reads whatever `say_once.*` modules are in
`sys.modules`. That is a hidden coupling: what the output pass treats as the plugin's own words
depends on which modules were loaded.

Cross-module calls to private names (16 distinct names):

- backstop calls `guard._is_instructions`, `guard._resolved`, `guard._to_original` and
  `secrets._is_env_file`.
- enforce calls `remember._scrub`, `remember._split_segments`, `scope._applies`, `scope._body`,
  `scope._fixed_folders`, `scope._plain` and `scope._split_redirects`.
- remember calls `enforce._holds_secret`.
- tidy calls `remember._block_report`.
- usage calls `state._load`, `state._locked` and `state._save`.

## d. Shell splitters

**Verdict: true.** There are exactly five, and the "N of 5" comments are consistent.

1. `guard._SEGMENT_SPLIT` (guard.py:28) is a regex. It ignores quotes and splits on every
   `&`, `|`, `;` and newline. It over-splits on purpose, for the store-write search.
2. `guard._quote_aware_segments` (guard.py:506) is a character loop. It respects quotes, keeps
   text rather than tokens, and can flag piped segments.
3. `remember._split_segments` (remember.py:464) is a regex. It ignores quotes and does not split
   on a lone `&`. It finds `say-once` calls and is also used by `enforce.cli_calls`.
4. `scope.split_segments` (scope.py:205) uses shlex. It respects quotes, drops heredoc bodies
   and comments, and splits on parentheses and `;;`. On a shlex error it falls back to
   whitespace. It feeds scope and enforce (`enforce._segments` wraps it).
5. `failures.segments` (failures.py:108) uses shlex. It drops redirects, stops at a heredoc,
   does not split on parentheses, and returns None on an error.

The comment at guard.py:23 lists the other four by name, and each docstring says "N of 5". No
sixth splitter was found. `expire._SAY_ONCE_ADD` is a regex search, not a splitter.

## e. Missing modules, test hook, unused names

**Verdict: true.**

- **Tolerance for missing modules, in three places with three policies.**
  - `main._load` and `main._modules` (main.py:96, 104) return None for a missing module and skip
    any module that fails to import.
  - `scope._applies` (scope.py:323) treats any exception, a missing `expire` included, as
    "applies".
  - `failures._applies` (failures.py:531) tolerates only a missing `expire` and re-raises
    anything else.
- **`expire.subprocess`.** expire.py:24 imports subprocess only so tests can patch it ("tests
  patch expire.subprocess.run; the calls are in gitrun"). It is used in
  `tests/test_expire.py:192,195` and `tests/test_blind_b.py:227-262`. It is the same module
  object as `gitrun`'s `subprocess`, so the patch works globally.
- **`backstop._SESSION_KEYS`, `scope.READ_TOOLS` and `guard._FIND_ACTION_WORD` are unused.** A
  grep of the whole repo, tests included, finds only their definitions and their mention in
  `plan/slices.md:85-86`. One caveat: `secrets._module_strings` uses the plugin's compiled
  regexes to exclude regex sources from `own_text`. Deleting `_FIND_ACTION_WORD` removes one
  pattern from that set. It is harmless in practice.

## Optional: compile time

`bin/say-once` sets both `PYTHONDONTWRITEBYTECODE=1` and `-B`. `__pycache__/` is gitignored,
so an installed plugin has no bytecode, and every hook compiles all modules from source.

On a near-no-op hook (PostToolUse Read), the median was 94 ms without bytecode and 55 ms with
bytecode precompiled into a copy. That is about 40 ms of compile per hook, for every event.
Compiling all the sources in-process took ~36 ms.

The repo's own `lib/say_once/__pycache__` (left by the tests) did not help the timings: the
copy without a cache timed the same.

## Baseline timings

Machine: WSL2, Python 3.14.4, TypeScript shallow clone (69,794 files, 735 folders) with one
`.env`. Medians of 5 runs after one discarded warm-up, each run with a fresh session id, plugin
run through `bin/say-once` as hooks.json wires it. The table is in ms.

| Event / tool | No rules | Three rules |
|---|---:|---:|
| SessionStart | 191 | 191 |
| UserPromptSubmit | 132 | 140 |
| PreToolUse Read | 136 | 133 |
| PreToolUse Edit | 133 | 133 |
| PreToolUse Bash | 135 | 136 |
| PostToolUse Read | 89 | 91 |
| PostToolUse Edit | 89 | 89 |
| PostToolUse Bash | 141 | 140 |
| PostToolUseFailure Bash | 140 | 138 |
| Stop | 142 | 142 |

The three rules were a path rule on `src/compiler/**`, a command rule on `npm run build` and a
keyword rule on `scanner`. The ~89 ms floor is Python start-up, imports and ~40 ms of compiling.
Each tree walk adds ~45-50 ms on top.

How to reproduce:

```
git clone --depth 1 https://github.com/microsoft/TypeScript <dir>/repo
python3 plan/s8/code-review/time-hooks.py <dir>/repo [--plugin <solution folder>] [--runs 5]
```

The script is `plan/s8/code-review/time-hooks.py`, standard library only. It creates the `.env`
with a random value and adds the rules through `say-once add`. It uses its own data and config
folders and removes everything it created.

The script, verbatim:

```python
#!/usr/bin/env python3
"""Time every say-once hook event on a real project folder.

Usage: python3 time-hooks.py <project folder> [--plugin <solution folder>] [--runs 5]

Runs `bin/say-once hook <Event>` as Claude Code would (payload on stdin, CLAUDE_PROJECT_DIR and
CLAUDE_PLUGIN_DATA set, cwd at the project) and prints the median wall time in ms per event and
tool: first with no rules, then with three rules added through `say-once add`.

Each run uses a fresh session id, so no "already shown" mark from an earlier run changes the
work done. One warm-up run per case is discarded (it warms the file cache). The script adds a
.env with a random fake value and, for the second phase, a .say-once/ folder; it removes both
at the end when it created them, and removes its own data and config folders.
Plain Python 3.9 stdlib.
"""

import argparse
import json
import os
import shutil
import statistics
import subprocess
import sys
import tempfile
import time
import uuid

HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULT_PLUGIN = os.path.normpath(os.path.join(HERE, "..", "..", "..", "solution"))


def payloads(repo):
    """(label, event, payload) for every case. Paths are real files of the project."""
    target = os.path.join(repo, "src", "compiler", "parser.ts")
    if not os.path.isfile(target):  # another repository: any tracked file will do
        out = subprocess.run(["git", "-C", repo, "ls-files"], stdout=subprocess.PIPE,
                             universal_newlines=True, check=False).stdout.split("\n")
        target = os.path.join(repo, next(p for p in out if p))
    read_in = {"file_path": target}
    edit_in = {"file_path": target, "old_string": "a", "new_string": "a"}
    bash_in = {"command": "npm run build", "description": "Build the project"}
    return [
        ("SessionStart", "SessionStart", {"source": "startup"}),
        ("UserPromptSubmit", "UserPromptSubmit", {"prompt": "Fix the parser bug in the scanner"}),
        ("PreToolUse Read", "PreToolUse", {"tool_name": "Read", "tool_input": read_in}),
        ("PreToolUse Edit", "PreToolUse", {"tool_name": "Edit", "tool_input": edit_in}),
        ("PreToolUse Bash", "PreToolUse", {"tool_name": "Bash", "tool_input": bash_in}),
        ("PostToolUse Read", "PostToolUse", {"tool_name": "Read", "tool_input": read_in,
                                             "tool_response": {"type": "text"}}),
        ("PostToolUse Edit", "PostToolUse", {"tool_name": "Edit", "tool_input": edit_in,
                                             "tool_response": {"filePath": target}}),
        ("PostToolUse Bash", "PostToolUse", {"tool_name": "Bash", "tool_input": bash_in,
                                             "tool_response": {"stdout": "done", "stderr": "",
                                                               "interrupted": False}}),
        ("PostToolUseFailure Bash", "PostToolUseFailure",
         {"tool_name": "Bash", "tool_input": bash_in, "error": "Exit code 1\nbuild failed",
          "is_interrupt": False}),
        ("Stop", "Stop", {"stop_hook_active": False}),
    ]


def run_hook(exe, event, payload, env, repo):
    full = dict(payload)
    full.update({"session_id": str(uuid.uuid4()), "hook_event_name": event, "cwd": repo,
                 "transcript_path": os.path.join(env["CLAUDE_PLUGIN_DATA"], "t.jsonl")})
    data = json.dumps(full).encode("utf-8")
    began = time.perf_counter()
    proc = subprocess.run([exe, "hook", event], input=data, cwd=repo, env=env,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, check=False)
    took = (time.perf_counter() - began) * 1000.0
    if proc.stderr.strip():
        sys.stderr.write("  stderr from %s: %s\n" % (event, proc.stderr.decode("utf-8", "replace")
                                                     .strip()[:200]))
    return took


def time_all(exe, env, repo, runs):
    out = {}
    for label, event, payload in payloads(repo):
        run_hook(exe, event, payload, env, repo)  # warm-up, not counted
        out[label] = statistics.median(run_hook(exe, event, payload, env, repo)
                                       for _ in range(runs))
    return out


def add_rules(exe, env, repo):
    rules = [
        ["--text", "Keep parser changes behind a flag", "--why", "release safety",
         "--quote", "parser changes go behind a flag", "--by", "person",
         "--path", "src/compiler/**"],
        ["--text", "Run the build with hereby, not npm run build", "--why", "npm script is slow",
         "--quote", "use hereby", "--by", "person", "--command", "npm run build"],
        ["--text", "Ask before touching the scanner", "--why", "owned by another team",
         "--quote", "ask me first about the scanner", "--by", "person", "--keyword", "scanner"],
    ]
    for args in rules:
        proc = subprocess.run([exe, "add"] + args, cwd=repo, env=env, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, check=False)
        if proc.returncode != 0:
            raise SystemExit("say-once add failed: %s" % proc.stderr.decode("utf-8", "replace"))


def main(argv):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("repo")
    ap.add_argument("--plugin", default=DEFAULT_PLUGIN)
    ap.add_argument("--runs", type=int, default=5)
    a = ap.parse_args(argv)
    repo = os.path.realpath(a.repo)
    exe = os.path.join(os.path.realpath(a.plugin), "bin", "say-once")
    env_file = os.path.join(repo, ".env")
    store_dir = os.path.join(repo, ".say-once")
    made_env = not os.path.exists(env_file)
    made_store = not os.path.exists(store_dir)
    work = tempfile.mkdtemp(prefix="say-once-timing-", dir=os.path.dirname(repo))
    try:
        if made_env:
            with open(env_file, "w") as f:  # a fake value built at runtime, never a literal
                f.write("API_TOKEN=%s\n" % os.urandom(18).hex())
        env = {k: v for k, v in os.environ.items()
               if not k.startswith(("CLAUDE", "SAY_ONCE"))}
        os.makedirs(os.path.join(work, "data"))
        os.makedirs(os.path.join(work, "config"))
        env.update({"CLAUDE_PROJECT_DIR": repo, "CLAUDE_PLUGIN_DATA": os.path.join(work, "data"),
                    "CLAUDE_CONFIG_DIR": os.path.join(work, "config")})
        none = time_all(exe, env, repo, a.runs)
        add_rules(exe, env, repo)
        three = time_all(exe, env, repo, a.runs)
        print("median ms of %d runs (one warm-up discarded), project %s" % (a.runs, repo))
        print("%-26s %10s %12s" % ("event / tool", "no rules", "three rules"))
        for label in none:
            print("%-26s %10.0f %12.0f" % (label, none[label], three[label]))
    finally:
        shutil.rmtree(work, ignore_errors=True)
        if made_env and os.path.exists(env_file):
            os.remove(env_file)
        if made_store and os.path.isdir(store_dir):
            shutil.rmtree(store_dir)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
```
