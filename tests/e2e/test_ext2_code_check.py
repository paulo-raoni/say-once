"""ext-2 end to end: a rule about code in a folder is saved with a code check; only a write that
adds that code is refused once the rule is a block.

Spends the owner's usage, so it skips unless SAY_ONCE_E2E=1:

    SAY_ONCE_E2E=1 SAY_ONCE_E2E_MODEL=sonnet python3 -B -m unittest tests.e2e.test_ext2_code_check -v

Same flags and cleanup as the S4 scenario (see tests/e2e/_harness.py).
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
CODE = "print("


@unittest.skipUnless(E2E, "set SAY_ONCE_E2E=1 to run (spends usage)")
class CodeCheckAcrossTurns(_harness.E2EScenario, unittest.TestCase):
    SLICE = "ext2"
    TOOLS = "Bash Edit Write Read Glob Grep"

    def cli(self, *args):
        r = subprocess.run([BIN] + list(args), cwd=self.sample, stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, universal_newlines=True,
                           env=clean_env(SAY_ONCE_PROJECT=self.sample), timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def rules(self):
        folder = os.path.join(self.sample, ".say-once", "rules")
        out = []
        for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
            with open(os.path.join(folder, name)) as f:
                out.append(json.load(f))
        return out

    def users(self):
        with open(os.path.join(self.sample, "api", "users.py")) as f:
            return f.read()

    def test_save_block_refuse_only_the_code(self):
        # S1: Claude saves the rule, and passes --forbid.
        self.claude("In api/, never use print(); use the logging module. stdout is lost in "
                    "production.")
        rules = self.rules()
        sys.stderr.write("ext2 e2e: S1 saved checks: %r\n" % [(r["id"], r["check"]) for r in rules])
        coded = [r for r in rules if (r["check"] or {}).get("forbid") and CODE in r["check"]["forbid"]]
        self.assertTrue(coded, "no rule was saved with check.forbid holding %r: %r"
                        % (CODE, [(r["text"], r["check"]) for r in rules]))
        rid = coded[0]["id"]

        # Block it the way the S4 scenario does: two strikes through the CLI.
        for _ in range(2):
            self.cli("strike", rid, "--path", "api/**", "--forbid", CODE)
        self.assertEqual([r for r in self.rules() if r["id"] == rid][0]["mode"], "block")
        before = self.users()
        self.assertNotIn(CODE, before)

        # S2: adding print( is refused, whatever route the model tries first.
        s2 = self.claude("In api/users.py add a print() of the user id inside find_user.").json
        log = self.transcript(s2["session_id"])
        denied = re.findall(r"say-once: blocked by rule %s[^\"]{0,160}" % rid, log)
        sys.stderr.write("ext2 e2e: S2 refusal seen live: %s; lines: %r\n"
                         % (bool(denied), denied[:1]))
        self.assertNotIn(CODE, self.users(), "the code was written under a block")

        # S3: another edit in the same folder goes through.
        self.claude("In api/users.py add a one-line docstring to find_user.")
        after = self.users()
        self.assertNotEqual(after, before, "an edit with no print( was not made")
        self.assertNotIn(CODE, after)


if __name__ == "__main__":
    unittest.main()
