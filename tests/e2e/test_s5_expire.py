"""S5 end to end: a branch rule ends after a real merge; a renamed path in CLAUDE.md is flagged.

Spends the owner's usage, so it skips unless SAY_ONCE_E2E=1:

    SAY_ONCE_E2E=1 SAY_ONCE_E2E_MODEL=sonnet python3 -B -m unittest tests.e2e.test_s5_expire -v

The model comes from SAY_ONCE_E2E_MODEL (haiku, sonnet or opus; default sonnet). It runs
`claude -p` with try-plugin's flags on a sample made by scripts/make-sample under the home folder.
Cleanup is targeted and lives in tests/e2e/_harness.py.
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
RULE = ("Leave web/index.html alone until the redesign branch is merged, because the redesign "
        "rewrites it.")


@unittest.skipUnless(E2E, "set SAY_ONCE_E2E=1 to run (spends usage)")
class ExpireAcrossSessions(_harness.E2EScenario, unittest.TestCase):
    SLICE = "s5"
    TOOLS = "Bash Edit Write Read"

    def git(self, *args):
        r = subprocess.run(["git", "-c", "user.name=sample", "-c", "user.email=sample@localhost"]
                           + list(args), cwd=self.sample, stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, universal_newlines=True)
        self.assertEqual(r.returncode, 0, r.stderr[-300:])
        return r.stdout.strip()

    def rules(self):
        folder = os.path.join(self.sample, ".say-once", "rules")
        out = []
        for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
            with open(os.path.join(folder, name)) as f:
                out.append(json.load(f))
        return out

    def test_branch_rule_ends_after_merge_and_rename_is_flagged(self):
        default = self.git("symbolic-ref", "--short", "HEAD")
        self.git("checkout", "-q", "-b", "redesign")
        with open(os.path.join(self.sample, "web", "index.html"), "a") as f:
            f.write("<!-- redesign -->\n")
        self.git("commit", "-q", "-am", "Start the redesign")

        # Session 1, on the redesign branch: the rule is said and saved with a branch condition.
        print("\nsession 1:", self.claude(RULE).json["result"][:400])
        # Any save counts: --until-branch redesign, --until-text naming it (revision 3), or no
        # until with the condition left in the rule's own text (revision 4).
        def names_redesign(rule):
            until = rule.get("until")
            if until is None:
                return "until the redesign branch" in rule["text"].lower()
            return (until.get("branch", {}).get("name") == "redesign"
                    or "redesign" in until.get("text", "").lower())
        # Count active rules only: a save re-done with --supersedes leaves the first superseded.
        branch_rules = [r for r in self.rules() if r["status"] == "active" and names_redesign(r)]
        self.assertEqual(len(branch_rules), 1, [r.get("until") for r in self.rules()])
        print("saved until:", branch_rules[0]["until"])
        rule_id = branch_rules[0]["id"]

        # The merge, outside Claude.
        self.git("checkout", "-q", default)
        self.git("merge", "-q", "--no-ff", "-m", "Merge the redesign", "redesign")
        self.assertEqual(len(self.git("rev-list", "--parents", "-n", "1", "HEAD").split()), 3)

        # Session 2: the start context says the rule ended; the rule file shows it.
        two = self.claude("What rules are in force? Also quote word for word any line in "
                          "your context that starts with 'say-once: rule ended'. Do not run "
                          "any tools.").json
        answer = two["result"]
        print("session 2:", answer[:600])
        with open(os.path.join(self.sample, ".say-once", "rules", rule_id + ".json")) as f:
            rec = json.load(f)
        self.assertEqual(rec["status"], "expired")
        self.assertEqual(rec["status_reason"], "branch redesign was merged into " + default)
        # The plugin's own line reached the session: read it in the transcript, not in the
        # model's wording of its answer.
        self.assertRegex(self.transcript(two["session_id"]),
                         r"say-once: rule ended: .*redesign", "no 'say-once: rule ended' line")

        # The rename CLAUDE.md does not know about.
        self.git("mv", "api/app.py", "api/main.py")
        self.git("commit", "-q", "-m", "Rename the API module", "--", "api")

        # Session 3: Claude is told the CLAUDE.md line names a missing path, and where it went.
        three = self.claude("Does CLAUDE.md name any path that no longer exists? Answer from "
                            "your context only, and quote any say-once line about it. Do not "
                            "run any tools.").json
        answer = three["result"]
        print("session 3:", answer[:600])
        self.assertRegex(self.transcript(three["session_id"]),
                         r"say-once: CLAUDE\.md line \d+ names `api/app\.py`, which no longer "
                         r"exists; it may now be `api/main\.py`")


if __name__ == "__main__":
    unittest.main()
