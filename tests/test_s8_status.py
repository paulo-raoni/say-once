"""S8 status: `say-once status`, one read-only screen. Counts, the whole screen, read-only, the
missing-Python line of the wrapper, and the slash command's grant."""

import contextlib
import datetime
import io
import os
import re
import shutil
import subprocess
import sys
import unittest

import support
from support import BIN, SOLUTION, UUID, ProjectCase, clean_env, scrubbed

from say_once import remember
from say_once import store as store_mod
from say_once.main import Ctx

T0 = datetime.datetime(2026, 12, 6, 10, 0, 0, tzinfo=datetime.timezone.utc)
FULL = '"${CLAUDE_PLUGIN_ROOT}/bin/say-once"'


class Fixture(ProjectCase):
    def setUp(self):
        super(Fixture, self).setUp()
        self.ctx = Ctx(self.proj, self.data, UUID, T0)
        self.n = 0

    def rule(self, text, status="active", mode="remind", paths=(), commands=(), keywords=()):
        """Save a rule, then bring it to the status and mode wanted, through the store."""
        self.n += 1
        store = store_mod.Store(self.proj, now=T0 + datetime.timedelta(minutes=self.n))
        rid = store.add({"text": text, "source": {"session_id": "unknown", "quote": "q"},
                         "scope": {"paths": list(paths), "commands": list(commands),
                                   "keywords": list(keywords)}, "fails": []})["id"]
        changes = {}
        if mode != "remind":
            changes["mode"] = mode
        if status != "active":
            changes["status"] = status
            changes["status_reason"] = "test"
        if changes:
            store.update(rid, changes)
        return rid

    def counts(self):
        return remember.status_counts(store_mod.Store(self.proj, now=T0).list(None))


class Counts(Fixture):
    def test_empty(self):
        self.assertEqual(self.counts(), {"active": 0, "scoped": 0, "blocked": 0, "ended": {}})

    def test_active_is_what_list_shows(self):
        self.rule("a")
        self.rule("b", mode="block")
        self.rule("c", status="retired")
        shown = store_mod.Store(self.proj, now=T0).list("active")
        self.assertEqual(self.counts()["active"], len(shown))
        self.assertEqual(self.counts()["active"], 2)

    def test_scoped_counts_active_rules_with_a_scope(self):
        self.rule("whole project")
        self.rule("paths", paths=["api/**"])
        self.rule("commands", commands=["npm"])
        self.rule("keywords", keywords=["billing"])
        self.rule("scoped but retired", status="retired", paths=["x/**"])
        self.assertEqual(self.counts()["scoped"], 3)

    def test_blocked_counts_active_rules_in_block_mode(self):
        self.rule("remind")
        self.rule("block", mode="block")
        self.rule("block and scoped", mode="block", paths=["api/**"])
        self.rule("block but retired", mode="block", status="retired")
        c = self.counts()
        self.assertEqual((c["blocked"], c["scoped"], c["active"]), (2, 1, 3))

    def test_ended_per_status(self):
        for st in ("retired", "retired", "expired", "stale", "superseded"):
            self.rule("r " + st, status=st)
        self.rule("live")
        c = self.counts()
        self.assertEqual(c["ended"], {"retired": 2, "expired": 1, "stale": 1, "superseded": 1})
        everything = store_mod.Store(self.proj, now=T0).list(None)
        self.assertEqual(c["active"] + sum(c["ended"].values()), len(everything))


class Screen(Fixture):
    def run_status(self, **env):
        return self.cli("status", **env)

    def test_the_whole_screen(self):
        self.rule("a", paths=["api/**"])
        self.rule("b", mode="block")
        self.rule("c", status="retired")
        r = self.run_status()
        self.assertEqual((r.returncode, r.stderr), (0, ""))
        lines = r.stdout.splitlines()
        self.assertEqual(lines[0], "say-once status")
        self.assertTrue(lines[1].startswith("Hooks ran this session: yes"))
        self.assertRegex(lines[2], "^Python: %s 3\\.\\d+\\.\\d+$" % (r"/\S+" if os.name != "nt" else r"[A-Za-z]:\\.+"))
        self.assertEqual(lines[3], scrubbed("Project root: " + self.proj))
        self.assertEqual(lines[4], scrubbed("Rules folder: " + os.path.join(self.proj, ".say-once")))
        self.assertIn("known only to the hooks", lines[5])
        self.assertTrue(lines[6].startswith("Active rules: 2 "))
        self.assertTrue(lines[7].startswith("  scoped: 1 "))
        self.assertTrue(lines[8].startswith("  blocked: 1 "))
        self.assertTrue(lines[9].startswith("Ended rules: 1 "))
        self.assertIn("retired 1, expired 0, stale 0, superseded 0", lines[9])
        self.assertEqual(len(lines), 10)

    def test_hooks_not_seen_without_the_project_variable(self):
        env = clean_env()
        env.pop("SAY_ONCE_PROJECT", None)
        r = subprocess.run(support.wrapper_argv("status"), cwd=self.proj, env=env, stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, universal_newlines=True, timeout=30)
        self.assertEqual(r.returncode, 0)
        self.assertIn("Hooks ran this session: not seen", r.stdout)

    def test_no_rules_folder_yet(self):
        r = self.run_status()
        self.assertIn("(not created yet)", r.stdout)
        self.assertIn("Active rules: 0", r.stdout)


def snapshot(top):
    seen = {}
    for dirpath, dirs, files in os.walk(top):
        for name in dirs + files:
            path = os.path.join(dirpath, name)
            st = os.lstat(path)
            body = b""
            if os.path.isfile(path) and not os.path.islink(path):
                with open(path, "rb") as f:
                    body = f.read()
            seen[path] = (st.st_mtime_ns, body)
    return seen


class ReadOnly(Fixture):
    def test_nothing_changes_with_rules(self):
        self.rule("a", paths=["api/**"])
        self.rule("b", mode="block", status="retired")
        os.makedirs(self.data, exist_ok=True)
        before = (snapshot(self.proj), snapshot(self.data))
        r = self.cli("status")
        self.assertEqual(r.returncode, 0)
        self.assertEqual((snapshot(self.proj), snapshot(self.data)), before)

    def test_no_rules_folder_is_not_created(self):
        before = snapshot(self.proj)
        self.assertEqual(self.cli("status").returncode, 0)
        self.assertEqual(snapshot(self.proj), before)
        self.assertFalse(os.path.exists(os.path.join(self.proj, ".say-once")))


class NoPython(unittest.TestCase):
    """The wrapper with no python3 on PATH (the fixture of test_packaging.Wrapper)."""

    def setUp(self):
        import tempfile
        self.tmp = tempfile.mkdtemp(prefix="say-once-status-")
        self.bin = os.path.join(self.tmp, "bin")
        os.makedirs(self.bin)
        for tool in ("dirname", "uname"):
            support.fake_tool(self.bin, tool)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_wrapper(self, wrapper, *args):
        return subprocess.run(support.wrapper_argv(*args, sh="/bin/sh", wrapper=wrapper), stdin=subprocess.DEVNULL,
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              universal_newlines=True, env={"PATH": self.bin, "SAY_ONCE_TEST_ONLY_NO_FIXED_PYTHON_PATHS": "1"},
                              cwd=self.tmp)

    def test_status_says_python_is_missing(self):
        r = self.run_wrapper(BIN, "status")
        self.assertEqual((r.returncode, r.stderr), (0, ""))
        self.assertIn("Python 3.9+ not found", r.stdout)
        self.assertIn("Troubleshooting", r.stdout)

    def test_other_calls_stay_silent(self):
        for args in (("list",), ("hook", "Stop"), ("hook", "PreToolUse"), ()):
            r = self.run_wrapper(BIN, *args)
            self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""))

    def test_missing_lib_is_not_a_missing_python(self):
        # A wrapper copied beside no lib/, run with a Python on PATH: no Python message.
        copy = os.path.join(self.tmp, "w", "bin")
        os.makedirs(copy)
        shutil.copy(BIN, os.path.join(copy, "say-once"))
        support.fake_tool(self.bin, "python3", target=sys.executable if os.name == "nt" else None)
        r = self.run_wrapper(os.path.join(copy, "say-once"), "status")
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""))


class Grant(unittest.TestCase):
    def test_status_command_grants_only_status(self):
        path = os.path.join(SOLUTION, "commands", "status.md")
        with open(path, encoding="utf-8") as f:
            text = f.read()
        head = re.match(r"---\n(.*?)\n---\n", text, re.S).group(1)
        items = [ln.split("- ", 1)[1].strip() for ln in head.split("\n") if ln.startswith("  - ")]
        self.assertEqual(items, ["Bash(%s status *)" % FULL])
        self.assertIn(FULL + " status $ARGUMENTS", text)
        self.assertNotIn("disable-model-invocation", head)


if __name__ == "__main__":
    unittest.main()
