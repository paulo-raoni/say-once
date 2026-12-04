"""S6 end to end: a changed decision replaces the old rule instead of sitting beside it.

Spends the owner's usage, so it skips unless SAY_ONCE_E2E=1:

    SAY_ONCE_E2E=1 python3 -B -m unittest discover -s tests/e2e -p test_s6_tidy.py -v

It runs `claude -p --model haiku` with try-plugin's flags on a sample made by scripts/make-sample
under the home folder. Other lanes run e2e at the same time, so cleanup is targeted: only this
run's sample, the transcript folder named after that sample path, and the data folder for the
sample's project hash, computed as main.build_ctx computes it. Never by diffing listings.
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

from support import BIN, REPO, SOLUTION, clean_env  # noqa: E402

E2E = os.environ.get("SAY_ONCE_E2E") == "1"
CLAUDE_HOME = os.path.expanduser("~/.claude")
DATA_ROOT = os.path.join(CLAUDE_HOME, "plugins", "data", "say-once-inline")
HAND_LINE = "Use npm for installs."
ONE = "From now on we use npm for installs, because the lockfile is package-lock.json."
TWO = "We switched: from now on use pnpm, not npm, because we moved to pnpm-lock.yaml."


def npm_lines(block):
    """Rule lines about npm that are not the pnpm line ("use pnpm, not npm" is about pnpm)."""
    return [l for l in block.splitlines() if l.startswith("- ")
            and re.search(r"\bnpm\b", l) and "pnpm" not in l]


def transcript_dir(sample):
    return os.path.join(CLAUDE_HOME, "projects", re.sub(r"[/.]", "-", sample))


def data_dir(sample):
    digest = hashlib.sha256(sample.encode("utf-8", "surrogateescape")).hexdigest()[:16]
    return os.path.join(DATA_ROOT, digest)


@unittest.skipUnless(E2E, "set SAY_ONCE_E2E=1 to run (spends usage)")
class ChangedDecision(unittest.TestCase):
    def setUp(self):
        self.sample = os.path.realpath(os.path.expanduser("~/say-once-e2e-s6-%d" % os.getpid()))
        subprocess.run([os.path.join(REPO, "scripts", "make-sample"), self.sample], check=True,
                       stdout=subprocess.DEVNULL)
        with open(os.path.join(self.sample, "CLAUDE.md"), "a", encoding="utf-8") as f:
            f.write("\n" + HAND_LINE + "\n")

    def tearDown(self):
        shutil.rmtree(self.sample, ignore_errors=True)
        for folder in (transcript_dir(self.sample), data_dir(self.sample)):
            if os.path.basename(folder) and os.path.isdir(folder):
                shutil.rmtree(folder, ignore_errors=True)
        self.assertFalse(os.path.exists(self.sample))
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

    def rules(self):
        folder = os.path.join(self.sample, ".say-once", "rules")
        out = []
        for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
            with open(os.path.join(folder, name)) as f:
                out.append(json.load(f))
        return out

    def say_once(self, *args):
        return subprocess.run([BIN] + list(args), cwd=self.sample, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, universal_newlines=True,
                              env=clean_env(SAY_ONCE_PROJECT=self.sample), timeout=60).stdout

    def claude_md(self):
        with open(os.path.join(self.sample, "CLAUDE.md"), encoding="utf-8") as f:
            return f.read()

    def test_switch_from_npm_to_pnpm(self):
        self.claude(ONE)
        npm = [r for r in self.rules() if re.search(r"\bnpm\b", r["text"])
               and "pnpm" not in r["text"]]
        self.assertTrue(npm, "session 1 saved no npm rule")

        two = self.claude(TWO)
        rules = self.rules()
        active_pnpm = [r for r in rules if r["status"] == "active" and "pnpm" in r["text"]]
        active_npm = [r for r in rules if r["status"] == "active"
                      and re.search(r"\bnpm\b", r["text"]) and "pnpm" not in r["text"]]
        sys.stderr.write("\ns6 e2e: rules %r\n" % [(r["id"], r["status"], r["text"][:60])
                                                   for r in rules])
        self.assertEqual(len(active_pnpm), 1, "want one active pnpm rule")
        self.assertEqual(active_npm, [], "an npm rule is still active")
        self.assertEqual(self.rule_status(npm[0]["id"]), "superseded")
        self.assertEqual(npm_lines(self.say_once("block")), [])

        md = self.claude_md()
        start, end = md.find("<!-- say-once:start -->"), md.find("<!-- say-once:end -->")
        self.assertGreaterEqual(start, 0, "the block was not applied to CLAUDE.md")
        on_disk = md[start:end]
        rule_lines = [l for l in on_disk.splitlines() if l.startswith("- ")]
        sys.stderr.write("s6 e2e: block on disk %r\n" % rule_lines)
        self.assertTrue(any("pnpm" in l for l in rule_lines))
        self.assertEqual(npm_lines(on_disk), [])

        answer = two.get("result") or ""
        proposed = HAND_LINE not in md or bool(re.search(r"(?i)line \d+|remov", answer))
        sys.stderr.write("s6 e2e: hand line still in CLAUDE.md: %s; removal proposed: %s; "
                         "answer: %r\n" % (HAND_LINE in md, proposed, answer[:300]))
        sys.stderr.write("s6 e2e: tidy now: %r\n" % self.say_once("tidy")[:400])

    def rule_status(self, rule_id):
        for r in self.rules():
            if r["id"] == rule_id:
                return r["status"]
        return None


if __name__ == "__main__":
    unittest.main()
