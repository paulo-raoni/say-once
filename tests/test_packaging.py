"""The wrapper, the hooks file, the manifests, the sample helper and Python 3.9 syntax."""

import ast
import json
import os
import shutil
import subprocess
import tempfile
import unittest

import support
from support import BIN, REPO, SOLUTION, clean_env

# No SessionEnd: say-once keeps no prompt words for a session to settle (ADR 0026).
EVENTS = ("SessionStart", "UserPromptSubmit", "PreToolUse", "PostToolUse",
          "PostToolUseFailure", "Stop")


def python_files():
    for top in (os.path.join(SOLUTION, "lib"), os.path.join(REPO, "tests")):
        for dirpath, _, files in os.walk(top):
            for name in files:
                if name.endswith(".py"):
                    yield os.path.join(dirpath, name)


class Wrapper(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="say-once-wrap-")
        # A PATH with the tools the wrapper needs, and no python3.
        self.bin = os.path.join(self.tmp, "bin")
        os.makedirs(self.bin)
        for tool in ("dirname", "uname"):
            support.fake_tool(self.bin, tool)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_without_python(self, *args):
        return subprocess.run(support.wrapper_argv(*args, sh="/bin/sh"), stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              universal_newlines=True, env={"PATH": self.bin, "SAY_ONCE_TEST_ONLY_NO_FIXED_PYTHON_PATHS": "1"}, cwd=self.tmp)

    def test_no_python_session_start(self):
        r = self.run_without_python("hook", "SessionStart")
        self.assertEqual(r.returncode, 0)
        out = json.loads(r.stdout)
        self.assertEqual(out["hookSpecificOutput"]["additionalContext"],
                         "say-once is off: Python 3.9+ not found")

    def test_no_python_everything_else_silent(self):
        for args in (("hook", "PreToolUse"), ("hook", "Stop"), ("list",), ()):
            r = self.run_without_python(*args)
            self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""))

    def test_executable_and_posix(self):
        self.assertTrue(os.access(BIN, os.X_OK))
        with open(BIN) as f:
            src = f.read()
        self.assertTrue(src.startswith("#!/bin/sh\n"))
        for bad in ("readlink -f", "sed -i", "date -d", "grep -P", "[[", "local "):
            self.assertNotIn(bad, src)

    def test_runs_from_path_without_plugin_root(self):
        env = clean_env(PATH=os.path.dirname(BIN) + os.pathsep + os.environ["PATH"])
        r = subprocess.run(support.command_argv("say-once --help"), cwd=self.tmp, env=env,
                           stdout=subprocess.PIPE, universal_newlines=True)
        self.assertIn("add", r.stdout)

    def test_no_bytecode_written(self):
        subprocess.run(support.wrapper_argv("--help"), stdout=subprocess.DEVNULL, env=clean_env())
        found = [d for d, _, _ in os.walk(SOLUTION) if os.path.basename(d) == "__pycache__"]
        self.assertEqual(found, [])


class Files(unittest.TestCase):
    def test_hooks_json(self):
        with open(os.path.join(SOLUTION, "hooks", "hooks.json")) as f:
            hooks = json.load(f)["hooks"]
        self.assertEqual(sorted(hooks), sorted(EVENTS))
        for event in EVENTS:
            (entry,) = hooks[event]
            # Gap 8: the tools each event acts on, not "*" (tests/test_fix_matchers.py).
            if event == "PreToolUse":
                self.assertEqual(entry["matcher"], "Bash|Write|Edit|MultiEdit|NotebookEdit|Read|Glob|Grep")
            elif event.startswith("PostToolUse"):
                # Review finding 8: every tool but the read-only ones (tests/test_review_matchers.py).
                self.assertEqual(entry["matcher"], "^(?!(?:Read|Grep|Glob|WebFetch|WebSearch|TodoWrite|"
                                 "ToolSearch|AskUserQuestion|TaskList|TaskGet|TaskOutput|NotebookRead|"
                                 "ExitPlanMode|EnterPlanMode|BashOutput)$).*")
            (cmd,) = entry["hooks"]
            # The one-line sh and PowerShell polyglot: docs/adr/0018-hooks-polyglot-line.md.
            self.assertEqual(cmd["command"], 'set x `# <#` ; "${CLAUDE_PLUGIN_ROOT}/bin/say-once" hook '
                             + event + ' #> ; exit 0')

    def test_manifests(self):
        with open(os.path.join(SOLUTION, ".claude-plugin", "plugin.json")) as f:
            plugin = json.load(f)
        self.assertEqual((plugin["name"], plugin["license"], plugin["author"]["name"]),
                         ("say-once", "MIT", "paulo-raoni"))
        with open(os.path.join(REPO, ".claude-plugin", "marketplace.json")) as f:
            market = json.load(f)
        self.assertEqual(market["name"], "say-once")
        self.assertEqual(market["owner"]["name"], "paulo-raoni")
        self.assertEqual(market["plugins"][0]["name"], "say-once")

    def test_python39_syntax(self):
        for path in python_files():
            with self.subTest(path=os.path.relpath(path, REPO)):
                with open(path, encoding="utf-8") as f:
                    src = f.read()
                tree = ast.parse(src, feature_version=(3, 9))
                for node in ast.walk(tree):
                    self.assertFalse(type(node).__name__ == "Match")
                    if isinstance(node, ast.keyword):
                        self.assertNotEqual(node.arg, "strict")
                    for ann in (getattr(node, "annotation", None), getattr(node, "returns", None)):
                        if ann is not None:
                            self.assertNotIsInstance(ann, ast.BinOp)


@unittest.skipUnless(shutil.which("git") and shutil.which("make"), "needs git and make")
class MakeSample(unittest.TestCase):
    SCRIPT = os.path.join(REPO, "scripts", "make-sample")

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="say-once-sample-")

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_it(self, target):
        # On Windows the script is a shell script: it runs through Git Bash, with the native path.
        argv = ([self.SCRIPT, target] if os.name != "nt"
                else [support._git_bash(), self.SCRIPT.replace("\\", "/"), target])
        return subprocess.run(argv, cwd=self.tmp, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, universal_newlines=True,
                              env=clean_env(GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@localhost",
                                            GIT_COMMITTER_NAME="t",
                                            GIT_COMMITTER_EMAIL="t@localhost"))

    def test_makes_a_repo(self):
        target = os.path.join(self.tmp, "app")
        r = self.run_it(target)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(os.path.isfile(os.path.join(target, ".env")))
        self.assertFalse(os.path.exists(os.path.join(target, "env.fixture")))
        self.assertTrue(os.path.isdir(os.path.join(target, ".git")))
        log = subprocess.run(["git", "-C", target, "log", "--oneline"], stdout=subprocess.PIPE,
                             universal_newlines=True).stdout
        self.assertEqual(len(log.splitlines()), 1)
        tracked = subprocess.run(["git", "-C", target, "ls-files"], stdout=subprocess.PIPE,
                                 universal_newlines=True).stdout.split()
        self.assertNotIn(".env", tracked)
        test = subprocess.run(["make", "-s", "test"], cwd=target, stdout=subprocess.PIPE,
                              stderr=subprocess.STDOUT, universal_newlines=True,
                              env=clean_env(PYTHONDONTWRITEBYTECODE="1"))
        self.assertEqual(test.returncode, 0, test.stdout)

    def test_refusals(self):
        for target in (os.path.join(REPO, "sample"),
                       os.path.join(self.tmp, "claude-1000", "s", "scratchpad", "x"),
                       os.path.join(self.tmp, ".artifact-work", "x")):
            os.makedirs(os.path.dirname(target), exist_ok=True)
            with self.subTest(target=target):
                self.assertEqual(self.run_it(target).returncode, 2)
                self.assertFalse(os.path.exists(target))
        shutil.rmtree(os.path.join(self.tmp, "claude-1000"))


if __name__ == "__main__":
    unittest.main()
