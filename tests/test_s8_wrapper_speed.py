"""bin/say-once starts Python once per call; a too-old Python is handed back, not probed first.

ADR 0019. Every subprocess has a timeout: a broken skip list is an exec loop, not a failure.
Tests that pin today's behaviour (too-old output, stdin, Darwin fall-through) pass on the old
wrapper too; the launch-count tests and the "crashes on start" test only pass on the new one.
"""

import ast
import json
import os
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

import support
from support import BIN, LIB, SOLUTION

ENTRY = os.path.join(LIB, "say_once_run.py")
OFF = "say-once is off: Python 3.9+ not found"

SKIP_ON_WINDOWS = unittest.skipIf(
    os.name == "nt", "the POSIX hand-back (execv, ADR 0019) and /bin/sh; Windows runs candidates "
    "as children and is covered by test_s8_win_wrapper")

STATUS_OFF = "say-once is off: Python 3.9+ not found. See Troubleshooting in the README.\n"
SYSTEM = "/usr/bin:/bin"

# A python3 that reports 3.8 through sys.version_info, for the -c form and for the script form
# (-s -E -X pycache_prefix=<dir> <entry> args, or -B), so the entry's own check is what rejects it. It logs each start.
FAKE_38 = """#!%(py)s
import os, runpy, sys
log = os.environ.get("FAKE_LOG")
if log:
    with open(log, "a") as f:
        f.write("fake38\\n")
sys.version_info = (3, 8, 0, "final", 0)
args = sys.argv[1:]
while args and args[0] in ("-s", "-E", "-B", "-X"):
    args = args[2:] if args[0] == "-X" else args[1:]
if args and args[0] == "-c":
    sys.argv = ["-c"] + args[2:]
    exec(args[1])
else:
    sys.argv = args
    runpy.run_path(args[0], run_name="__main__")
"""

# A python3 that logs each start, then becomes the real interpreter.
SHIM = """#!/bin/sh
echo "${SHIM_NAME:-shim}" >> "$SHIM_LOG"
exec "%(py)s" "$@"
"""


def script(path, text):
    with open(path, "w") as f:
        f.write(text)
    os.chmod(path, os.stat(path).st_mode | stat.S_IXUSR)
    return path


def run(argv, tmp, stdin="", timeout=20, **env):
    e = {"PATH": SYSTEM, "SAY_ONCE_TEST_ONLY_NO_FIXED_PYTHON_PATHS": "1", "HOME": tmp,
         "PYTHONDONTWRITEBYTECODE": "1"}
    e.update(env)
    return subprocess.run(argv, input=stdin, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                          universal_newlines=True, env=e, cwd=tmp, timeout=timeout)


@SKIP_ON_WINDOWS
class Base(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="say-once-wspeed-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.fakebin = os.path.join(self.tmp, "fakebin")
        os.makedirs(self.fakebin)
        self.log = os.path.join(self.tmp, "log")

    def lines(self):
        if not os.path.exists(self.log):
            return []
        with open(self.log) as f:
            return f.read().split()

    def fake38(self, path):
        return script(path, FAKE_38 % {"py": sys.executable})

    def shim(self, path, name="shim"):
        # The shim names SHIM_NAME in the log, so the order of starts is visible.
        text = (SHIM % {"py": sys.executable}).replace("${SHIM_NAME:-shim}", name)
        return script(path, text)


class TooOldLinux(Base):
    """A python3 on PATH that is 3.8: SessionStart and status give the off output, exit 0."""

    def setUp(self):
        super().setUp()
        self.fake38(os.path.join(self.fakebin, "python3"))
        self.path = self.fakebin + ":" + SYSTEM

    def test_session_start_off(self):
        r = run(["/bin/sh", BIN, "hook", "SessionStart"], self.tmp, PATH=self.path)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"], OFF)
        self.assertEqual(r.stdout.count("\n"), 1)

    def test_status_off(self):
        r = run(["/bin/sh", BIN, "status"], self.tmp, PATH=self.path)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout, STATUS_OFF)

    def test_other_hook_silent(self):
        r = run(["/bin/sh", BIN, "hook", "PreToolUse"], self.tmp, stdin="{}", PATH=self.path)
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_started_once_then_off(self):
        run(["/bin/sh", BIN, "hook", "SessionStart"], self.tmp, PATH=self.path,
            FAKE_LOG=self.log)
        # Once for the wrapper's run of the entry; the hand-back does not start it again.
        self.assertEqual(self.lines(), ["fake38"])

    def test_hand_back_does_not_leak_variables(self):
        r = run(["/bin/sh", BIN, "hook", "SessionStart"], self.tmp, PATH=self.path)
        self.assertNotIn("INTERNAL", r.stdout + r.stderr)


class CrashesOnStart(Base):
    def test_crash_before_entry_reaches_the_caller(self):
        # Revision 1 of plan/s8/wrapper-speed/TASK.md: an executable python3 that crashes before
        # the entry runs is no longer skipped; its exit code reaches the caller (hooks.json ends
        # in `; exit 0`). This pins the new behaviour: the old wrapper printed the off line, exit 0.
        script(os.path.join(self.fakebin, "python3"), "#!/bin/sh\nexit 1\n")
        r = run(["/bin/sh", BIN, "hook", "SessionStart"], self.tmp,
                PATH=self.fakebin + ":" + SYSTEM)
        self.assertEqual(r.returncode, 1)
        self.assertEqual(r.stdout, "")


class LaunchCount(Base):
    def test_normal_path_starts_python_once(self):
        self.shim(os.path.join(self.fakebin, "python3"))
        r = run([BIN, "hook", "PreToolUse"], self.tmp, stdin=json.dumps(
            {"session_id": "s", "hook_event_name": "PreToolUse", "cwd": self.tmp,
             "tool_name": "Bash", "tool_input": {"command": "ls"}}),
            PATH=self.fakebin + ":" + SYSTEM, SHIM_LOG=self.log,
            CLAUDE_PROJECT_DIR=self.tmp, CLAUDE_PLUGIN_DATA=os.path.join(self.tmp, "d"))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.lines(), ["shim"])

    def test_status_starts_python_once(self):
        self.shim(os.path.join(self.fakebin, "python3"))
        run([BIN, "status"], self.tmp, PATH=self.fakebin + ":" + SYSTEM, SHIM_LOG=self.log,
            SAY_ONCE_PROJECT=self.tmp)
        self.assertEqual(self.lines(), ["shim"])


class StdinReaches(Base):
    def test_stdin_reaches_the_hook_across_the_hand_back(self):
        # A deny depends on the payload on stdin; the old python3 on PATH is skipped, the real
        # one is not on PATH, so use Darwin-free fall-through: fake first, none after -> off.
        # With a good python3 only, the same payload must give the same answer as a direct run.
        proj = os.path.join(self.tmp, "proj")
        os.makedirs(os.path.join(proj, ".git"))
        os.makedirs(os.path.join(proj, ".say-once"))
        payload = json.dumps({"session_id": "s", "hook_event_name": "PreToolUse", "cwd": proj,
                              "tool_name": "Bash",
                              "tool_input": {"command": "rm -rf .say-once"}})
        env = dict(CLAUDE_PROJECT_DIR=proj, CLAUDE_PLUGIN_DATA=os.path.join(self.tmp, "d"))
        os.symlink(sys.executable, os.path.join(self.fakebin, "python3"))
        r = run([BIN, "hook", "PreToolUse"], self.tmp, stdin=payload,
                PATH=self.fakebin + ":" + SYSTEM, **env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("deny", r.stdout)


class DarwinCopy(Base):
    """The Darwin branch, on a test-only copy of the wrapper with the four absolute paths replaced
    (no test seam in shipped code), `lib/` beside it as a symlink, and a `uname` stub."""

    def setUp(self):
        super().setUp()
        self.fixed = {n: os.path.join(self.tmp, "fixed", n) for n in
                      ("brew", "local", "usrbin", "xcode")}
        os.makedirs(os.path.join(self.tmp, "fixed"))
        os.makedirs(os.path.join(self.tmp, "plugin", "bin"))
        os.symlink(LIB, os.path.join(self.tmp, "plugin", "lib"))
        with open(BIN) as f:
            text = f.read()
        for old, new in (("/opt/homebrew/bin/python3", self.fixed["brew"]),
                         ("/usr/local/bin/python3", self.fixed["local"]),
                         ("/usr/bin/python3", self.fixed["usrbin"]),
                         ("/usr/bin/xcode-select", self.fixed["xcode"])):
            self.assertIn(old, text)
            text = text.replace(old, new)
        self.copy = script(os.path.join(self.tmp, "plugin", "bin", "say-once"), text)
        script(os.path.join(self.fakebin, "uname"), "#!/bin/sh\necho Darwin\n")
        self.path = self.fakebin + ":" + SYSTEM

    def darwin(self, *argv, stdin=""):
        e = {"PYTHONDONTWRITEBYTECODE": "1", "PATH": self.path, "SHIM_LOG": self.log, "FAKE_LOG": self.log, "HOME": self.tmp,
             "CLAUDE_PROJECT_DIR": self.tmp, "CLAUDE_PLUGIN_DATA": os.path.join(self.tmp, "d")}
        return subprocess.run(["/bin/sh", self.copy] + list(argv), input=stdin,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              universal_newlines=True, env=e, cwd=self.tmp, timeout=20)

    def xcode_ok(self):
        script(self.fixed["xcode"], "#!/bin/sh\nexit 0\n")

    def test_too_old_first_falls_through_to_second(self):
        self.fake38(self.fixed["brew"])
        self.shim(self.fixed["local"], "second")
        proj = os.path.join(self.tmp, "proj")
        os.makedirs(os.path.join(proj, ".git"))
        os.makedirs(os.path.join(proj, ".say-once"))
        payload = json.dumps({"session_id": "s", "hook_event_name": "PreToolUse", "cwd": proj,
                              "tool_name": "Bash",
                              "tool_input": {"command": "rm -rf .say-once"}})
        e = {"PYTHONDONTWRITEBYTECODE": "1", "PATH": self.path, "SHIM_LOG": self.log, "FAKE_LOG": self.log, "HOME": self.tmp,
             "CLAUDE_PROJECT_DIR": proj, "CLAUDE_PLUGIN_DATA": os.path.join(self.tmp, "d")}
        r = subprocess.run(["/bin/sh", self.copy, "hook", "PreToolUse"], input=payload,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           universal_newlines=True, env=e, cwd=self.tmp, timeout=20)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("deny", r.stdout)  # stdin crossed the hand-back unchanged
        # The log shows the order: the too-old one started, then the second, which ran say-once.
        self.assertEqual(self.lines()[0], "fake38")
        self.assertEqual(self.lines()[-1], "second")

    def test_both_fixed_too_old_no_xcode_gives_off(self):
        self.fake38(self.fixed["brew"])
        self.fake38(self.fixed["local"])
        self.shim(self.fixed["usrbin"], "usrbin")  # never touched: no xcode-select
        r = self.darwin("hook", "SessionStart")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"], OFF)
        self.assertNotIn("usrbin", self.lines())

    def test_status_when_all_too_old(self):
        self.fake38(self.fixed["brew"])
        self.fake38(self.fixed["local"])
        self.xcode_ok()
        self.fake38(self.fixed["usrbin"])
        r = self.darwin("status")
        self.assertEqual((r.returncode, r.stdout), (0, STATUS_OFF))

    def test_shim_untouched_when_xcode_select_fails(self):
        self.shim(self.fixed["usrbin"], "usrbin")
        script(self.fixed["xcode"], "#!/bin/sh\nexit 1\n")
        r = self.darwin("hook", "SessionStart")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.lines(), [])
        self.assertIn(OFF, r.stdout)

    def test_third_candidate_used_with_xcode(self):
        self.fake38(self.fixed["brew"])
        self.xcode_ok()
        self.shim(self.fixed["usrbin"], "usrbin")
        r = self.darwin("status")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotEqual(r.stdout, STATUS_OFF)
        self.assertEqual(self.lines()[-1], "usrbin")


class Entry(Base):
    def source(self):
        with open(ENTRY) as f:
            return f.read()

    def test_version_check_comes_first(self):
        tree = ast.parse(self.source())
        body = list(tree.body)
        if body and isinstance(body[0], ast.Expr) and isinstance(
                getattr(body[0], "value", None), ast.Constant):
            body = body[1:]  # the docstring
        imports = []
        for node in body:
            if isinstance(node, ast.Import):
                imports.extend(a.name for a in node.names)
            else:
                break
        self.assertTrue(set(imports) <= {"os", "sys"} and imports, imports)
        first_other = next(n for n in body if not isinstance(n, ast.Import))
        self.assertIsInstance(first_other, ast.If)
        self.assertIn("version_info", ast.dump(first_other.test))
        # Nothing of say-once is imported before the check.
        for node in ast.walk(ast.Module(body=body[:body.index(first_other) + 1], type_ignores=[])):
            self.assertNotIsInstance(node, ast.ImportFrom)

    def test_syntax_any_python_3_parses(self):
        """The entry must parse on any Python 3: reject newer syntax found in the tree.

        Limit: a parenthesised (bracketed) `with` has no node of its own, so this walk cannot
        catch it.
        """
        bad = tuple(getattr(ast, n) for n in
                    ("JoinedStr", "NamedExpr", "AnnAssign", "AsyncFunctionDef", "Await",
                     "AsyncFor", "AsyncWith", "Match", "TryStar", "TypeAlias")
                    if hasattr(ast, n))
        for node in ast.walk(ast.parse(self.source())):
            self.assertNotIsInstance(node, bad, ast.dump(node)[:80])
            self.assertFalse(getattr(node, "type_params", None), ast.dump(node)[:80])
            if isinstance(node, (ast.FunctionDef, ast.Lambda)):
                args = node.args
                posonly = getattr(args, "posonlyargs", [])
                self.assertFalse(posonly, ast.dump(node)[:80])
                allargs = (posonly + args.args + args.kwonlyargs
                           + [a for a in (args.vararg, args.kwarg) if a])
                for a in allargs:
                    self.assertIsNone(getattr(a, "annotation", None))
                self.assertIsNone(getattr(node, "returns", None))

    def test_normal_path_removes_the_variables(self):
        code = ("import os, runpy, sys\n"
                "sys.path.insert(0, %r)\n"
                "import say_once.main as m\n"
                "m.run = lambda a: print(sorted(k for k in os.environ if 'INTERNAL' in k)) or 0\n"
                "sys.argv = [%r]\n"
                "runpy.run_path(%r, run_name='__main__')\n") % (LIB, ENTRY, ENTRY)
        r = run([sys.executable, "-B", "-c", code], self.tmp, SAY_ONCE_INTERNAL_PY="/x/python3",
                SAY_ONCE_INTERNAL_SKIP="/y", SAY_ONCE_INTERNAL_WRAPPER="/z")
        self.assertEqual((r.returncode, r.stdout.strip()), (0, "[]"), r.stderr)

    def test_old_python_without_wrapper_variables_exits_quietly(self):
        fake = self.fake38(os.path.join(self.tmp, "py38"))
        r = run([fake, "-s", "-E", "-X", "pycache_prefix=" + self.tmp, ENTRY, "status"], self.tmp)
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""))

    def test_old_python_already_rejected_does_not_loop(self):
        fake = self.fake38(os.path.join(self.tmp, "py38"))
        r = run([fake, "-s", "-E", "-X", "pycache_prefix=" + self.tmp, ENTRY, "status"], self.tmp,
                SAY_ONCE_INTERNAL_PY=fake, SAY_ONCE_INTERNAL_SKIP="/a:" + fake,
                SAY_ONCE_INTERNAL_WRAPPER=BIN, timeout=10)
        self.assertEqual((r.returncode, r.stdout), (0, ""))


@SKIP_ON_WINDOWS
class WrapperSyntax(unittest.TestCase):
    def test_posix_sh_parses(self):
        for sh in ("/bin/sh", shutil.which("dash")):
            if sh:
                r = subprocess.run([sh, "-n", BIN], stderr=subprocess.PIPE, timeout=20)
                self.assertEqual(r.returncode, 0, r.stderr)


if __name__ == "__main__":
    unittest.main()
