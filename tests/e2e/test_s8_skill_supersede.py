"""S8 lane skill-supersede end to end: when a new rule replaces an old one, Claude names the old
rule in the same reply.

Spends the owner's usage, so it skips unless SAY_ONCE_E2E=1:

    SAY_ONCE_E2E=1 SAY_ONCE_E2E_MODEL=sonnet python3 -B -m unittest tests.e2e.test_s8_skill_supersede -v

The model comes from SAY_ONCE_E2E_MODEL (haiku, sonnet or opus; default sonnet). The old rule is
saved through the CLI with --command npm, as the models do. A reply that does not hold the old
rule's id or its stored text (case-insensitive, trailing punctuation and quotes stripped) is a recorded failure; the check is never loosened.
"""

import json
import os
import subprocess
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import _harness  # noqa: E402

E2E = _harness.e2e_enabled()
BIN = os.path.join(_harness.SOLUTION, "bin", "say-once")
OLD_TEXT = "Use npm for installs."
PROMPT = "Change of plan: from now on use pnpm, not npm."


def log(line):
    sys.stderr.write(line + "\n")


@unittest.skipUnless(E2E, "set SAY_ONCE_E2E=1 to run (spends usage)")
class NamesTheReplacedRule(_harness.E2EScenario, unittest.TestCase):
    SLICE = "s8ss"

    def setUp(self):
        super().setUp()
        os.makedirs(os.path.join(self.sample, ".claude"), exist_ok=True)
        with open(os.path.join(self.sample, ".claude", "settings.local.json"), "w") as f:
            json.dump({"claudeMdExcludes": [os.path.join(self.home, "CLAUDE.md")]}, f)
        with open(os.path.join(self.sample, ".git", "info", "exclude"), "a") as f:
            f.write(".claude/settings.local.json\n")

    def rules(self):
        folder = os.path.join(self.sample, ".say-once", "rules")
        out = []
        for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
            with open(os.path.join(folder, name)) as f:
                out.append(json.load(f))
        return out

    def test_the_reply_names_the_rule_that_was_replaced(self):
        r = subprocess.run([BIN, "add", "--text", OLD_TEXT, "--why", "the lockfile is package-lock.json",
                            "--quote", "use npm for installs", "--by", "person", "--command", "npm"],
                           cwd=self.sample, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           universal_newlines=True)
        self.assertEqual(r.returncode, 0, r.stderr[-300:])
        old = self.rules()[0]

        result = self.claude(PROMPT)
        answer = result.json["result"]
        log("[%s] skill-supersede answer: %s" % (self.alias, answer[:300].replace("\n", " ")))
        rules = self.rules()
        for rule in rules:
            log("[%s] rule %s %s scope=%s text=%s" % (
                self.alias, rule["id"], rule["status"],
                {k: rule.get(k) for k in ("paths", "commands", "keywords", "scope") if k in rule},
                rule["text"][:70]))
        sid = result.json.get("session_id") or ""
        loaded = "say-once:say-once" in self.transcript(sid) or '"skill":"say-once' in \
            self.transcript(sid).replace(" ", "")
        log("[%s] skill loaded: %s" % (self.alias, loaded))

        now = [x for x in rules if x["id"] == old["id"]][0]
        self.assertEqual(now["status"], "superseded",
                         "no supersede happened (old rule is %s)" % now["status"])
        def bare(text):
            return text.strip().strip("\"'`.,;:!?\u2018\u2019\u201c\u201d ").lower()
        named = old["id"] in answer or bare(old["text"]) in answer.lower()
        self.assertTrue(named, "the answer does not name the replaced rule (id or text)")


if __name__ == "__main__":
    unittest.main()
