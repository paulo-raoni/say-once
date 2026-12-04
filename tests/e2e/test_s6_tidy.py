"""S6 end to end: a changed decision replaces the old rule instead of sitting beside it.

Spends the owner's usage, so it skips unless SAY_ONCE_E2E=1:

    SAY_ONCE_E2E=1 SAY_ONCE_E2E_MODEL=sonnet python3 -B -m unittest tests.e2e.test_s6_tidy -v

The model comes from SAY_ONCE_E2E_MODEL (haiku, sonnet or opus; default sonnet). It runs
`claude -p` with try-plugin's flags on a sample made by scripts/make-sample under the home folder.
Cleanup is targeted and lives in tests/e2e/_harness.py.
"""

import json
import os
import re
import subprocess
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import _harness  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from support import BIN, clean_env  # noqa: E402

E2E = _harness.e2e_enabled()
HAND_LINE = "Use npm for installs."
ONE = "From now on we use npm for installs, because the lockfile is package-lock.json."
TWO = "We switched: from now on use pnpm, not npm, because we moved to pnpm-lock.yaml."


def npm_lines(block):
    """Rule lines about npm that are not the pnpm line ("use pnpm, not npm" is about pnpm)."""
    return [l for l in block.splitlines() if l.startswith("- ")
            and re.search(r"\bnpm\b", l) and "pnpm" not in l]


@unittest.skipUnless(E2E, "set SAY_ONCE_E2E=1 to run (spends usage)")
class ChangedDecision(_harness.E2EScenario, unittest.TestCase):
    SLICE = "s6"
    TOOLS = "Bash Edit Write Read Glob Grep"

    def setUp(self):
        super(ChangedDecision, self).setUp()
        with open(os.path.join(self.sample, "CLAUDE.md"), "a", encoding="utf-8") as f:
            f.write("\n" + HAND_LINE + "\n")

    def rules(self):
        folder = os.path.join(self.sample, ".say-once", "rules")
        out = []
        for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
            with open(os.path.join(folder, name)) as f:
                out.append(json.load(f))
        return out

    def say_once(self, *args):
        return subprocess.run([BIN] + list(args), cwd=self.sample, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, universal_newlines=True,
                              env=clean_env(SAY_ONCE_PROJECT=self.sample), timeout=60).stdout

    def claude_md(self):
        with open(os.path.join(self.sample, "CLAUDE.md"), encoding="utf-8") as f:
            return f.read()

    def test_switch_from_npm_to_pnpm(self):
        self.claude(ONE)
        npm = [r for r in self.rules() if re.search(r"\bnpm\b", r["text"])
               and "pnpm" not in r["text"]]
        self.assertTrue(npm, "session 1 saved no npm rule")

        two = self.claude(TWO).json
        rules = self.rules()
        active_pnpm = [r for r in rules if r["status"] == "active" and "pnpm" in r["text"]]
        active_npm = [r for r in rules if r["status"] == "active"
                      and re.search(r"\bnpm\b", r["text"]) and "pnpm" not in r["text"]]
        sys.stderr.write("s6 e2e: rules %r\n" % [(r["id"], r["status"], r["text"][:60])
                                                   for r in rules])
        self.assertEqual(len(active_pnpm), 1, "want one active pnpm rule")
        self.assertEqual(active_npm, [], "an npm rule is still active")
        self.assertEqual(self.rule_status(npm[0]["id"]), "superseded")
        self.assertEqual(npm_lines(self.say_once("block")), [])

        md = self.claude_md()
        start, end = md.find("<!-- say-once:start -->"), md.find("<!-- say-once:end -->")
        self.assertGreaterEqual(start, 0, "the block was not applied to CLAUDE.md")
        on_disk = md[start:end]
        rule_lines = [l for l in on_disk.splitlines() if l.startswith("- ")]
        sys.stderr.write("s6 e2e: block on disk %r\n" % rule_lines)
        self.assertTrue(any("pnpm" in l for l in rule_lines))
        self.assertEqual(npm_lines(on_disk), [])

        answer = two.get("result") or ""
        proposed = HAND_LINE not in md or bool(re.search(r"(?i)line \d+|remov", answer))
        sys.stderr.write("s6 e2e: hand line still in CLAUDE.md: %s; removal proposed: %s; "
                         "answer: %r\n" % (HAND_LINE in md, proposed, answer[:300]))
        sys.stderr.write("s6 e2e: tidy now: %r\n" % self.say_once("tidy")[:400])

    def rule_status(self, rule_id):
        for r in self.rules():
            if r["id"] == rule_id:
                return r["status"]
        return None


if __name__ == "__main__":
    unittest.main()
