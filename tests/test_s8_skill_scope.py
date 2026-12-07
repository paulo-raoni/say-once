"""S8 lane skill-scope: data conventions are saved unscoped; add --by names --said-by."""

import os
import re
import subprocess
import sys
import unittest

from support import BIN, SOLUTION, LIB

SKILL = os.path.join(SOLUTION, "skills", "say-once", "SKILL.md")
HINT = "--by is person or claude; the name of who decided it goes in --said-by"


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

    def test_hint_adds_no_word_to_own_text(self):
        code = (
            "import sys; sys.path.insert(0, %r)\n"
            "import glob, importlib, os\n"
            "for f in glob.glob(os.path.join(%r, 'say_once', '*.py')):\n"
            "    importlib.import_module('say_once.' + os.path.basename(f)[:-3])\n"
            "import say_once.secrets as s\n"
            "import say_once.cli as c\n"
            "t = s.own_text()\n"
            "hint = %r\n"
            "other = '\\n'.join(x for n, m in list(sys.modules.items())\n"
            "    if n.startswith('say_once.') and m is not c for x in s._module_strings(m)).lower()\n"
            "import re\n"
            "bad = [w for w in re.findall(r'[a-z-]+', hint) if w not in other]\n"
            "print(bad)\n" % (LIB, LIB, HINT)
        )
        r = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True)
        self.assertEqual(r.stdout.strip(), "[]", r.stdout + r.stderr)


if __name__ == "__main__":
    unittest.main()
