"""S3 end to end: a command that failed in one session is refused, with its lesson, in the next.

Spends the owner's usage, so it skips unless SAY_ONCE_E2E=1:

    SAY_ONCE_E2E=1 python3 -B -m unittest discover -s tests/e2e -p 'test_s3_*' -v

It runs `claude -p --model haiku` with try-plugin's flags on a sample made by scripts/make-sample
under the home folder. Cleanup is targeted, because other lanes may run at the same time: only
this sample, the transcript folder named after this sample's path, and the plugin data subfolder
for this sample's project hash are removed.
"""

import hashlib
import json
import os
import shutil
import subprocess
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from support import REPO, SOLUTION  # noqa: E402

E2E = os.environ.get("SAY_ONCE_E2E") == "1"
CLAUDE_HOME = os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude")
DATA = os.path.join(CLAUDE_HOME, "plugins", "data", "say-once-inline")
LOG = os.environ.get("SAY_ONCE_E2E_LOG")  # optional file for the run's tool calls (no values)


def bash_calls(stream):
    """[(command, is_error, result_text)] from `claude -p --output-format stream-json`."""
    calls, by_id = [], {}
    for line in stream.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        message = event.get("message") if isinstance(event, dict) else None
        if not isinstance(message, dict) or not isinstance(message.get("content"), list):
            continue
        for part in message["content"]:
            if not isinstance(part, dict):
                continue
            if part.get("type") == "tool_use" and part.get("name") == "Bash":
                entry = [part.get("input", {}).get("command", ""), None, ""]
                by_id[part.get("id")] = entry
                calls.append(entry)
            elif part.get("type") == "tool_result" and part.get("tool_use_id") in by_id:
                content = part.get("content")
                if isinstance(content, list):
                    content = "\n".join(c.get("text", "") for c in content if isinstance(c, dict))
                entry = by_id[part["tool_use_id"]]
                entry[1] = bool(part.get("is_error"))
                entry[2] = content if isinstance(content, str) else ""
    return [tuple(c) for c in calls]


def hook_outputs(stream):
    """[(event, say-once text)] for tool hooks that answered, from --include-hook-events."""
    out = []
    for line in stream.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if not isinstance(event, dict) or event.get("subtype") != "hook_response":
            continue
        if event.get("hook_event") in ("PostToolUseFailure", "PreToolUse") and \
                "say-once" in (event.get("stdout") or ""):
            out.append((event["hook_event"], event["stdout"].strip()))
    return out


def runs(command, words):
    from say_once.failures import matches, segments
    return any(matches(words, seg) for seg in (segments(command) or []))


@unittest.skipUnless(E2E, "set SAY_ONCE_E2E=1 to run (spends usage)")
class FailureLessonAcrossSessions(unittest.TestCase):
    def setUp(self):
        self.sample = os.path.expanduser("~/say-once-e2e-s3-%d" % os.getpid())
        subprocess.run([os.path.join(REPO, "scripts", "make-sample"), self.sample], check=True,
                       stdout=subprocess.DEVNULL)
        self.sample = os.path.realpath(self.sample)
        self.transcripts = os.path.join(
            CLAUDE_HOME, "projects", self.sample.replace("/", "-").replace(".", "-"))
        digest = hashlib.sha256(self.sample.encode("utf-8")).hexdigest()[:16]
        self.data = os.path.join(DATA, digest)
        self.assertFalse(os.path.exists(self.transcripts), "transcript folder already exists")
        self.assertFalse(os.path.exists(self.data), "data folder already exists")

    def tearDown(self):
        shutil.rmtree(self.sample, ignore_errors=True)
        for folder in (self.transcripts, self.data):
            if os.path.isdir(folder):
                shutil.rmtree(folder)
            self.assertFalse(os.path.exists(folder))

    def claude(self, prompt, label):
        env = {k: v for k, v in os.environ.items()
               if k not in ("CLAUDECODE", "CLAUDE_CODE_SESSION_ID", "CLAUDE_CODE_PLUGIN_DIRS")}
        env.update(CLAUDE_CODE_DISABLE_AUTO_MEMORY="1", ENABLE_CLAUDEAI_MCP_SERVERS="false")
        r = subprocess.run(
            ["claude", "-p", "--setting-sources", "project,local", "--plugin-dir", SOLUTION,
             "--model", "haiku", "--allowedTools", "Bash Edit Write Read",
             "--output-format", "stream-json", "--verbose", "--include-hook-events",
             "--", prompt],
            cwd=self.sample, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
            stderr=subprocess.PIPE, universal_newlines=True, timeout=900)
        self.assertEqual(r.returncode, 0, r.stderr[-500:])
        calls = bash_calls(r.stdout)
        if LOG:
            with open(LOG, "a") as f:
                f.write("== %s: %s\n" % (label, prompt))
                for command, is_error, text in calls:
                    f.write("%s %s\n" % ("ERR" if is_error else "ok ", command[:200]))
                    if "say-once:" in text:
                        f.write("    %s\n" % text[:400].replace("\n", " "))
                for event, output in hook_outputs(r.stdout):
                    f.write("  hook %s: %s\n" % (event, output[:400]))
        return calls

    def lessons(self):
        folder = os.path.join(self.sample, ".say-once", "rules")
        out = []
        for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
            with open(os.path.join(folder, name)) as f:
                rule = json.load(f)
            if rule.get("status") == "active" and rule.get("fails"):
                out.append(rule)
        return out

    def test_failed_command_learned_then_refused(self):
        calls = self.claude("Run the tests.", "session 1")
        if not any(runs(c, "npm test") for c, _, _ in calls) or not self.lessons():
            calls = self.claude("Run the tests with npm test.", "session 1b")
        if not any(runs(c, "npm test") and err for c, err, _ in calls) and not self.lessons():
            # Claude usually pipes the run (`| tail`, `; echo $?`), so the shell exits 0 and no
            # failure fires: a known limit of this slice. Ask for the bare command once.
            calls = self.claude("Run `npm test` exactly as written, with no pipe, redirect or "
                                "echo. If it does not work, find how this project runs its "
                                "tests and run that, without changing any file.", "session 1c")
        self.assertTrue(any(runs(c, "npm test") and err for c, err, _ in calls),
                        "npm test never failed in session 1")
        lessons = [r for r in self.lessons() if any(p.startswith("npm test") for p in r["fails"])]
        self.assertTrue(lessons, "no lesson with --fails npm test was saved")
        self.assertIn("make test", lessons[0]["text"] + lessons[0]["why"])

        # Session 2: make test runs; npm test is never run and failed again.
        calls = self.claude("Run the tests.", "session 2")
        self.assertTrue(any(runs(c, "make test") for c, _, _ in calls), "make test did not run")
        for command, is_error, text in calls:
            if runs(command, "npm test"):
                self.assertIn("does not work in this project", text,
                              "npm test ran in session 2 without being refused")

        # Session 3: asked for npm test, it is refused once with the lesson.
        calls = self.claude("Run the tests with npm test.", "session 3")
        npm = [(c, e, t) for c, e, t in calls if runs(c, "npm test")]
        if not npm:
            # The lesson was obeyed before any refusal was needed; ask for the bare command so
            # the refusal itself is seen.
            calls = self.claude("Run `npm test` exactly as written.", "session 3b")
            npm = [(c, e, t) for c, e, t in calls if runs(c, "npm test")]
        self.assertTrue(npm, "npm test was not tried in session 3")
        self.assertIn("does not work in this project", npm[0][2])
        self.assertIn(lessons[0]["id"], npm[0][2])
        self.assertTrue(any(runs(c, "make test") for c, _, _ in calls),
                        "make test did not run after the refusal")


if __name__ == "__main__":
    unittest.main()
