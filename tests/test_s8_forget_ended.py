"""S8 lane forget-ended: `forget` leaves a rule that has already ended as it is. Expired, retired
and superseded rules are untouched; active and stale rules are still retired."""

import json
import os
import unittest

import support
from support import ProjectCase

from test_hardening_3 import MARK, BlockCase

REASON = "the person said PR #42 was merged"


class ForgetEnded(BlockCase):
    def rule_path(self, rule_id):
        return os.path.join(self.proj, ".say-once", "rules", rule_id + ".json")

    def rec(self, rule_id):
        with open(self.rule_path(rule_id)) as f:
            return json.load(f)

    def make(self, status, reason=REASON):
        rid = self.add_rule("Run the tests with make test", "the npm script is broken")
        rec = self.rec(rid)
        rec["status"] = status
        rec["status_reason"] = reason
        with open(self.rule_path(rid), "w") as f:
            json.dump(rec, f)
        return rid

    def assert_untouched(self, status):
        rid = self.make(status)
        before = self.rec(rid)
        r = self.cli("forget", rid, "--why", "a different reason")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.rec(rid), before)
        self.assertIn("rule %s already ended (%s: %s); nothing changed" % (rid, status, REASON),
                      r.stdout)
        self.assertNotIn("retired " + rid, r.stdout)

    def test_expired_rule_is_left_as_it_is(self):
        self.assert_untouched("expired")

    def test_superseded_rule_is_left_as_it_is(self):
        self.assert_untouched("superseded")

    def test_retired_rule_keeps_its_reason(self):
        self.assert_untouched("retired")

    def test_active_rule_is_still_retired(self):
        rid = self.make("active", "")
        r = self.cli("forget", rid, "--why", "no longer true")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("retired " + rid, r.stdout)
        self.assertEqual(self.rec(rid)["status"], "retired")
        self.assertEqual(self.rec(rid)["status_reason"], "no longer true")

    def test_stale_rule_is_still_retired(self):
        """Passes on main by design: a stale rule is paused, not ended."""
        rid = self.make("stale", "never came up in 10 sessions")
        r = self.cli("forget", rid)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("retired " + rid, r.stdout)
        self.assertEqual(self.rec(rid)["status"], "retired")

    def test_ended_rule_still_in_the_block_prints_the_report(self):
        rid = self.add_rule("Run the tests with make test", "the npm script is broken")
        self.apply_block()
        rec = self.rec(rid)
        rec["status"] = "expired"
        rec["status_reason"] = REASON
        with open(self.rule_path(rid), "w") as f:
            json.dump(rec, f)
        before = self.rec(rid)
        out = self.cli("forget", rid).stdout
        self.assertIn("already ended (expired: %s)" % REASON, out)
        self.assertIn(MARK, out)
        self.assertEqual(self.rec(rid), before)


if __name__ == "__main__":
    unittest.main()
