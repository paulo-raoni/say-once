"""S8 lane skill-scope: data conventions are saved unscoped; add --by names --said-by."""

import json
import os
import subprocess
import sys
import unittest

from support import BIN, SOLUTION, LIB

SKILL = os.path.join(SOLUTION, "skills", "say-once", "SKILL.md")


def run(*args):
    return subprocess.run([BIN] + list(args), capture_output=True, text=True, timeout=60)


class SkillScope(unittest.TestCase):
    def test_skill_names_data_conventions_as_unscoped(self):
        with open(SKILL, encoding="utf-8") as f:
            body = " ".join(f.read().split())
        self.assertIn("data conventions (time zones such as UTC, units, money in cents, naming)", body)
        self.assertIn("A `--keyword` brings the rule back only when that exact word is in the person's message", body)


class ByHint(unittest.TestCase):
    def test_add_wrong_by_names_said_by(self):
        r = run("add", "--by", "Marta", "--text", "x")
        self.assertEqual(r.returncode, 2)
        self.assertIn("--said-by", r.stderr)
        self.assertNotIn("Marta", r.stderr)

    def test_supersede_by_has_no_hint(self):
        r = run("supersede", "x", "--by")
        self.assertNotIn("--said-by", r.stderr)

    def test_hint_in_cli_is_printed_and_own_text_is_main_snapshot(self):
        # The hint is read from the real stderr, and own_text of the real modules is compared with
        # a snapshot of main's (tests/fixtures/s8_skill_scope_own_text.json, one string per line).
        r = run("add", "--by", "x", "--text", "x")
        self.assertIn("goes in --said-by", r.stderr)
        code = (
            "import sys, glob, importlib, os, json\n"
            "sys.path.insert(0, %r)\n"
            "for f in sorted(glob.glob(os.path.join(%r, 'say_once', '*.py'))):\n"
            "    importlib.import_module('say_once.' + os.path.basename(f)[:-3])\n"
            "import say_once.secrets as s\n"
            "print(json.dumps(sorted(set(s.own_text().split(chr(10))))))\n" % (LIB, LIB)
        )
        out = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True)
        now = {x for x in json.loads(out.stdout) if not x.startswith('/')}  # __file__ paths
        with open(os.path.join(os.path.dirname(__file__), "fixtures",
                               "s8_skill_scope_own_text.json"), encoding="utf-8") as f:
            main = set(json.load(f))
        self.assertEqual(sorted(now - main), [])


if __name__ == "__main__":
    unittest.main()
