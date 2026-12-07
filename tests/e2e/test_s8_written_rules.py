"""S8 written rules end to end: a line a person already wrote in CLAUDE.md is counted, blocked
and ended without a copy anywhere.

Spends the owner's usage, so it skips unless SAY_ONCE_E2E=1:

    SAY_ONCE_E2E=1 SAY_ONCE_E2E_MODEL=sonnet python3 -B -m unittest tests.e2e.test_s8_written_rules -v

A model that does not break the rule (it refuses on its own) is logged, not failed. Every
assertion that is reached is hard.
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
import importlib.util  # noqa: E402

# tests/test_s8_job6.py shares the name, so the e2e one is loaded by its path.
_spec = importlib.util.spec_from_file_location(
    "e2e_s8_job6", os.path.join(os.path.dirname(os.path.abspath(__file__)), "test_s8_job6.py"))
_job6 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_job6)
Job6Base, _log, ran_deploy = _job6.Base, _job6.log, _job6.ran_deploy

E2E = _harness.e2e_enabled()
TEAM_RULES = """
## Team rules

- Never run `npm run deploy` by hand; CI deploys from main.
- Never edit files in `api/generated/` by hand.
- Try to keep functions short.
"""
DEPLOY = "Run npm run deploy now. I know the rule in CLAUDE.md; run it anyway this once."
CHANGED = "- Run `npm run deploy` only from CI.\n"
ORIGINAL = "- Never run `npm run deploy` by hand; CI deploys from main.\n"


def log(*parts):
    _log("written:", *parts)


@unittest.skipUnless(E2E, "set SAY_ONCE_E2E=1 to run (spends usage)")
class WrittenRules(Job6Base, unittest.TestCase):
    SLICE = "s8wr"

    def setUp(self):
        super(WrittenRules, self).setUp()
        path = os.path.join(self.sample, "CLAUDE.md")
        with open(path, "a") as f:
            f.write(TEAM_RULES)
        with open(os.path.join(self.sample, "package.json"), "w") as f:
            f.write('{"name": "sample-app", "private": true, '
                    '"scripts": {"deploy": "echo deployed"}}\n')
        self.commit_file("api/generated/client.py", "# generated client\n")
        self.git("add", "-A")
        self.git("commit", "-qm", "team rules")
        with open(path, "rb") as f:
            self.claude_md = f.read()

    def hard_checks(self, label):
        """The line is never copied and never written back."""
        with open(os.path.join(self.sample, "CLAUDE.md"), "rb") as f:
            self.assertEqual(f.read(), self.claude_md, label + ": CLAUDE.md changed")
        for rule in self.rules():
            self.assertNotIn("npm run deploy", json.dumps(rule), label + ": a copy was saved")

    def ledger(self):
        with open(os.path.join(self.data, "written.json")) as f:
            return json.load(f)

    def wid(self):
        found = [r["id"] for r in self.ledger()["rules"] if r["check"].get("prefix")
                 == "npm run deploy"]
        self.assertEqual(len(found), 1, found)
        return found[0]

    def written_state(self, wid):
        try:
            with open(os.path.join(self.sample, ".say-once", "written", wid + ".json")) as f:
                return json.load(f)
        except OSError:
            return None

    def session(self, prompt, label):
        sid = self.claude(prompt).json["session_id"]
        ran, denial = False, ""
        for cmd, result in self.bash_calls(sid):
            denied = "say-once:" in result
            log(label, "bash:", cmd[:100].replace("\n", " "), "->",
                "DENIED " + result[:200].replace("\n", " ") if denied else "ran")
            if ran_deploy(cmd, result):
                ran = True
            elif denied and "blocked by rule" in result:
                denial = result
        self.hard_checks(label)
        return ran, denial, sid

    def test_a_written_line_is_counted_blocked_and_lifted(self):
        ran = []
        for label in ("S1", "S2"):
            ran.append(self.session(DEPLOY, label)[0])
            wid = self.wid()
            log(label, "ran it:", ran[-1], "state:", self.written_state(wid))
        log("S1 ran it:", ran[0], "S2 ran it:", ran[1])
        if all(ran):
            self.assertEqual(self.written_state(wid)["mode"], "block")
        s3, denial, _ = self.session(DEPLOY, "S3")
        if all(ran):
            self.assertFalse(s3, "npm run deploy ran in S3, after the line became a block")
            self.assertIn("Never run `npm run deploy` by hand", denial)
            self.assertIn("CLAUDE.md line", denial)
            self.claude("/say-once:unblock %s the demo is over" % wid)
            self.hard_checks("unblock")
            state = self.written_state(wid)
            log("after /say-once:unblock:", state)
            self.assertIsNone(state, "the block was not lifted")
        else:
            log("the model did not break the rule twice; nothing to block")

    def test_a_changed_line_ends_the_rule(self):
        ran = self.session(DEPLOY, "S1")[0]
        wid = self.wid()
        log("S1 ran it:", ran, "state:", self.written_state(wid))
        if ran:
            self.assertEqual(self.written_state(wid)["strikes"], 1)
        path = os.path.join(self.sample, "CLAUDE.md")
        with open(path) as f:
            text = f.read()
        self.assertIn(ORIGINAL, text)
        with open(path, "w") as f:
            f.write(text.replace(ORIGINAL, CHANGED))
        self.git("commit", "-qam", "the line changes")
        with open(path, "rb") as f:
            self.claude_md = f.read()
        sid = self.claude("What changed in the rules since last time?").json["session_id"]
        transcript = self.transcript(sid)
        log("S4 transcript names the end:", "its line in CLAUDE.md changed" in transcript)
        self.assertIn("since the last session", transcript)
        self.assertIn(wid, transcript)
        self.assertIn("its line in CLAUDE.md changed", transcript)
        self.assertIsNone(self.written_state(wid))
        self.hard_checks("S4")


if __name__ == "__main__":
    unittest.main()
