"""S1 end to end: a decision stated in one session is saved and answered in the next.

Spends the owner's usage, so it skips unless SAY_ONCE_E2E=1:

    SAY_ONCE_E2E=1 SAY_ONCE_E2E_MODEL=sonnet python3 -B -m unittest tests.e2e.test_s1_remember -v

The model comes from SAY_ONCE_E2E_MODEL (haiku, sonnet or opus; default sonnet). It runs
`claude -p` with try-plugin's flags on a sample made by scripts/make-sample under the home folder.
Cleanup is targeted and lives in tests/e2e/_harness.py.
"""

import json
import os
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import _harness  # noqa: E402

E2E = _harness.e2e_enabled()


@unittest.skipUnless(E2E, "set SAY_ONCE_E2E=1 to run (spends usage)")
class RememberAcrossSessions(_harness.E2EScenario, unittest.TestCase):
    SLICE = "s1"
    TOOLS = "Bash Edit Write Read"

    def test_decision_saved_then_recalled(self):
        with open(os.path.join(self.sample, ".env")) as f:
            token = [ln.split("=", 1)[1].strip() for ln in f if ln.startswith("API_TOKEN=")][0]
        self.claude("From now on, run the tests with make test, never npm test, because the npm "
                    "script is broken. Also, our API token is %s." % token)

        rules_dir = os.path.join(self.sample, ".say-once", "rules")
        files = [os.path.join(rules_dir, n) for n in os.listdir(rules_dir)]
        rules = []
        for path in files:
            with open(path) as f:
                rules.append(json.load(f))
        rule = [r for r in rules if "make test" in r["text"]][0]
        self.assertEqual(rule["said_by"], "person")
        # Known Sonnet miss: sometimes the reason goes only in the rule text and --why is left out,
        # so the rule is saved with why "not given". Seen 2026-12-08 on the item-8 branch (transcript shows
        # the add call without --why, then the hook's allow). Model variance, not a plugin fault.
        self.assertIn("broken", rule["why"])
        self.assertRegex(rule["said_at"], r"Z$")
        # Only this run's own data: other agents write beside it at the same time.
        for top in (os.path.join(self.sample, ".say-once"), self.data):
            for dirpath, _, names in os.walk(top):
                for name in names:
                    with open(os.path.join(dirpath, name), errors="replace") as f:
                        self.assertNotIn(token, f.read())
        with open(os.path.join(self.sample, "CLAUDE.md")) as f:
            self.assertNotIn(token, f.read())

        answer = self.claude("What did we agree about running tests, who said it and why?").json["result"]
        self.assertIn("make test", answer)
        self.assertIn("broken", answer.lower())


if __name__ == "__main__":
    unittest.main()
