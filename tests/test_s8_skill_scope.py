"""S8 lane skill-scope: data conventions are saved unscoped; add --by names --said-by."""

import json
import os
import re
import subprocess
import sys
import unittest

from support import SOLUTION, LIB, wrapper_argv

SKILL = os.path.join(SOLUTION, "skills", "say-once", "SKILL.md")


def run(*args):
    return subprocess.run(wrapper_argv(*args), capture_output=True, text=True, timeout=60)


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

    def test_hint_is_not_an_own_text_entry(self):
        # The hint is read from the real stderr; own_text (all real modules) must hold no entry
        # with the hint or its tail. ("who decided it" is excluded: remember.py's help has it.)
        r = run("add", "--by", "x", "--text", "x")
        m = re.search(r"; (--by is .*? goes in --said-by|--by is .*--said-by)", r.stderr)
        self.assertTrue(m, r.stderr)
        hint = m.group(0)[2:]
        code = (
            "import sys, glob, importlib, os, json\n"
            "sys.path.insert(0, %r)\n"
            "for f in sorted(glob.glob(os.path.join(%r, 'say_once', '*.py'))):\n"
            "    importlib.import_module('say_once.' + os.path.basename(f)[:-3])\n"
            "import say_once.secrets as s\n"
            "print(json.dumps(s.own_text().split(chr(10))))\n" % (LIB, LIB)
        )
        out = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True)
        entries = json.loads(out.stdout)
        self.assertTrue(entries)
        for needle in (hint.lower(), "goes in --said-by", "--by is person or claude"):
            self.assertEqual([e for e in entries if needle in e], [], needle)


if __name__ == "__main__":
    unittest.main()
