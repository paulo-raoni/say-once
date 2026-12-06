"""A rename must never lift a block or switch off a check: only a no-check rule goes stale."""

import os
import unittest

from support import needs_git

from say_once import enforce, expire
from test_expire import ExpireCase, ctx_text

STILL = "still enforced until the person updates or retires it"


class AnchorBlock(ExpireCase):

    def renamed(self, **fields):
        self.repo()
        fields.setdefault("scope", {"paths": ["api/**"], "commands": [], "keywords": []})
        rule = self.add("Leave api/app.py alone", anchors=["api/app.py"], **fields)
        self.git("mv", "api/app.py", "api/main.py")
        self.git("commit", "-q", "-m", "rename")
        text = ctx_text(expire.on_SessionStart({"source": "startup"}, self.ctx()))
        return rule, text

    def refused(self, rule):
        target = os.path.join(self.root, "api", "other.py")
        out = enforce.on_PreToolUse({"tool_name": "Write", "tool_input": {"file_path": target}},
                                    self.ctx())
        self.assertIsNotNone(out)
        self.assertIn("blocked by rule %s" % rule["id"], str(out))

    @needs_git
    def test_two_strikes_block_survives_a_rename(self):
        rule, text = self.renamed(check={"tool": "Write", "glob": "api/**"}, mode="block",
                                  strikes=2)
        self.assertEqual(self.get(rule["id"])["status"], "active")
        self.assertIn("talks about `api/app.py`, which no longer exists", text)
        self.assertIn(STILL, text)
        self.refused(rule)

    @needs_git
    def test_anchor_and_forbid_survives_a_rename(self):
        rule, text = self.renamed(check={"tool": "Write", "glob": "api/**", "forbid": "eval("})
        self.assertEqual(self.get(rule["id"])["status"], "active")
        self.assertIn(STILL, text)

    @needs_git
    def test_block_without_a_stored_check_survives_too(self):
        rule, text = self.renamed(mode="block", strikes=2)
        self.assertEqual(self.get(rule["id"])["status"], "active")
        self.assertIn(STILL, text)

    @needs_git
    def test_no_check_rule_still_goes_stale(self):
        rule, text = self.renamed(scope={"paths": [], "commands": [], "keywords": []})
        self.assertEqual(self.get(rule["id"])["status"], "stale")
        self.assertIn("talks about `api/app.py`, which no longer exists", text)
        self.assertNotIn(STILL, text)

    @needs_git
    def test_active_again_path_unchanged(self):
        rule, _ = self.renamed(scope={"paths": [], "commands": [], "keywords": []})
        self.write("api/app.py")
        text = ctx_text(expire.on_SessionStart({"source": "startup"}, self.ctx()))
        self.assertIn("rule %s is active again" % rule["id"], text)
        self.assertEqual(self.get(rule["id"])["status"], "active")


if __name__ == "__main__":
    unittest.main()
