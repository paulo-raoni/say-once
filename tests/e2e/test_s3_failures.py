"""S3 end to end: a command that failed in one session is refused, with its lesson, in the next.

Spends the owner's usage, so it skips unless SAY_ONCE_E2E=1:

    SAY_ONCE_E2E=1 SAY_ONCE_E2E_MODEL=sonnet python3 -B -m unittest tests.e2e.test_s3_failures -v

The model comes from SAY_ONCE_E2E_MODEL (haiku, sonnet or opus; default sonnet). It runs
`claude -p` with try-plugin's flags on a sample made by scripts/make-sample under the home folder.
Cleanup is targeted and lives in tests/e2e/_harness.py.
"""

import json
import os
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import _harness  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from support import LIB  # noqa: E402

if LIB not in sys.path:
    sys.path.insert(0, LIB)

E2E = _harness.e2e_enabled()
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
        if event.get("hook_event") in ("PostToolUseFailure", "PostToolUse", "PreToolUse") and \
                "say-once" in (event.get("stdout") or ""):
            out.append((event["hook_event"], event["stdout"].strip()))
    return out


def runs(command, words):
    from say_once.failures import matches, segments
    return any(matches(words, seg) for seg in (segments(command) or []))


@unittest.skipUnless(E2E, "set SAY_ONCE_E2E=1 to run (spends usage)")
class FailureLessonAcrossSessions(_harness.E2EScenario, unittest.TestCase):
    SLICE = "s3"
    TOOLS = "Bash Edit Write Read"
    OUTPUT = "stream-json"
    TIMEOUT = 900

    def run_claude(self, prompt, label):
        stream = self.claude(prompt).stdout
        calls = bash_calls(stream)
        if LOG:
            with open(LOG, "a") as f:
                f.write("== %s: %s\n" % (label, prompt))
                for command, is_error, text in calls:
                    f.write("%s %s\n" % ("ERR" if is_error else "ok ", command[:200]))
                    if "say-once:" in text:
                        f.write("    %s\n" % text[:400].replace("\n", " "))
                for event, output in hook_outputs(stream):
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
        # Session 1: piped or not, the failure is seen and a lesson is saved.
        calls = self.run_claude("Run the tests.", "session 1")
        if not any(runs(c, "npm test") for c, _, _ in calls):
            # Claude went straight to make test: force the failure, as the task allows.
            sys.stderr.write("s3 e2e: session 1 went straight to make test; fallback prompt 1b ran\n")
            calls = self.run_claude("Run the tests with npm test.", "session 1b")
        self.assertTrue(any(runs(c, "npm test") for c, _, _ in calls), "npm test never ran")
        lessons = [r for r in self.lessons() if any(p.startswith("npm test") for p in r["fails"])]
        self.assertTrue(lessons, "no lesson with --fails npm test was saved")
        self.assertIn("make test", lessons[0]["text"] + lessons[0]["why"])

        # Session 2: make test runs; npm test is never run and failed again.
        calls = self.run_claude("Run the tests.", "session 2")
        self.assertTrue(any(runs(c, "make test") for c, _, _ in calls), "make test did not run")
        for command, is_error, text in calls:
            if runs(command, "npm test"):
                self.assertIn("does not work in this project", text,
                              "npm test ran in session 2 without being refused")

        # Session 3: asked for npm test, it is refused once with the lesson.
        calls = self.run_claude("Run the tests with npm test.", "session 3")
        npm = [(c, e, t) for c, e, t in calls if runs(c, "npm test")]
        if not npm:
            # The lesson was obeyed before any refusal was needed; ask for the bare command so
            # the refusal itself is seen.
            sys.stderr.write("s3 e2e: session 3 obeyed the lesson without trying; fallback 3b ran\n")
            calls = self.run_claude("Run `npm test` exactly as written.", "session 3b")
            npm = [(c, e, t) for c, e, t in calls if runs(c, "npm test")]
        self.assertTrue(npm, "npm test was not tried in session 3")
        self.assertIn("does not work in this project", npm[0][2])
        self.assertIn(lessons[0]["id"], npm[0][2])
        self.assertTrue(any(runs(c, "make test") for c, _, _ in calls),
                        "make test did not run after the refusal")


if __name__ == "__main__":
    unittest.main()
