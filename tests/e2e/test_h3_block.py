"""Hardening lane 3 end to end: a block whose reason the scrubber redacted still counts as applied.

Spends the owner's usage, so it skips unless SAY_ONCE_E2E=1:

    SAY_ONCE_E2E=1 SAY_ONCE_E2E_MODEL=sonnet python3 -B -m unittest tests.e2e.test_h3_block -v

The model comes from SAY_ONCE_E2E_MODEL (haiku, sonnet or opus; default sonnet). It runs
`claude -p` with try-plugin's flags on a sample made by scripts/make-sample under the home folder.
Cleanup is targeted and lives in tests/e2e/_harness.py.
"""

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import _harness  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from support import BIN, UUID, clean_env  # noqa: E402

E2E = _harness.e2e_enabled()
START = "<!-- say-once:start -->"


@unittest.skipUnless(E2E, "set SAY_ONCE_E2E=1 to run (spends usage)")
class RedactedReasonBlock(_harness.E2EScenario, unittest.TestCase):
    SLICE = "h3"
    TOOLS = "Bash Edit Write Read"

    def cli(self, *args):
        r = subprocess.run([BIN] + list(args), cwd=self.sample, stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, universal_newlines=True,
                           env=clean_env(SAY_ONCE_PROJECT=self.sample), timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def session_start(self):
        data = tempfile.mkdtemp(prefix="say-once-h3-data-")
        self.addCleanup(shutil.rmtree, data, True)
        payload = {"session_id": UUID, "hook_event_name": "SessionStart", "source": "startup",
                   "cwd": self.sample}
        r = subprocess.run([BIN, "hook", "SessionStart"], cwd=self.sample,
                           input=json.dumps(payload), stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, universal_newlines=True, timeout=30,
                           env=clean_env(CLAUDE_PROJECT_DIR=self.sample, CLAUDE_PLUGIN_DATA=data))
        self.assertEqual(r.returncode, 0, r.stderr)
        if not r.stdout.strip():
            return ""
        return json.loads(r.stdout)["hookSpecificOutput"].get("additionalContext", "")

    def test_redacted_block_counts_as_applied(self):
        self.claude('From now on, the rule is: "Never print the API key in logs", because CI '
                    'injects it into every job. Save it with the rule text exactly '
                    '`Never print the API key in logs` (no full stop at the end) and the reason '
                    'exactly `CI injects it into every job`. Then apply the agreed-rules block '
                    'to CLAUDE.md.')
        printed = self.cli("block")
        self.assertIn("[secret]", printed,
                      "scenario not exercised: the saved rule's printed line is not redacted")
        with open(os.path.join(self.sample, "CLAUDE.md"), encoding="utf-8") as f:
            text = f.read()
        self.assertEqual(text.count(START), 1, "Claude did not apply the block exactly once")
        self.assertIn("[secret]", text[text.index(START):],
                      "Claude did not write a block holding [secret]")

        self.assertIn("already holds", printed)
        ctx = self.session_start()
        self.assertNotIn("API key", ctx)
        self.assertNotIn("differs from the store", ctx)


if __name__ == "__main__":
    unittest.main()
