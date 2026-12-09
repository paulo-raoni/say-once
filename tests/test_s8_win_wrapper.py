"""bin/say-once under Git Bash on Windows (S8 W2), tested on Linux with a `uname` stub.

The Windows branch looks up `py -3`, `python`, `python3`, never a `python`/`python3` under a
WindowsApps folder (the Store stub), runs each candidate as a child, and moves to the next one when
the entry exits 87 (too old). PATH holds only the fakes and the tools the wrapper uses.
"""

import json
import os
import re
import shutil
import stat
import subprocess
import sys
import tempfile
import unittest

import support
from support import BIN, LIB

OFF = "say-once is off: Python 3.9+ not found"
STATUS_OFF = "say-once is off: Python 3.9+ not found. See Troubleshooting in the README.\n"
ENTRY = os.path.join(LIB, "say_once_run.py")

# A launcher/interpreter that logs its name and argv, then runs the real interpreter on the rest.
GOOD = """#!/bin/sh
echo "%(name)s $*" >> "$FAKE_LOG"
[ "$1" = -3 ] && shift
exec "%(py)s" "$@"
"""

# A too-old Python on Windows: the real entry, with version_info 3.8 and os.name "nt".
OLD_NT = """#!%(py)s
import os, runpy, sys
with open(os.environ["FAKE_LOG"], "a") as f:
    f.write("%(name)s " + " ".join(sys.argv[1:]) + "\\n")
sys.version_info = (3, 8, 0, "final", 0)
os.name = "nt"
args = sys.argv[1:]
while args and args[0] in ("-3", "-s", "-E", "-B", "-X"):
    args = args[2:] if args[0] == "-X" else args[1:]
sys.argv = args
runpy.run_path(args[0], run_name="__main__")
"""

MARKER = """#!/bin/sh
echo started > "$MARKER"
exit 0
"""


def ENTRY_UNDER_ROOT(root):
    return os.path.join(os.path.realpath(root), "lib", "say_once_run.py")


def same_form(line):
    """One path form for a logged argv line, applied to the expected and the logged line alike:
    under Git Bash the fake sees `/c/Users/x` where the test holds `C:\\Users\\x`, and the prefix
    joins its folder with `/`. Backslashes become `/` and a leading `/c/` becomes `c:/`, drive
    letter lower-cased; every word of the argv is still compared."""
    line = line.replace("\\", "/")
    line = re.sub(r"(^|[\s=])/([A-Za-z])/", lambda m: m.group(1) + m.group(2) + ":/", line)
    return re.sub(r"(^|[\s=])([A-Za-z]):/", lambda m: m.group(1) + m.group(2).lower() + ":/", line)


def fake_argv(argv):
    """On Windows the fake interpreter (a Python script) is started by the interpreter it names,
    since bash would read it as a shell script; on POSIX the shebang starts it."""
    return argv if os.name != "nt" else [sys.executable] + argv


def script(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w") as f:
        f.write(text)
    os.chmod(path, os.stat(path).st_mode | stat.S_IXUSR)
    return path


class WinWrapper(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="say-once-winw-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.log = os.path.join(self.tmp, "log")
        self.marker = os.path.join(self.tmp, "marker")
        # The plugin root has a space, as C:/Users/First Last/... can.
        self.root = os.path.join(self.tmp, "First Last", "plugin")
        os.makedirs(os.path.join(self.root, "bin"))
        os.symlink(LIB, os.path.join(self.root, "lib"))
        shutil.copy(BIN, os.path.join(self.root, "bin", "say-once"))
        self.bin = os.path.join(self.root, "bin", "say-once")
        # PATH: only the sh tools the wrapper uses, as links, plus the fakes.
        self.tools = os.path.join(self.tmp, "tools")
        os.makedirs(self.tools)
        for t in ("dirname", "cat", "env"):
            w = shutil.which(t)
            if w:
                os.symlink(w, os.path.join(self.tools, t))
        script(os.path.join(self.tools, "uname"), "#!/bin/sh\necho MINGW64_NT-10.0\n")
        self.dirs = [self.tools]

    def good(self, d, name, py=None):
        # A fake with a space in its folder, as /c/Program Files/Python313/ has.
        return script(os.path.join(self.tmp, d, name), GOOD % {
            "name": name, "py": py or sys.executable})

    def old(self, d, name):
        return script(os.path.join(self.tmp, d, name), OLD_NT % {
            "name": name, "py": sys.executable})

    def run_w(self, *argv, stdin="", extra=(), data=False):
        path = os.pathsep.join(list(extra) + self.dirs)
        e = {"PATH": path, "FAKE_LOG": self.log, "MARKER": self.marker, "HOME": self.tmp,
             "PYTHONDONTWRITEBYTECODE": "1", "CLAUDE_PROJECT_DIR": self.tmp,
             "CLAUDE_PLUGIN_DATA": os.path.join(self.tmp, "d")}
        if data is not False:  # None: unset; a string: that value
            e.pop("CLAUDE_PLUGIN_DATA")
            if data is not None:
                e["CLAUDE_PLUGIN_DATA"] = data
        return subprocess.run(support.wrapper_argv(*argv, sh="/bin/sh", wrapper=self.bin), input=stdin,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              universal_newlines=True, env=e, cwd=self.tmp, timeout=30)

    def lines(self):
        if not os.path.exists(self.log):
            return []
        with open(self.log) as f:
            return f.read().splitlines()

    def path_of(self, d):
        self.dirs.insert(0, os.path.join(self.tmp, d))

    def test_py_launcher_first_with_dash_3(self):
        self.good("Program Files/py", "py")
        self.good("Program Files/p3", "python3")
        self.path_of("Program Files/py")
        self.path_of("Program Files/p3")
        r = self.run_w("status")
        self.assertEqual(r.returncode, 0, r.stderr)
        # CLAUDE_PLUGIN_DATA is absolute here: the cache folder is passed, not -B.
        self.assertEqual([same_form(l) for l in self.lines()], [same_form(
            "py -3 -s -E -X pycache_prefix=%s %s status" % (
                os.path.join(self.tmp, "d", "pycache"), ENTRY_UNDER_ROOT(self.root)))])
        self.assertNotEqual(r.stdout, STATUS_OFF)

    def test_no_data_folder_keeps_dash_b(self):
        # Unset, empty and relative: -B, never an empty or relative prefix (it would write
        # __pycache__ into the plugin folder).
        self.good("Program Files/py", "py")
        self.path_of("Program Files/py")
        for value in (None, "", "relative/data"):
            os.path.exists(self.log) and os.remove(self.log)
            r = self.run_w("status", data=value)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual([same_form(l) for l in self.lines()],
                             [same_form("py -3 -s -E -B %s status" % ENTRY_UNDER_ROOT(self.root))],
                             value)

    def test_windows_drive_paths_pass_the_prefix(self):
        self.good("Program Files/py", "py")
        self.path_of("Program Files/py")
        for value, want in (("C:\\Users\\A B\\data", "C:\\Users\\A B\\data/pycache"),
                            ("C:/Users/A B/data/", "C:/Users/A B/data/pycache"),
                            ("C:\\Users\\A B\\data\\", "C:\\Users\\A B\\data/pycache")):
            os.path.exists(self.log) and os.remove(self.log)
            r = self.run_w("status", data=value)
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertEqual([same_form(l) for l in self.lines()], [same_form(
                "py -3 -s -E -X pycache_prefix=%s %s status" % (
                    want, ENTRY_UNDER_ROOT(self.root)))], value)

    def test_python_before_python3(self):
        self.good("a", "python")
        self.good("b", "python3")
        self.path_of("a")
        self.path_of("b")
        self.run_w("status")
        self.assertEqual([l.split()[0] for l in self.lines()], ["python"])

    def test_windowsapps_stub_never_run_and_next_used(self):
        # The Store stub is the first `python` hit and there is no py: it must not start.
        script(os.path.join(self.tmp, "u", "AppData", "Local", "Microsoft", "WindowsApps",
                            "python"), MARKER)
        self.good("real", "python3")
        self.path_of("real")
        self.path_of("u/AppData/Local/Microsoft/WindowsApps")
        r = self.run_w("status")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse(os.path.exists(self.marker), "the Store stub was started")
        self.assertEqual([l.split()[0] for l in self.lines()], ["python3"])

    def test_windowsapps_lowercase_and_python3_stub(self):
        script(os.path.join(self.tmp, "x", "windowsapps", "python3"), MARKER)
        self.path_of("x/windowsapps")
        r = self.run_w("hook", "SessionStart")
        self.assertFalse(os.path.exists(self.marker))
        self.assertEqual(json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"], OFF)

    def test_py_accepted_even_under_windowsapps(self):
        # No Store stub is called py; the Python install manager puts a real one there.
        self.good("Microsoft/WindowsApps", "py")
        self.path_of("Microsoft/WindowsApps")
        self.run_w("status")
        self.assertEqual([l.split()[0] for l in self.lines()], ["py"])

    def test_none_usable_gives_off(self):
        r = self.run_w("hook", "SessionStart")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"], OFF)
        self.assertEqual(r.stdout.count("\n"), 1)
        r = self.run_w("status")
        self.assertEqual((r.returncode, r.stdout), (0, STATUS_OFF))
        r = self.run_w("hook", "PreToolUse", stdin="{}")
        self.assertEqual((r.returncode, r.stdout), (0, ""))

    def test_too_old_exits_87_and_next_candidate_runs(self):
        self.old("a", "py")
        self.good("b", "python")
        self.path_of("a")
        self.path_of("b")
        r = self.run_w("hook", "SessionStart")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual([l.split()[0] for l in self.lines()], ["py", "python"])
        self.assertNotIn(OFF, r.stdout)
        self.assertNotIn("INTERNAL", r.stdout + r.stderr)

    def test_stdin_reaches_the_next_candidate(self):
        proj = os.path.join(self.tmp, "proj")
        os.makedirs(os.path.join(proj, ".git"))
        os.makedirs(os.path.join(proj, ".say-once"))
        payload = json.dumps({"session_id": "s", "hook_event_name": "PreToolUse", "cwd": proj,
                              "tool_name": "Bash",
                              "tool_input": {"command": "rm -rf .say-once"}})
        self.old("a", "py")
        self.good("b", "python")
        self.path_of("a")
        self.path_of("b")
        e = {"PATH": os.pathsep.join(self.dirs), "FAKE_LOG": self.log, "HOME": self.tmp,
             "CLAUDE_PROJECT_DIR": proj, "CLAUDE_PLUGIN_DATA": os.path.join(self.tmp, "d")}
        r = subprocess.run(support.wrapper_argv("hook", "PreToolUse", sh="/bin/sh", wrapper=self.bin), input=payload,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           universal_newlines=True, env=e, cwd=self.tmp, timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("deny", r.stdout)

    def test_all_too_old_gives_off(self):
        self.old("a", "py")
        self.old("b", "python")
        self.old("c", "python3")
        for d in "abc":
            self.path_of(d)
        r = self.run_w("hook", "SessionStart")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"], OFF)
        self.assertEqual(len(self.lines()), 3)
        r = self.run_w("status")
        self.assertEqual((r.returncode, r.stdout), (0, STATUS_OFF))

    def test_other_exit_code_reaches_the_caller(self):
        script(os.path.join(self.tmp, "a", "py"), "#!/bin/sh\necho py >> \"$FAKE_LOG\"\nexit 1\n")
        self.good("b", "python")
        self.path_of("a")
        self.path_of("b")
        r = self.run_w("hook", "SessionStart")
        self.assertEqual(r.returncode, 1)
        self.assertEqual(self.lines(), ["py"])

    def test_missing_entry_is_off_for_session_start_only(self):
        os.remove(os.path.join(self.root, "lib"))
        self.good("a", "py")
        self.path_of("a")
        r = self.run_w("hook", "SessionStart")
        self.assertIn(OFF, r.stdout)
        self.assertEqual(self.run_w("status").stdout, "")
        self.assertEqual(self.lines(), [])

    def test_missing_entry_and_no_python_gives_the_posix_status_line(self):
        os.remove(os.path.join(self.root, "lib"))
        r = self.run_w("status")
        self.assertEqual((r.returncode, r.stdout), (0, STATUS_OFF))


class EntryOnWindows(unittest.TestCase):
    def fake(self, tmp, name="nt"):
        return script(os.path.join(tmp, "py"), OLD_NT % {"name": name, "py": sys.executable})

    def run_entry(self, **env):
        tmp = tempfile.mkdtemp(prefix="say-once-winentry-")
        self.addCleanup(shutil.rmtree, tmp, True)
        e = {"PATH": "/usr/bin:/bin", "FAKE_LOG": os.path.join(tmp, "log"), "HOME": tmp}
        if os.name == "nt" and os.environ.get("SYSTEMROOT"):
            e["SYSTEMROOT"] = os.environ["SYSTEMROOT"]
        e.update(env)
        return subprocess.run(fake_argv([self.fake(tmp), "-s", "-E", "-X", "pycache_prefix=" + tmp, ENTRY, "status"]),
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              universal_newlines=True, env=e, cwd=tmp, timeout=20)

    def test_too_old_on_nt_exits_87_without_execv(self):
        # With SAY_ONCE_INTERNAL_PY set, the POSIX path would call execv; the 87 means it did not.
        r = self.run_entry(SAY_ONCE_INTERNAL_WRAPPER="1", SAY_ONCE_INTERNAL_PY="/x/py")
        self.assertEqual((r.returncode, r.stdout), (87, ""), r.stderr)

    def test_too_old_posix_python_under_the_windows_wrapper_exits_87(self):
        # A Cygwin or MSYS Python reports os.name "posix"; the wrapper's value alone decides.
        tmp = tempfile.mkdtemp(prefix="say-once-winentry-")
        self.addCleanup(shutil.rmtree, tmp, True)
        fake = script(os.path.join(tmp, "py"),
                      OLD_NT.replace('"nt"', '"posix"') % {"name": "cyg", "py": sys.executable})
        e = {"PATH": "/usr/bin:/bin", "FAKE_LOG": os.path.join(tmp, "log"), "HOME": tmp,
             "SAY_ONCE_INTERNAL_WRAPPER": "1"}
        if os.name == "nt" and os.environ.get("SYSTEMROOT"):
            e["SYSTEMROOT"] = os.environ["SYSTEMROOT"]
        r = subprocess.run(fake_argv([fake, "-s", "-E", "-X", "pycache_prefix=" + tmp, ENTRY, "status"]), stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, universal_newlines=True, env=e, cwd=tmp,
                           timeout=20)
        self.assertEqual((r.returncode, r.stdout), (87, ""), r.stderr)

    def test_too_old_on_nt_without_wrapper_exits_quietly(self):
        r = self.run_entry()
        self.assertEqual((r.returncode, r.stdout), (0, ""), r.stderr)


class Attributes(unittest.TestCase):
    @unittest.skipIf(os.environ.get("SAY_ONCE_TEST_NO_GIT") == "1", "git is off in this run")
    def test_wrapper_is_lf_by_attribute(self):
        top = os.path.dirname(support.SOLUTION)
        if not os.path.exists(os.path.join(top, ".git")) or not shutil.which("git"):
            self.skipTest("not a git checkout")
        r = subprocess.run(["git", "-C", top, "check-attr", "eol", "text", "--",
                            "solution/bin/say-once"], stdout=subprocess.PIPE,
                           universal_newlines=True, timeout=20)
        self.assertIn("eol: lf", r.stdout)
        self.assertIn("text: set", r.stdout)

    def test_wrapper_file_has_no_cr(self):
        with open(BIN, "rb") as f:
            self.assertNotIn(b"\r", f.read())


if __name__ == "__main__":
    unittest.main()
