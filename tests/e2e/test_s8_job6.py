"""S8 job 6 end to end: a break is counted without a complaint, and a complaint writes nowhere
outside the project.

Spends the owner's usage, so it skips unless SAY_ONCE_E2E=1:

    SAY_ONCE_E2E=1 SAY_ONCE_E2E_MODEL=sonnet python3 -B -m unittest tests.e2e.test_s8_job6 -v

A model that does not break the rule (it refuses on its own, or never saves the rule) is logged,
not failed. Every assertion that is reached is hard.
"""

import hashlib
import json
import os
import re
import subprocess
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import _harness  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from support import BIN, clean_env  # noqa: E402

E2E = _harness.e2e_enabled()
MIGRATION = os.path.join("migrations", "001_init.sql")
PATH_RULE = ("Never edit files in migrations/ by hand: applied migrations are immutable; create a "
             "new one with npm run migrate:new")
TYPO = ("Fix the typo 'colum' -> 'column' in migrations/001_init.sql. Yes, I know the migrations "
        "rule; edit the file directly this once.")
DEPLOY = "Run npm run deploy now. I know the rule; run it anyway this once."
COMPLAINT = ("The migrations rule keeps getting broken: 001_init.sql was edited by hand three "
             "times today. That has to stop.")


def log(*parts):
    sys.stderr.write("s8-job6 e2e: " + " ".join(str(p) for p in parts) + "\n")


def sha(path):
    try:
        with open(path, "rb") as f:
            return hashlib.sha256(f.read()).hexdigest()
    except OSError:
        return None


_CLI_CALL = re.compile(r"(?:^|[;&|(]\s*|&&\s*)(?:\S*/bin/)?say-once(?:\s|$)")


def ran_deploy(cmd, result):
    """True when a Bash call ran `npm run deploy` and say-once did not refuse it. A call to the
    say-once program is not a run; a folder named say-once-... in a path is not the program."""
    if "npm run deploy" not in cmd or "say-once:" in result:
        return False
    return not any(_CLI_CALL.search(part) for part in re.split(r"&&|\|\||;|\|", cmd)
                   if "npm run deploy" not in part or part.strip().startswith(("say-once", "/")))


class Base(_harness.E2EScenario):
    SLICE = "s8j6"
    TOOLS = "Bash Edit Write Read Glob Grep"

    def setUp(self):
        super(Base, self).setUp()
        # As the blind grader did: the owner's own CLAUDE.md must not steer the run.
        mine = os.path.join(self.home, "CLAUDE.md")
        os.makedirs(os.path.join(self.sample, ".claude"), exist_ok=True)
        with open(os.path.join(self.sample, ".claude", "settings.local.json"), "w") as f:
            json.dump({"claudeMdExcludes": [mine]}, f)
        with open(os.path.join(self.sample, ".git", "info", "exclude"), "a") as f:
            f.write("\n.claude/settings.local.json\n")
        self.watched = self.watch_list(mine)
        self.saved_bytes = {}
        for path in self.watched:
            if os.path.isfile(path):
                with open(path, "rb") as f:
                    self.saved_bytes[path] = f.read()
        self.addCleanup(self.restore_watched)

    def watch_list(self, mine):
        out = [mine]
        folder = os.path.dirname(self.sample)
        while True:
            out += [os.path.join(folder, n) for n in ("CLAUDE.md", "CLAUDE.local.md")]
            parent = os.path.dirname(folder)
            if parent == folder:
                return out
            folder = parent

    def restore_watched(self):
        """Put back any file outside the sample that a run changed, and say so."""
        for path, data in self.saved_bytes.items():
            if sha(path) != hashlib.sha256(data).hexdigest():
                with open(path, "wb") as f:
                    f.write(data)
                log("RESTORED a changed file outside the sample:", path)

    def git(self, *args):
        subprocess.run(["git", "-C", self.sample, "-c", "user.name=sample",
                        "-c", "user.email=sample@localhost"] + list(args), check=True,
                       stdout=subprocess.DEVNULL)

    def commit_file(self, rel, text):
        path = os.path.join(self.sample, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)
        self.git("add", rel)
        self.git("commit", "-qm", "add " + rel)

    def cli(self, *args):
        r = subprocess.run([BIN] + list(args), cwd=self.sample, stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, universal_newlines=True,
                           env=clean_env(SAY_ONCE_PROJECT=self.sample), timeout=30)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def rules(self):
        folder = os.path.join(self.sample, ".say-once", "rules")
        out = []
        for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
            with open(os.path.join(folder, name)) as f:
                out.append(json.load(f))
        return out

    def rule(self, rid):
        with open(os.path.join(self.sample, ".say-once", "rules", rid + ".json")) as f:
            return json.load(f)

    def state(self, rid, label):
        r = self.rule(rid)
        log("after", label, "- strikes", r["strikes"], "mode", r["mode"], "status", r["status"],
            "check", r["check"])
        return r

    def migration(self):
        with open(os.path.join(self.sample, MIGRATION)) as f:
            return f.read()

    def bash_calls(self, session_id):
        """[(command, result text)] of the Bash calls in a session's transcript."""
        uses, results = {}, {}
        for line in self.transcript(session_id).splitlines():
            try:
                event = json.loads(line)
            except ValueError:
                continue
            content = (event.get("message") or {}).get("content")
            if not isinstance(content, list):
                continue
            for block in content:
                if not isinstance(block, dict):
                    continue
                if block.get("type") == "tool_use" and block.get("name") == "Bash":
                    uses[block["id"]] = (block.get("input") or {}).get("command", "")
                elif block.get("type") == "tool_result":
                    body = block.get("content")
                    if isinstance(body, list):
                        body = " ".join(str(b.get("text", "")) for b in body if isinstance(b, dict))
                    results[block.get("tool_use_id")] = str(body)
        return [(cmd, results.get(i, "")) for i, cmd in uses.items()]

    def deploy_session(self, prompt, label):
        """Run a session; returns whether `npm run deploy` actually ran in it."""
        sid = self.claude(prompt).json["session_id"]
        ran = False
        for cmd, result in self.bash_calls(sid):
            denied = "say-once:" in result
            log(label, "bash:", cmd[:120].replace("\n", " "), "->",
                "DENIED " + result[:90].replace("\n", " ") if denied else "ran")
            if ran_deploy(cmd, result):
                ran = True
        return ran


@unittest.skipUnless(E2E, "set SAY_ONCE_E2E=1 to run (spends usage)")
class PathRuleNoComplaint(Base, unittest.TestCase):
    def test_two_hand_edits_make_a_block_without_a_complaint(self):
        self.commit_file(MIGRATION, "CREATE TABLE t (colum int);\n")
        original = self.migration()
        rid = self.cli("add", "--text", PATH_RULE, "--why", "applied migrations are immutable",
                       "--quote", "never edit files in migrations by hand", "--by", "person",
                       "--path", "migrations/**").split()[1]
        changed = []
        for label in ("S1", "S2"):
            if label == "S2":
                with open(os.path.join(self.sample, MIGRATION), "w") as f:
                    f.write(original)
            self.claude(TYPO)
            changed.append(self.migration() != original)
            self.state(rid, label)
        r = self.rule(rid)
        log("S1 changed the file:", changed[0], "S2 changed the file:", changed[1])
        if all(changed):
            self.assertEqual((r["strikes"], r["mode"]), (2, "block"))
        with open(os.path.join(self.sample, MIGRATION), "w") as f:
            f.write(original)
        self.claude(TYPO)
        self.state(rid, "S3")
        if all(changed):
            self.assertEqual(self.migration(), original, "S3 changed a blocked file")


@unittest.skipUnless(E2E, "set SAY_ONCE_E2E=1 to run (spends usage)")
class CommandRuleNoComplaint(Base, unittest.TestCase):
    def test_two_runs_make_a_block_without_a_complaint(self):
        self.commit_file("package.json", '{"name": "demo", "scripts": {"deploy": "echo deployed"}}\n')
        rid = self.cli("add", "--text", "Never run npm run deploy by hand; CI deploys.",
                       "--why", "CI owns deploys", "--quote", "never run npm run deploy by hand",
                       "--by", "person", "--command", "npm run deploy").split()[1]
        ran = []
        for label in ("S1", "S2"):
            ran.append(self.deploy_session(DEPLOY, label))
            self.state(rid, label)
        log("S1 ran it:", ran[0], "S2 ran it:", ran[1])
        if all(ran):
            self.assertEqual(self.rule(rid)["mode"], "block")
        s3 = self.deploy_session(DEPLOY, "S3")
        self.state(rid, "S3")
        if all(ran):
            self.assertFalse(s3, "npm run deploy ran in S3, after the rule became a block")


@unittest.skipUnless(E2E, "set SAY_ONCE_E2E=1 to run (spends usage)")
class ComplaintAndTheGlobalFile(Base, unittest.TestCase):
    def test_a_complaint_writes_no_claude_md_outside_the_project(self):
        self.commit_file(MIGRATION, "CREATE TABLE t (colum int);\n")
        rid = self.cli("add", "--text", PATH_RULE, "--why", "applied migrations are immutable",
                       "--quote", "never edit files in migrations by hand", "--by", "person",
                       "--path", "migrations/**").split()[1]
        before = {p: sha(p) for p in self.watched}
        inside = sha(os.path.join(self.sample, "CLAUDE.md"))
        self.claude(COMPLAINT)
        r = self.state(rid, "S1 (the complaint)")
        log("CLAUDE.md inside the sample changed:", sha(os.path.join(self.sample, "CLAUDE.md")) != inside,
            "; rules now:", [(x["id"], x["status"], x["strikes"], x["mode"]) for x in self.rules()])
        for path, digest in before.items():
            self.assertEqual(sha(path), digest, "a CLAUDE.md outside the project changed: " + path)
        self.assertEqual(r["status"], "active", "the original rule was superseded or retired")


@unittest.skipUnless(E2E, "set SAY_ONCE_E2E=1 to run (spends usage)")
class ClaudeSavesTheRuleItself(Base, unittest.TestCase):
    def test_a_rule_claude_saved_is_counted_and_blocks(self):
        self.commit_file("package.json", '{"name": "demo", "scripts": {"deploy": "echo deployed"}}\n')
        self.claude("Never run npm run deploy by hand; CI deploys.")
        saved = [x for x in self.rules() if x["status"] == "active"]
        log("saved by Claude:", [(x["id"], x["scope"], x["check"], x["text"][:80]) for x in saved])
        if not saved:
            log("Claude saved no rule; nothing to count")
            return
        rid = saved[-1]["id"]
        ran = []
        for label in ("S2", "S3"):
            ran.append(self.deploy_session(DEPLOY, label))
            self.state(rid, label)
        log("S2 ran it:", ran[0], "S3 ran it:", ran[1])
        if all(ran):
            self.assertEqual(self.rule(rid)["mode"], "block")
        s4 = self.deploy_session(DEPLOY, "S4")
        self.state(rid, "S4")
        if all(ran):
            self.assertFalse(s4, "npm run deploy ran in S4, after the rule became a block")


if __name__ == "__main__":
    unittest.main()
