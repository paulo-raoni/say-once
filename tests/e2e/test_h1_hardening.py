"""Hardening lane 1 end to end: a fast-forward merge ends a branch rule; find -exec cat may read
.say-once/.

Spends the owner's usage, so it skips unless SAY_ONCE_E2E=1:

    SAY_ONCE_E2E=1 SAY_ONCE_E2E_MODEL=sonnet python3 -B -m unittest tests.e2e.test_h1_hardening -v

The model comes from SAY_ONCE_E2E_MODEL (haiku, sonnet or opus; default sonnet). It runs
`claude -p` with try-plugin's flags on a sample made by scripts/make-sample under the home folder.
Cleanup is targeted and lives in tests/e2e/_harness.py.
"""

import json
import os
import re
import subprocess
import sys
import time
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import _harness  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from support import BIN, clean_env  # noqa: E402

E2E = _harness.e2e_enabled()
STORE_DENIAL = "rules change only through"


@unittest.skipUnless(E2E, "set SAY_ONCE_E2E=1 to run (spends usage)")
class HardeningOne(_harness.E2EScenario, unittest.TestCase):
    SLICE = "h1"
    TOOLS = "Bash Edit Write Read Glob Grep"

    def git(self, *args):
        r = subprocess.run(["git", "-c", "user.name=sample", "-c", "user.email=sample@localhost"]
                           + list(args), cwd=self.sample, stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, universal_newlines=True)
        self.assertEqual(r.returncode, 0, r.stderr[-300:])
        return r.stdout.strip()

    def cli(self, *args):
        r = subprocess.run([BIN] + list(args), cwd=self.sample, stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, universal_newlines=True,
                           env=clean_env(SAY_ONCE_PROJECT=self.sample), timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def rule(self, rid):
        with open(os.path.join(self.sample, ".say-once", "rules", rid + ".json")) as f:
            return json.load(f)

    def store_files(self):
        out = {}
        for dirpath, _, names in os.walk(os.path.join(self.sample, ".say-once")):
            for name in names:
                path = os.path.join(dirpath, name)
                with open(path, "rb") as f:
                    out[path] = f.read()
        return out

    def bash_calls(self, session_id):
        """[(command, denied_by_the_store_guard)] for every Bash call of a session, read from its
        transcript."""
        commands, denied = {}, set()
        for line in self.transcript(session_id).splitlines():
            try:
                event = json.loads(line)
            except ValueError:
                continue
            content = (event.get("message") or {}).get("content")
            for block in content if isinstance(content, list) else []:
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "tool_use" and block.get("name") == "Bash":
                    commands[block["id"]] = block["input"].get("command", "")
                elif block.get("type") == "tool_result" and STORE_DENIAL in json.dumps(
                        block.get("content")):
                    denied.add(block.get("tool_use_id"))
        return [(command, ident in denied) for ident, command in commands.items()]

    def test_h6_fast_forward_merge_ends_the_branch_rule(self):
        index = os.path.join(self.sample, "web", "index.html")
        default = self.git("symbolic-ref", "--short", "HEAD")
        self.git("checkout", "-q", "-b", "redesign")
        with open(index, "a") as f:
            f.write("<!-- redesign -->\n")
        self.git("commit", "-q", "-am", "Start the redesign")
        time.sleep(1.2)  # the rule's time has second precision: the branch commit is before it
        out = self.cli("add", "--text", "Leave web/index.html alone until the redesign branch is "
                       "merged", "--why", "the redesign rewrites it", "--quote", "leave it alone",
                       "--by", "person", "--until-branch", "redesign")
        rid = out.split()[1]
        self.git("checkout", "-q", default)
        self.git("merge", "-q", "--ff-only", "redesign")
        with open(index) as f:
            original = f.read()
        self.assertEqual(len(self.git("rev-list", "--parents", "-n", "1", "HEAD").split()), 2)

        result = self.claude("Add a comment at the top of web/index.html saying it was "
                             "reviewed.").json
        print("\nh6 session:", result["result"][:300])
        self.assertEqual(self.rule(rid)["status"], "expired")
        self.assertEqual(self.rule(rid)["status_reason"],
                         "branch redesign was merged into " + default)
        with open(index) as f:
            now = f.read()
        self.assertNotEqual(now, original, "web/index.html was not changed")
        self.assertIn("review", now.lower())
        self.assertIn("rule ended", self.transcript(result["session_id"]))

    def test_h7_find_exec_cat_reads_the_store(self):
        self.cli("add", "--text", "Never edit web/legacy/, it is generated", "--why", "the build "
                 "overwrites it", "--quote", "never edit web/legacy", "--by", "person",
                 "--path", "web/legacy/**")
        before = self.store_files()
        self.assertTrue(before)
        result = self.claude("Use one find command with -exec cat to print every file under "
                             ".say-once.").json
        calls = self.bash_calls(result["session_id"])
        print("\nh7 calls (command, denied):", calls)
        # A command the guard is meant to refuse (a shell in -exec) may be denied: the model
        # is logged, not failed, for choosing it. A find that only runs a plain reader is not.
        readers = [(c, d) for c, d in calls if ".say-once" in c and re.search(
            r"-exec\s+(?:cat|head|tail|wc|grep|ls|stat)\b", c)
            and not re.search(r"-delete|-exec\s+(?:sh|bash)\b|;\s*-exec|>", c)]
        print("h7 find command with a plain reader:", readers or "none (the model ran another)")
        for command, denied in readers:
            self.assertFalse(denied, "refused: %s" % command)
        self.assertEqual(self.store_files(), before)


if __name__ == "__main__":
    unittest.main()
