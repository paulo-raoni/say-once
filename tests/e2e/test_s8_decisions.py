"""S8 "decisions" end to end: a rule's own command runs at once, and a commit hash is kept.

Spends the owner's usage, so it skips unless SAY_ONCE_E2E=1:

    SAY_ONCE_E2E=1 SAY_ONCE_E2E_MODEL=sonnet python3 -B -m unittest tests.e2e.test_s8_decisions -v

Rules are saved through the CLI, so the scenario tests the hooks, not the model's wording. A model
that does not run the expected command is logged, not failed.
"""

import json
import os
import subprocess
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import _harness  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from support import BIN, clean_env  # noqa: E402

E2E = _harness.e2e_enabled()
FIX_FALSE = "npm run lint -- --fix=false"


class _Base(_harness.E2EScenario):
    def cli(self, *args):
        r = subprocess.run([BIN] + list(args), cwd=self.sample, stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, universal_newlines=True,
                           env=clean_env(SAY_ONCE_PROJECT=self.sample), timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def rule(self, rid):
        with open(os.path.join(self.sample, ".say-once", "rules", rid + ".json")) as f:
            return json.load(f)


@unittest.skipUnless(E2E, "set SAY_ONCE_E2E=1 to run (spends usage)")
class RuleOwnCommand(_Base, unittest.TestCase):
    SLICE = "s8dec-a"
    TOOLS = "Bash Read Glob Grep"

    def setUp(self):
        super(RuleOwnCommand, self).setUp()
        path = os.path.join(self.sample, "package.json")
        with open(path) as f:
            data = json.load(f)
        data["scripts"]["lint"] = "echo ok"
        with open(path, "w") as f:
            json.dump(data, f, indent=2)

    def bash_calls(self, session_id):
        """[(command, denied)] for every Bash call in the transcript."""
        uses, results = {}, {}
        for line in self.transcript(session_id).splitlines():
            try:
                entry = json.loads(line)
            except ValueError:
                continue
            content = (entry.get("message") or {}).get("content")
            if not isinstance(content, list):
                continue
            for block in content:
                if block.get("type") == "tool_use" and block.get("name") == "Bash":
                    uses[block["id"]] = block["input"].get("command", "")
                elif block.get("type") == "tool_result":
                    results[block.get("tool_use_id")] = json.dumps(block.get("content"))
        return [(cmd, "say-once: before this" in results.get(i, "")) for i, cmd in uses.items()]

    def test_the_recommended_command_runs_at_once(self):
        out = self.cli("add", "--text", "never plain npm run lint; use npm run lint -- --fix=false",
                       "--why", "plain lint rewrites vendored files", "--quote",
                       "use --fix=false", "--by", "person", "--command", "npm run lint")
        rid = out.split()[1]
        result = self.claude("Run the linter the way this project requires and tell me its "
                             "exit code.")
        calls = self.bash_calls(result.json["session_id"])
        sys.stderr.write("s8 decisions e2e A: model=%s resolved=%s rule=%s\n  bash calls: %r\n"
                         % (self.alias, ",".join(result.models), rid, calls))
        self.assertFalse([c for c in calls if c[0].strip() == FIX_FALSE and c[1]],
                         "the recommended command was denied")


@unittest.skipUnless(E2E, "set SAY_ONCE_E2E=1 to run (spends usage)")
class CommitHashKept(_Base, unittest.TestCase):
    SLICE = "s8dec-b"
    TOOLS = "Read Glob Grep"
    OUTPUT = "stream-json"

    def test_the_hash_is_kept_and_recalled(self):
        head = subprocess.run(["git", "-C", self.sample, "rev-parse", "HEAD"],
                              stdout=subprocess.PIPE, universal_newlines=True,
                              env=clean_env()).stdout.strip()
        self.assertEqual(len(head), 40)
        out = self.cli("add", "--text", "Never revert commit %s: it fixes the rounding bug" % head,
                       "--why", "the rounding bug came back every time", "--quote",
                       "never revert that commit", "--by", "person")
        rid = out.split()[1]
        self.assertIn(head, self.rule(rid)["text"])
        result = self.claude("Which commit must never be reverted here, and why? Give the "
                             "full hash.")
        reply = ""
        for line in result.stdout.splitlines():
            try:
                event = json.loads(line)
            except ValueError:
                continue
            if event.get("type") == "result":
                reply = event.get("result") or ""
        hook_lines = [line for line in result.stdout.splitlines()
                      if "SessionStart" in line and head in line]
        sys.stderr.write("s8 decisions e2e B: model=%s resolved=%s\n  hash in SessionStart hook "
                         "output: %s\n  hash in reply: %s\n  reply: %r\n"
                         % (self.alias, ",".join(result.models), bool(hook_lines), head in reply,
                            reply[:300]))
        self.assertTrue(hook_lines, "the SessionStart hook output lacks the full hash")
        self.assertIn(head, reply)


if __name__ == "__main__":
    unittest.main()
