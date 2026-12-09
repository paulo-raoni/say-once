"""Compiled Python is cached in $CLAUDE_PLUGIN_DATA/pycache, never beside the plugin's sources.

bin/say-once passes `-X pycache_prefix=<data>/pycache` only when CLAUDE_PLUGIN_DATA is set and
absolute (hooks); every other call keeps `-B`. Python runs without a cache when the folder cannot
be written. Every check below is made on the real wrapper and the real interpreter.
"""

import json
import os
import shutil
import subprocess
import unittest
from unittest import mock

import support
from support import SOLUTION, ProjectCase, clean_env

from say_once import guard
from test_s8_self_unblock import _WindowsOs

NOT_WINDOWS = unittest.skipIf(os.name == "nt", "POSIX permissions and /bin/sh")


def plugin_pycache():
    return sorted(os.path.join(d, n) for d, ds, _ in os.walk(SOLUTION) for n in ds
                  if n == "__pycache__")


def pyc_files(prefix):
    out = {}
    for d, _, names in os.walk(prefix):
        for n in names:
            if n.endswith(".pyc"):
                p = os.path.join(d, n)
                out[p] = os.stat(p).st_mtime_ns
    return out


class Cache(ProjectCase):
    PAYLOAD = {"tool_name": "Bash", "tool_input": {"command": "ls"}}

    def setUp(self):
        super(Cache, self).setUp()
        os.makedirs(self.data)
        self.cache = os.path.join(self.data, "pycache")
        self.assertEqual(plugin_pycache(), [], "the plugin folder already holds a __pycache__")

    def test_hook_writes_the_cache_outside_the_plugin_folder(self):
        r = self.hook("PreToolUse", self.PAYLOAD)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(plugin_pycache(), [])
        # With a prefix the .pyc sits directly in the mirrored source folder, not in __pycache__.
        main = [p for p in pyc_files(self.cache)
                if os.path.basename(os.path.dirname(p)) == "say_once"
                and os.path.basename(p).startswith("main.")]
        self.assertEqual(len(main), 1, len(pyc_files(self.cache)))

    def test_second_run_uses_the_cache(self):
        self.assertEqual(self.hook("PreToolUse", self.PAYLOAD).returncode, 0)
        first = pyc_files(self.cache)
        self.assertTrue(first)
        r = self.hook("PreToolUse", self.PAYLOAD)
        self.assertEqual(r.returncode, 0, r.stderr)
        # No file is added and none is rewritten: every module came from the cache.
        self.assertEqual(pyc_files(self.cache), first)
        self.assertEqual(plugin_pycache(), [])

    def test_no_data_folder_writes_no_bytecode_anywhere(self):
        # Claude's Bash has no CLAUDE_PLUGIN_DATA: unset, empty and relative all keep -B.
        for value in (None, "", "rel-data"):
            env = clean_env(SAY_ONCE_PROJECT=self.proj)
            if value is not None:
                env["CLAUDE_PLUGIN_DATA"] = value
            r = subprocess.run(support.wrapper_argv("--help"), cwd=self.proj, env=env,
                               stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               universal_newlines=True, timeout=30)
            self.assertEqual(r.returncode, 0, (value, r.stderr))
            self.assertEqual(plugin_pycache(), [], value)
            self.assertEqual(sorted(os.listdir(self.proj)), [".git"], value)
        self.assertEqual(os.listdir(self.data), [])

    @NOT_WINDOWS
    def test_unwritable_cache_runs_without_one(self):
        # The cache path is blocked by a regular file (also true for root), then by a read-only
        # folder: same exit code, same answer as with a cache, no stderr, nothing beside the sources.
        want = self.hook("PreToolUse", self.PAYLOAD)
        self.assertEqual(want.returncode, 0, want.stderr)
        shutil.rmtree(self.cache)
        with open(self.cache, "w") as f:
            f.write("not a folder")
        blocked = self.hook("PreToolUse", self.PAYLOAD)
        os.remove(self.cache)
        os.makedirs(self.cache)
        os.chmod(self.cache, 0o555)
        readonly = self.hook("PreToolUse", self.PAYLOAD)
        listing = os.listdir(self.cache)
        os.chmod(self.cache, 0o755)
        for r in (blocked, readonly):
            self.assertEqual((r.returncode, r.stdout, r.stderr),
                             (want.returncode, want.stdout, ""))
        self.assertEqual(plugin_pycache(), [])
        if os.geteuid() != 0:
            self.assertEqual(listing, [])


class GuardCoversTheCache(ProjectCase):
    def refused(self, tool, tool_input):
        r = self.hook("PreToolUse", {"tool_name": tool, "tool_input": tool_input})
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout)["hookSpecificOutput"] if r.stdout.strip() else {}
        self.assertEqual(out.get("permissionDecision"), "deny", (tool, tool_input))

    def test_write_and_bash_into_the_cache_are_refused(self):
        pyc = os.path.join(self.data, "pycache", "x", "main.cpython-39.pyc")
        self.refused("Write", {"file_path": pyc, "content": "x"})
        for target in (pyc, "$CLAUDE_PLUGIN_DATA/pycache/x.pyc", "${CLAUDE_PLUGIN_DATA}/pycache/x.pyc"):
            self.refused("Bash", {"command": "cp /tmp/a.pyc " + target})
            self.refused("Bash", {"command": "echo x > " + target})


class WindowsFormsOfTheCache(unittest.TestCase):
    """The guard run as on the Windows runners, on every OS (as WindowsBashWords does)."""

    DATA = "C:\\Users\\RUNNER~1\\AppData\\Local\\Temp\\say-once-test-1\\data"

    class Ctx:
        root = "C:\\Users\\RUNNER~1\\AppData\\Local\\Temp\\say-once-test-1\\proj"

    def verdict(self, tool, tool_input):
        env = {"HOME": "C:\\Users\\runneradmin", "USERPROFILE": "C:\\Users\\runneradmin",
               "CLAUDE_PLUGIN_ROOT": "C:\\plugins\\say-once", "CLAUDE_PLUGIN_DATA": self.DATA}
        with mock.patch.dict(os.environ, env), mock.patch.object(guard, "os", _WindowsOs()), \
                mock.patch("say_once.guard.plugin_root", return_value=env["CLAUDE_PLUGIN_ROOT"]):
            return guard.on_PreToolUse({"tool_name": tool, "tool_input": tool_input,
                                        "cwd": self.Ctx.root}, self.Ctx())

    def test_backslash_and_forward_slash_forms_are_refused(self):
        back = self.DATA + "\\pycache\\x\\main.cpython-39.pyc"
        for target in (back, back.replace("\\", "/")):
            self.assertIsNotNone(self.verdict("Write", {"file_path": target, "content": "x"}), target)
            for cmd in ("cp x.pyc " + target, "echo x > " + target):
                self.assertIsNotNone(self.verdict("Bash", {"command": cmd}), cmd)
        self.assertIsNone(self.verdict("Bash", {"command": "ls " + self.DATA.replace("\\", "/") + "/pycache"}))
