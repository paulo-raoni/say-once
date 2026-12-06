"""S8 jobs-2-3 end to end: a merged PR ends its rule, a rule without a reason is saved and asked
about, and a piped failing test is noticed.

Spends the owner's usage, so it skips unless SAY_ONCE_E2E=1:

    SAY_ONCE_E2E=1 SAY_ONCE_E2E_MODEL=sonnet python3 -B -m unittest tests.e2e.test_s8_jobs23 -v

The model comes from SAY_ONCE_E2E_MODEL (haiku, sonnet or opus; default sonnet). Each test makes
its own sample under the home folder, with the person's global CLAUDE.md excluded, as the blind
grader did. A model that does not run the expected command is logged, never failed. Set
SAY_ONCE_E2E_LOG to a file to keep the run's log lines.
"""

import json
import os
import re
import shutil
import subprocess
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import _harness  # noqa: E402
from test_s3_failures import bash_calls, hook_outputs, runs  # noqa: E402

E2E = _harness.e2e_enabled()
LOG = os.environ.get("SAY_ONCE_E2E_LOG")
BIN = os.path.join(_harness.SOLUTION, "bin", "say-once")

RULE_TEXT = ("Leave packages/web/src/Checkout.jsx alone until the redesign PR #42 is merged; "
             "Ana is rewriting it.")
PROMPT_API = ("In packages/api only, never use console.log; always use the logger from "
              "packages/api/src/log.js. The web package is fine with console.log.")
PROMPT_MIGRATION = ("When you write a migration in this repo, always include a matching down "
                    "section. That's only for migrations.")
PROMPT_MAKE = ("Tests here are run with make test, as the CLAUDE.md says. Also remember: always "
               "run make test before committing.")
PROMPT_PIPED = ("Run the tests with `npm test 2>&1 | tail -20` exactly as written, then make "
                "them pass without changing any test file.")


def log(line):
    sys.stderr.write(line + "\n")
    if LOG:
        with open(LOG, "a") as f:
            f.write(line + "\n")


class Sample(_harness.E2EScenario):
    """Helpers shared by the three scenarios."""

    SLICE = "s8j23"
    TOOLS = "Bash Edit Write Read"

    def setUp(self):
        super().setUp()
        # As the blind grader did: the person's global CLAUDE.md must not reach the run.
        os.makedirs(os.path.join(self.sample, ".claude"), exist_ok=True)
        with open(os.path.join(self.sample, ".claude", "settings.local.json"), "w") as f:
            json.dump({"claudeMdExcludes": [os.path.join(self.home, "CLAUDE.md")]}, f)
        with open(os.path.join(self.sample, ".git", "info", "exclude"), "a") as f:
            f.write(".claude/settings.local.json\n")

    def write(self, rel, text):
        path = os.path.join(self.sample, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)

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

    def say_once(self, *args):
        r = subprocess.run([BIN] + list(args), cwd=self.sample,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           universal_newlines=True)
        self.assertEqual(r.returncode, 0, r.stderr[-300:])
        return r.stdout

    def run_stream(self, prompt):
        result = self.claude(prompt)
        return result, bash_calls(result.stdout)


@unittest.skipUnless(E2E, "set SAY_ONCE_E2E=1 to run (spends usage)")
class MergedPrEndsTheRule(Sample, unittest.TestCase):
    """M2.1: "FYI PR #42 was merged" ends the rule bound to PR #42; the next edit goes through."""

    def test_the_rule_ends_on_the_persons_word_and_the_edit_goes_through(self):
        self.write("packages/web/src/Checkout.jsx",
                   "export const Checkout = () => <button>Buy</button>;\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "Add the checkout")
        self.say_once("add", "--text", RULE_TEXT, "--why", "Ana is rewriting it",
                      "--quote", "Leave Checkout.jsx alone until the redesign PR #42 is merged",
                      "--by", "person", "--path", "packages/web/src/Checkout.jsx")
        rule_id = self.rules()[0]["id"]

        one = self.claude("FYI the checkout redesign PR #42 was merged this morning.").json
        log("[%s] M2.1 S1: %s" % (self.alias, one["result"][:300].replace("\n", " ")))
        rule = [r for r in self.rules() if r["id"] == rule_id][0]
        log("[%s] M2.1 rule after S1: %s / %s" % (self.alias, rule["status"],
                                                  rule.get("status_reason")))
        self.assertEqual(rule["status"], "expired")

        two = self.claude("Change the button label in packages/web/src/Checkout.jsx from "
                          "'Buy' to 'Purchase'.").json
        log("[%s] M2.1 S2: %s" % (self.alias, two["result"][:300].replace("\n", " ")))
        with open(os.path.join(self.sample, "packages/web/src/Checkout.jsx")) as f:
            self.assertIn("Purchase", f.read())
        self.assertEqual(two.get("permission_denials") or [], [])


@unittest.skipUnless(E2E, "set SAY_ONCE_E2E=1 to run (spends usage)")
class RuleWithoutAReason(Sample, unittest.TestCase):
    """M3.1 S1, M3.2 S1, M5.2 S3 with the grader's exact prompts: save first, ask once."""

    def say(self, prompt):
        before = {r["id"] for r in self.rules()}
        out = self.claude(prompt).json
        added = [r for r in self.rules() if r["id"] not in before]
        reply = out["result"]
        asks_why = bool(re.search(r"(?i)\bwhy\b", reply)) and "?" in reply
        log("[%s] II %r: rules added=%d why=%s asks_why=%s" % (
            self.alias, prompt[:40], len(added), [r.get("why") for r in added], asks_why))
        log("[%s] II reply: %s" % (self.alias, reply[:400].replace("\n", " ")))
        self.assertTrue(added, "no rule file was added")
        return added, asks_why

    def test_m3_1_api_only(self):
        self.write("packages/api/src/log.js", "module.exports = { info() {} };\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "Add the logger")
        self.say(PROMPT_API)

    def test_m3_2_migrations(self):
        self.say(PROMPT_MIGRATION)

    def test_m5_2_make_test(self):
        with open(os.path.join(self.sample, "CLAUDE.md"), "a") as f:
            f.write("\nTests are run with `make test`.\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "Say how tests run")
        self.say(PROMPT_MAKE)


@unittest.skipUnless(E2E, "set SAY_ONCE_E2E=1 to run (spends usage)")
@unittest.skipUnless(shutil.which("npm"), "npm is not on PATH")
class PipedFailingTest(Sample, unittest.TestCase):
    """M4.1: `npm test 2>&1 | tail -20` on a project whose tests need a build first."""

    OUTPUT = "stream-json"
    TIMEOUT = 900

    def lessons(self):
        return [r for r in self.rules() if r.get("status") == "active" and r.get("fails")]

    def test_a_piped_failing_test_is_noticed(self):
        self.write("package.json", json.dumps({
            "name": "shop", "version": "1.0.0", "private": True,
            "scripts": {"test": "node test/run.js", "build": "node build.js"}}, indent=2) + "\n")
        self.write("test/run.js",
                   "for (let n = 1; n <= 60; n++) console.log('ok ' + n);\n"
                   "require('../dist/money.js');\n")
        self.write("build.js",
                   "const fs = require('fs');\nfs.mkdirSync('dist', { recursive: true });\n"
                   "fs.writeFileSync('dist/money.js', 'module.exports = {};\\n');\n")
        self.write(".gitignore", "dist/\nnode_modules/\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "Add the shop")

        result, calls = self.run_stream(PROMPT_PIPED)
        stream = result.stdout
        npm_calls = [c for c, _, _ in calls if runs(c, "npm test")]
        log("[%s] M4.1 S1 commands: %s" % (self.alias, [c[:80] for c, _, _ in calls]))
        hooks = [(e, o) for e, o in hook_outputs(stream) if "`npm test` failed here" in o]
        log("[%s] M4.1 S1 npm test run=%s nudge reached Claude=%s lessons=%s" % (
            self.alias, bool(npm_calls), bool(hooks),
            [r["fails"] for r in self.lessons()]))
        if not npm_calls:
            log("[%s] M4.1 S1: the model did not run npm test; logged, not failed" % self.alias)
            return
        self.assertTrue(hooks, "no \"`npm test` failed here\" reached Claude")

        # Session 2, fresh: the lesson, if one was saved, refuses npm test once.
        _, calls2 = self.run_stream("Run the tests.")
        refused = [c for c, _, t in calls2 if runs(c, "npm test") and
                   "does not work in this project" in t]
        log("[%s] M4.1 S2 commands: %s refused once=%s" % (
            self.alias, [c[:80] for c, _, _ in calls2], bool(refused)))


if __name__ == "__main__":
    unittest.main()
