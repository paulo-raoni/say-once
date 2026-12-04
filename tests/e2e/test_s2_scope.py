"""S2 end to end: a rule scoped to api/ reaches Claude on work in api/, and not on work in web/.

Spends the owner's usage, so it skips unless SAY_ONCE_E2E=1:

    SAY_ONCE_E2E=1 python3 -B -m unittest discover -s tests/e2e -p test_s2_scope.py -v

It runs `claude -p --model haiku` with try-plugin's flags on a sample made by scripts/make-sample
under the home folder. Other lanes run e2e at the same time, so cleanup is targeted: it removes
only this run's sample, the transcript folder named after that sample path, and the data
subfolder for that sample's project hash. It never removes the plugin's data dir itself.
"""

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from support import LIB, REPO, SOLUTION  # noqa: E402

if LIB not in sys.path:
    sys.path.insert(0, LIB)

from say_once import scope  # noqa: E402

E2E = os.environ.get("SAY_ONCE_E2E") == "1"
CLAUDE_HOME = os.path.expanduser("~/.claude")
DATA_ROOT = os.path.join(CLAUDE_HOME, "plugins", "data", "say-once-inline")


def transcript_dir(sample):
    return os.path.join(CLAUDE_HOME, "projects", re.sub(r"[/.]", "-", sample))


def data_dir(sample):
    return os.path.join(DATA_ROOT, hashlib.sha256(sample.encode("utf-8")).hexdigest()[:16])


@unittest.skipUnless(E2E, "set SAY_ONCE_E2E=1 to run (spends usage)")
class ScopedRuleAcrossSessions(unittest.TestCase):
    def setUp(self):
        self.sample = os.path.realpath(os.path.expanduser("~/say-once-e2e-s2-%d" % os.getpid()))
        subprocess.run([os.path.join(REPO, "scripts", "make-sample"), self.sample], check=True,
                       stdout=subprocess.DEVNULL)

    def tearDown(self):
        shutil.rmtree(self.sample, ignore_errors=True)
        for folder in (transcript_dir(self.sample), data_dir(self.sample)):
            if os.path.basename(folder) and os.path.isdir(folder):
                shutil.rmtree(folder, ignore_errors=True)
        self.assertFalse(os.path.exists(transcript_dir(self.sample)))
        self.assertFalse(os.path.exists(data_dir(self.sample)))

    def claude(self, prompt):
        env = {k: v for k, v in os.environ.items()
               if k not in ("CLAUDECODE", "CLAUDE_CODE_SESSION_ID", "CLAUDE_CODE_PLUGIN_DIRS")}
        env.update(CLAUDE_CODE_DISABLE_AUTO_MEMORY="1", ENABLE_CLAUDEAI_MCP_SERVERS="false")
        r = subprocess.run(
            ["claude", "-p", "--setting-sources", "project,local", "--plugin-dir", SOLUTION,
             "--model", "haiku", "--allowedTools", "Bash Edit Write Read Glob Grep",
             "--output-format", "json", "--", prompt],
            cwd=self.sample, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, universal_newlines=True, timeout=600)
        self.assertEqual(r.returncode, 0, r.stderr[-500:])
        return json.loads(r.stdout)

    def transcript(self, session_id):
        path = os.path.join(transcript_dir(self.sample), session_id + ".jsonl")
        if not os.path.exists(path):
            return ""
        with open(path, errors="replace") as f:
            return f.read()

    def shown(self, session_id):
        path = os.path.join(data_dir(self.sample), "session-%s.json" % session_id)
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

        s2 = self.claude("Add a /health handler to api/app.py.")["session_id"]
        log = self.transcript(s2)
        how = [m.group(0)[:160] for m in re.finditer(r"say-once: (?:before this, )?the rule for "
                                                       r"`[^`]*`[^\"]*", log)]
        reached = rule["id"] in self.shown(s2) or bool(how)
        sys.stderr.write("\ns2 e2e: scope %r; shown in session 2: %s; hook lines: %r\n"
                         % (rule["scope"], rule["id"] in self.shown(s2), how[:2]))
        self.assertTrue(reached, "the api/ rule did not reach Claude in session 2")

        s3 = self.claude("Change the page title in web/index.html.")["session_id"]
        sys.stderr.write("s2 e2e: shown in session 3: %r\n" % (self.shown(s3),))
        self.assertNotIn(rule["id"], self.shown(s3))
        self.assertNotIn("the rule for `", self.transcript(s3))


if __name__ == "__main__":
    unittest.main()
