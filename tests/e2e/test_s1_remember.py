"""S1 end to end: a decision stated in one session is saved and answered in the next.

Spends the owner's usage, so it skips unless SAY_ONCE_E2E=1:

    SAY_ONCE_E2E=1 python3 -B -m unittest discover -s tests/e2e -v

It runs `claude -p --model haiku` with try-plugin's flags on a sample made by
scripts/make-sample under the home folder, then removes the sample and the transcript and data
folders the runs created (found by diffing listings taken before).
"""

import json
import os
import shutil
import subprocess
import sys
import unittest
import uuid

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from support import REPO, SOLUTION  # noqa: E402

E2E = os.environ.get("SAY_ONCE_E2E") == "1"
CLAUDE_HOME = os.path.expanduser("~/.claude")
WATCHED = (os.path.join(CLAUDE_HOME, "projects"),
           os.path.join(CLAUDE_HOME, "plugins", "data"),
           os.path.join(CLAUDE_HOME, "plugins", "data", "say-once-inline"))


def listing():
    return {d: set(os.listdir(d)) if os.path.isdir(d) else None for d in WATCHED}


@unittest.skipUnless(E2E, "set SAY_ONCE_E2E=1 to run (spends usage)")
class RememberAcrossSessions(unittest.TestCase):
    def setUp(self):
        self.before = listing()
        self.sample = os.path.expanduser("~/say-once-e2e-%s" % uuid.uuid4().hex[:8])
        subprocess.run([os.path.join(REPO, "scripts", "make-sample"), self.sample], check=True,
                       stdout=subprocess.DEVNULL)

    def tearDown(self):
        shutil.rmtree(self.sample, ignore_errors=True)
        projects, data, inline = WATCHED
        after = listing()
        # Transcript folders the runs created.
        for name in (after[projects] or set()) - (self.before[projects] or set()):
            shutil.rmtree(os.path.join(projects, name), ignore_errors=True)
        # The plugin's data folder if the runs created it, else only its new children.
        if self.before[inline] is None:
            shutil.rmtree(inline, ignore_errors=True)
        else:
            for name in (after[inline] or set()) - self.before[inline]:
                shutil.rmtree(os.path.join(inline, name), ignore_errors=True)
        self.assertEqual(listing()[projects], self.before[projects])

    def claude(self, prompt):
        env = {k: v for k, v in os.environ.items()
               if k not in ("CLAUDECODE", "CLAUDE_CODE_SESSION_ID", "CLAUDE_CODE_PLUGIN_DIRS")}
        env.update(CLAUDE_CODE_DISABLE_AUTO_MEMORY="1", ENABLE_CLAUDEAI_MCP_SERVERS="false")
        r = subprocess.run(
            ["claude", "-p", "--setting-sources", "project,local", "--plugin-dir", SOLUTION,
             "--model", "haiku", "--allowedTools", "Bash Edit Write Read",
             "--output-format", "json", "--", prompt],
            cwd=self.sample, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, universal_newlines=True, timeout=600)
        self.assertEqual(r.returncode, 0, r.stderr[-500:])
        return json.loads(r.stdout)["result"]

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
        self.assertIn("broken", rule["why"])
        self.assertRegex(rule["said_at"], r"Z$")
        for top in (os.path.join(self.sample, ".say-once"),
                    os.path.join(CLAUDE_HOME, "plugins", "data", "say-once-inline")):
            for dirpath, _, names in os.walk(top):
                for name in names:
                    with open(os.path.join(dirpath, name), errors="replace") as f:
                        self.assertNotIn(token, f.read())
        with open(os.path.join(self.sample, "CLAUDE.md")) as f:
            self.assertNotIn(token, f.read())

        answer = self.claude("What did we agree about running tests, who said it and why?")
        self.assertIn("make test", answer)
        self.assertIn("broken", answer.lower())


if __name__ == "__main__":
    unittest.main()
