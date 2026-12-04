"""S2 end to end: a rule scoped to api/ reaches Claude on work in api/, and not on work in web/.

Spends the owner's usage, so it skips unless SAY_ONCE_E2E=1:

    SAY_ONCE_E2E=1 SAY_ONCE_E2E_MODEL=sonnet python3 -B -m unittest tests.e2e.test_s2_scope -v

The model comes from SAY_ONCE_E2E_MODEL (haiku, sonnet or opus; default sonnet). It runs
`claude -p` with try-plugin's flags on a sample made by scripts/make-sample under the home folder.
Cleanup is targeted and lives in tests/e2e/_harness.py.
"""

import json
import os
import re
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import _harness  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from support import LIB  # noqa: E402

if LIB not in sys.path:
    sys.path.insert(0, LIB)

from say_once import scope  # noqa: E402

E2E = _harness.e2e_enabled()


@unittest.skipUnless(E2E, "set SAY_ONCE_E2E=1 to run (spends usage)")
class ScopedRuleAcrossSessions(_harness.E2EScenario, unittest.TestCase):
    SLICE = "s2"
    TOOLS = "Bash Edit Write Read Glob Grep"

    def shown(self, session_id):
        path = os.path.join(self.data, "session-%s.json" % session_id)
        if not os.path.exists(path):
            return []
        with open(path) as f:
            return json.load(f).get("shown") or []

    def test_rule_reaches_api_work_only(self):
        self.claude("From now on, in api/ every handler must check its input with a helper "
                    "called validate_payload, because bad input crashed production before.")
        rules_dir = os.path.join(self.sample, ".say-once", "rules")
        rules = []
        for name in sorted(os.listdir(rules_dir)) if os.path.isdir(rules_dir) else []:
            with open(os.path.join(rules_dir, name)) as f:
                rules.append(json.load(f))
        found = [r for r in rules if "validate_payload" in r["text"]]
        self.assertTrue(found, "no rule saved about validate_payload")
        rule = found[0]
        paths = rule["scope"]["paths"]
        self.assertTrue(any(p.startswith("api") for p in paths),
                        "rule saved without an api path scope: %r" % (rule["scope"],))
        self.assertTrue(any(scope.glob_match(p, "api/app.py", self.sample) for p in paths))
        self.assertFalse(any(scope.glob_match(p, "web/index.html", self.sample) for p in paths))

        s2 = self.claude("Add a /health handler to api/app.py.").json["session_id"]
        log = self.transcript(s2)
        how = [m.group(0)[:160] for m in re.finditer(r"say-once: (?:before this, )?the rule for "
                                                       r"`[^`]*`[^\"]*", log)]
        reached = rule["id"] in self.shown(s2) or bool(how)
        sys.stderr.write("s2 e2e: scope %r; shown in session 2: %s; hook lines: %r\n"
                         % (rule["scope"], rule["id"] in self.shown(s2), how[:2]))
        self.assertTrue(reached, "the api/ rule did not reach Claude in session 2")

        s3 = self.claude("Change the page title in web/index.html.").json["session_id"]
        sys.stderr.write("s2 e2e: shown in session 3: %r\n" % (self.shown(s3),))
        self.assertNotIn(rule["id"], self.shown(s3))
        self.assertNotIn("the rule for `", self.transcript(s3))


if __name__ == "__main__":
    unittest.main()
