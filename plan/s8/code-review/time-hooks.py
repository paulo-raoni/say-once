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
