"""S3: learn from what went wrong. Signature, classifier, nudge, refusal, attack."""

import datetime
import glob
import json
import os
import re
import unittest

import support
from support import UUID, ProjectCase, gh_token

from say_once import failures
from say_once import main
from say_once import store as store_mod
from say_once.failures import looks_unusable, matches, segments, signature

NOT_FOUND = "Exit code 127\nsh: 1: jest: not found"


def context(result):
    if isinstance(result, dict) or result is None:
        return (result or {}).get("hookSpecificOutput", {}).get("additionalContext", "")
    if not result.stdout.strip():
        return ""
    return json.loads(result.stdout)["hookSpecificOutput"].get("additionalContext", "")


def denial(result):
    if isinstance(result, dict) or result is None:
        out = (result or {}).get("hookSpecificOutput", {})
    elif not result.stdout.strip():
        return ""
    else:
        out = json.loads(result.stdout)["hookSpecificOutput"]
    if out.get("permissionDecision") != "deny":
        return ""
    return out["permissionDecisionReason"]


class Signature(unittest.TestCase):
    def test_cases(self):
        cases = {
            "npm test": "npm test",
            "npm run build -- --watch": "npm run build",
            "cd web && npm test": "npm test",
            "FOO=1 npm test": "npm test",
            "env FOO=1 BAR=2 npm test": "npm test",
            "python -m pytest tests/": "python -m pytest",
            "python3 -m unittest discover -s api": "python3 -m unittest",
            "python3 manage.py test api": "python3 manage.py test",
            "make": "make",
            "make test": "make test",
            "pytest tests/test_x.py": "pytest",
            "./gradlew test": "./gradlew test",
            "docker compose run web pytest": "docker compose run web",
            "npm test 2>&1 | tail -40": "npm test",
            "pytest 2>&1": "pytest",
            "go test ./...": "go test",
            "cd web\nnpm test": "npm test",
            "timeout 120 npm test 2>&1 | tail -20": "npm test",
            "timeout -s KILL 5m nice -n 5 time npm test": "npm test",
            "nohup make test": "make test",
        }
        for command, want in cases.items():
            self.assertEqual(signature(command), want, command)

    def test_export_token_dropped(self):
        token = gh_token()
        sig = signature("export TOKEN=%s; npm test" % token)
        self.assertEqual(sig, "npm test")
        self.assertNotIn(token, sig)
        self.assertEqual(signature("TOKEN=%s npm test" % token), "npm test")

    def test_secret_in_leading_words_gives_none(self):
        self.assertIsNone(signature("deploy %s --prod" % gh_token()))
        self.assertIsNone(signature("tool Plumvalueqqq", env_values=["Plumvalueqqq"]))

    def test_say_once_and_unsplittable(self):
        self.assertIsNone(signature("say-once add --text x"))
        self.assertIsNone(signature('npm test "unclosed'))
        self.assertIsNone(signature(None))
        self.assertIsNone(signature("cd web"))

    def test_quotes_and_heredoc_are_not_separators(self):
        self.assertEqual(segments('git commit -m "fix; npm test"'),
                         [["git", "commit", "-m", "fix; npm test"]])
        self.assertEqual(segments("cat <<EOF\nnpm test\nEOF"), [["cat"]])


class Matcher(unittest.TestCase):
    def test_word_prefix(self):
        self.assertTrue(matches("npm test", ["npm", "test"]))
        self.assertTrue(matches("npm test", ["FOO=1", "npm", "test", "--", "--watch"]))
        self.assertTrue(matches("npm test", ["timeout", "120", "npm", "test"]))
        self.assertFalse(matches("npm test", ["npm", "testing"]))
        self.assertFalse(matches("npm test", ["npm", "tes"]))
        self.assertFalse(matches("npm test", ["make", "test"]))

    def test_one_word_prefix_is_exact(self):
        self.assertTrue(matches("make", ["make"]))
        self.assertTrue(matches("make", ["make", "-j4"]))
        self.assertFalse(matches("make", ["make", "test"]))


class Classifier(unittest.TestCase):
    def test_this_way_does_not_work(self):
        for error in (NOT_FOUND, "Exit code 126\npermission denied",
                      "Exit code 1\nbash: jest: command not found",
                      "Exit code 1\nnpm ERR! Missing script: \"build\"",
                      "Exit code 2\nmake: *** No rule to make target 'tests'.  Stop.",
                      "Exit code 1\n/usr/bin/python3: No module named pytest",
                      "Exit code 2\npython3: can't open file 'x.py': [Errno 2] No such file or "
                      "directory",
                      "'jest' is not recognized as an internal or external command",
                      "Exit code 1\nUnknown command: \"tset\""):
            self.assertTrue(looks_unusable(error), error)

    def test_ordinary_failures(self):
        for error in ("Exit code 1\nFAILED (failures=1)",
                      "Exit code 1\n  1 failed, 3 passed",
                      "Exit code 1",
                      "Exit code 1\nnpm ERR! network request failed, reason: ETIMEDOUT",
                      "Exit code 128\nfatal: Could not resolve host: github.com",
                      "Exit code 22\ncurl: (22) The requested URL returned error: 404 Not Found",
                      "", None, 42):
            self.assertFalse(looks_unusable(error), repr(error))

    def test_read_only_commands(self):
        for command in ("grep -r foo .", "rg foo", "git diff --quiet", "test -f x",
                        "git status", "cat missing.txt", "ls nowhere"):
            self.assertTrue(failures.is_read_only(segments(command)[0]), command)
        self.assertFalse(failures.is_read_only(["npm", "test"]))
        self.assertFalse(failures.is_read_only(["git", "push"]))

    def test_correction_cues(self):
        for prompt in ("no, we use make test", "Actually it is make", "use make, not npm",
                       "run it with make instead"):
            self.assertTrue(failures.is_correction(prompt), prompt)
        self.assertFalse(failures.is_correction("run the tests"))
        self.assertFalse(failures.is_correction(None))


class HookCase(ProjectCase):
    """Calls failures' handlers in-process (the suite's time budget) through main.build_output;
    a few tests still go through bin/say-once for the real contract."""

    def ctx(self, session_id=UUID):
        now = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)
        return main.Ctx(self.proj, os.path.join(self.data, "inproc"), session_id, now)

    def run_hook(self, event, payload, session_id=UUID):
        answer = getattr(failures, "on_" + event)(payload, self.ctx(session_id))
        return main.build_output(event, [answer])

    def lesson(self, text, *fails):
        rule = store_mod.Store(self.proj).add({
            "text": text, "why": "the npm script is broken", "said_by": "person",
            "said_by_name": "", "source": {"session_id": UUID, "quote": "use make test"},
            "scope": {"paths": [], "commands": [], "keywords": []}, "fails": list(fails),
            "until": None, "anchors": [], "supersedes": []})
        return rule["id"]

    def failed(self, command, error=NOT_FOUND, **extra):
        payload = {"tool_name": "Bash", "tool_input": {"command": command}, "error": error,
                   "is_interrupt": False}
        payload.update(extra)
        return self.run_hook("PostToolUseFailure", payload)

    def ran(self, command, stdout="", stderr="", **extra):
        payload = {"tool_name": "Bash", "tool_input": {"command": command},
                   "tool_response": {"stdout": stdout, "stderr": stderr, "interrupted": False}}
        payload.update(extra)
        return self.run_hook("PostToolUse", payload)

    def pre(self, command, session_id=UUID):
        return self.run_hook("PreToolUse", {"tool_name": "Bash",
                                            "tool_input": {"command": command}}, session_id)


class FailureHook(HookCase):
    def test_nudge_once_per_signature(self):
        r = self.hook("PostToolUseFailure", {"tool_name": "Bash", "is_interrupt": False,
                                             "tool_input": {"command": "npm test"},
                                             "error": NOT_FOUND})
        self.assertEqual(r.returncode, 0, r.stderr)
        ctx = context(r)
        self.assertIn("`npm test` failed here", ctx)
        self.assertIn('--fails "npm test"', ctx)
        self.assertIn("npm test does not work here", ctx)
        self.assertIn("`npm test` failed here", context(self.failed("npm test")))
        self.assertEqual(context(self.failed("npm test -- --watch")), "")
        self.assertIn("`npm run build` failed here", context(self.failed("npm run build")))

    def test_ordinary_failures_give_nothing(self):
        self.assertIsNone(self.failed("npm test", "Exit code 1\n1 failed"))
        self.assertIsNone(self.failed("grep -r nothing .", "Exit code 1"))
        self.assertIsNone(self.failed("npm install", "Exit code 1\nETIMEDOUT"))

    def test_read_only_command_gives_nothing(self):
        """Fix 3: the classifier accepts this error, so only the read-only check stops it."""
        error = "Exit code 1\ncat: missing.txt: No such file or directory"
        self.assertTrue(looks_unusable(error))
        self.assertIsNone(self.failed("cat missing.txt", error))

    def test_python_traceback_is_not_a_network_error(self):
        """Fix 2: ModuleNotFoundError holds ENOTFOUND only case-insensitively."""
        traceback = ("Exit code 1\nTraceback (most recent call last):\n  File \"<frozen runpy>\","
                     " line 198, in _run_module_as_main\nModuleNotFoundError: No module named foo")
        self.assertIn("`python3 -m foo` failed here", context(self.failed("python3 -m foo",
                                                                          traceback)))
        piped = "ModuleNotFoundError: No module named 'foo'\nEXIT=1\n"
        self.assertIn("`python -m foo` failed here",
                      context(self.ran("python -m foo 2>&1 | tail", piped)))
        network = ("Exit code 1\nnpm error code ENOTFOUND\nnpm error request to "
                   "https://registry.example/x failed, reason: getaddrinfo ENOTFOUND "
                   "registry.example\nnpm error Missing script: \"x\"")
        self.assertIsNone(self.failed("npm x", network))
        self.assertIsNone(self.ran("npm x | tail", network))

    def test_interrupt_and_other_tools_give_nothing(self):
        self.assertIsNone(self.failed("npm test", is_interrupt=True))
        self.assertIsNone(self.run_hook("PostToolUseFailure", {
            "tool_name": "Edit", "tool_input": {}, "error": NOT_FOUND}))
        self.assertIsNone(self.run_hook("PostToolUseFailure", {
            "tool_name": "Bash", "tool_input": "npm test", "error": NOT_FOUND}))

    def test_failure_covered_by_a_lesson_gives_nothing(self):
        self.lesson("Use make test; npm test does not work here", "npm test")
        self.assertIsNone(self.failed("cd web && npm test"))

    def test_correction_hint_only_after_a_failure(self):
        prompt = {"prompt": "no, we use make test"}
        self.assertIsNone(self.run_hook("UserPromptSubmit", prompt))
        self.failed("npm test")
        self.assertIn('--fails "<the command that failed>"',
                      context(self.run_hook("UserPromptSubmit", prompt)))


NPM_MISSING = ('npm error Missing script: "test"\nnpm error\nnpm error To see a list of '
               "scripts, run:\nnpm error   npm run\n")
NPM_JEST = ("\n> sample-app@1.0.0 test\n> jest --config does-not-exist.js\n\n"
            "sh: 1: jest: not found\n")
MAKE_NO_RULE = "make: *** No rule to make target 'check'.  Stop.\n"


class PipedFailure(HookCase):
    """Revision 3: a pipe hides the exit code; the output still shows the command cannot run."""

    def test_piped_missing_script_nudges_once(self):
        ctx = context(self.ran("npm test 2>&1 | tail -20", NPM_MISSING))
        self.assertIn("`npm test` failed here", ctx)
        self.assertIsNone(self.ran("npm test 2>&1 | tail -20", NPM_MISSING))
        self.assertIsNone(self.failed("npm test"))

    def test_piped_make_target(self):
        ctx = context(self.ran("make check 2>&1 | tail", MAKE_NO_RULE))
        self.assertIn("`make check` failed here", ctx)

    def test_echo_exit_and_lifecycle_banner(self):
        out = NPM_JEST + "EXIT=127\n"
        ctx = context(self.ran('npm test 2>&1; echo "EXIT=$?"', out))
        self.assertIn("`npm test` failed here", ctx)
        ctx = context(self.ran("timeout 120 npm run build 2>&1 | tail -20",
                               NPM_JEST.replace(" test\n", " build\n")))
        self.assertIn("`npm run build` failed here", ctx)
        ctx = context(self.ran("jest --ci | tail", "", "bash: line 1: jest: command not found"))
        self.assertIn("`jest` failed here", ctx)
        self.assertTrue(failures.output_says_unusable("done\nexited with 127\n"))
        self.assertTrue(failures.output_says_unusable("exit code 127"))

    def test_ordinary_output_gives_nothing(self):
        tests_red = ("FAIL api/test_app.py\nAssertionError: 1 != 2\nFAILED (failures=1)\n"
                     "EXIT=1\n")
        self.assertIsNone(self.ran("make test 2>&1 | tail -40", tests_red))
        self.assertIsNone(self.ran("python3 -m unittest 2>&1 | tail",
                                   "ModuleNotFoundError: No module named 'requests'\nEXIT=1"))
        self.assertIsNone(self.ran("npm install | tail", "npm error code ETIMEDOUT\n"
                                   "npm error Missing script: \"install\""))
        self.assertIsNone(self.ran("grep -r foo . | head", "foo: command not found"))
        self.assertIsNone(self.ran("npm test | tail", "all 12 tests passed\n"))

    def test_named_read_only_segment_gives_nothing(self):
        """Fix 3: the marker names the read-only segment, so only the read-only check stops it."""
        self.assertIsNone(self.ran("rg foo | head", "", "bash: line 1: rg: command not found"))

    def test_marker_must_name_exactly_one_segment(self):
        self.assertIsNone(self.ran("npm run lint | tail; npm run lint -- --fix | tail",
                                   'npm error Missing script: "lint"'))
        self.assertIsNone(self.ran("make test | tail", MAKE_NO_RULE))
        self.assertIsNone(self.ran("./run.sh | tail", "jest: command not found"))
        self.assertIsNone(self.ran("npm test | tail", "EXIT=127\n"))

    def test_covered_or_interrupted_gives_nothing(self):
        self.assertIsNone(self.ran("npm test | tail", NPM_MISSING,
                                   tool_response={"stdout": NPM_MISSING, "interrupted": True}))
        self.assertIsNone(self.ran("npm test | tail", tool_response=NPM_MISSING + "x" * 5000))
        self.lesson("Use make test; npm test does not work here", "npm test")
        self.assertIsNone(self.ran("npm test | tail", NPM_MISSING))

    def test_output_beyond_the_last_4000_characters_is_not_read(self):
        self.assertIsNone(self.ran("npm test | tail", NPM_MISSING + "." * 4000))
        self.assertIn("failed here", context(self.ran("npm test | tail",
                                                      "." * 9000 + NPM_MISSING)))


class Refusal(HookCase):
    def test_refused_once_with_the_lesson(self):
        rule_id = self.lesson("Use make test; npm test does not work here", "npm test")
        self.assertEqual(denial(self.pre("npm testing")), "")
        self.assertEqual(denial(self.pre("make test")), "")
        self.assertEqual(denial(self.pre('git commit -m "fix; npm test"')), "")
        r = self.hook("PreToolUse", {"tool_name": "Bash", "tool_input": {
            "command": "cd web && FOO=1 npm test -- --watch"}})
        self.assertEqual(r.returncode, 0, r.stderr)
        reason = denial(r)
        self.assertIn("`npm test` does not work in this project: Use make test; npm test does "
                      "not work here (why: the npm script is broken; the person, ", reason)
        self.assertIn("id %s)" % rule_id, reason)
        self.assertIn("say-once forget %s" % rule_id, reason)
        self.assertEqual(denial(self.hook("PreToolUse", {"tool_name": "Bash", "tool_input": {
            "command": "npm test"}})), "")

    def test_one_word_lesson(self):
        self.lesson("Use make test; bare make does nothing here", "make")
        self.assertEqual(denial(self.pre("make test")), "")
        self.assertIn("`make` does not work", denial(self.pre("make")))

    def test_say_once_never_refused(self):
        self.lesson("Use make test; npm test does not work here", "npm test")
        r = self.pre('say-once add --text "npm test fails" --by claude --quote q; npm test')
        self.assertEqual(denial(r), "")

    def test_no_data_dir_never_denies(self):
        self.lesson("Use make test; npm test does not work here", "npm test")
        ctx = main.Ctx(self.proj, None, UUID, None)
        payload = {"tool_name": "Bash", "tool_input": {"command": "npm test"}}
        self.assertIsNone(failures.on_PreToolUse(payload, ctx))
        self.assertIsNone(failures.on_PreToolUse(payload, ctx))

    def test_refused_again_in_another_session(self):
        self.lesson("Use make test; npm test does not work here", "npm test")
        self.assertNotEqual(denial(self.pre("npm test")), "")
        other = "123e4567-e89b-42d3-a456-000000000001"
        self.assertNotEqual(denial(self.pre("npm test", other)), "")


class Attack(ProjectCase):
    def test_failure_payload_secrets_go_nowhere(self):
        token = gh_token()
        env_value = "Plumvalue" + "qqq"
        self.write(".env", "API_TOKEN=%s\n" % env_value)
        error = ("Exit code 127\nsh: 1: deploy: not found\nAPI_TOKEN=%s %s command not found"
                 % (env_value, token))
        outputs = []
        for command in ("deploy %s" % token, "%s --flag" % env_value,
                        "export TOKEN=%s; npm test" % token,
                        "API_TOKEN=%s npm run build" % env_value):
            r = self.hook("PostToolUseFailure", {
                "tool_name": "Bash", "tool_input": {"command": command}, "error": error,
                "is_interrupt": False})
            self.assertEqual(r.returncode, 0, r.stderr)
            outputs.append(r)
        self.assertEqual(outputs[0].stdout, "")
        self.assertEqual(outputs[1].stdout, "")
        self.assertIn("`npm test` failed here", context(outputs[2]))
        self.assertIn("`npm run build` failed here", context(outputs[3]))
        for needle in (token, env_value):
            self.assertNowhere(needle, *outputs)
        files = glob.glob(os.path.join(self.data, "*", "session-%s.json" % UUID))
        self.assertEqual(len(files), 1)
        with open(files[0]) as f:
            data = json.load(f)
        self.assertEqual(sorted(data), ["failed"])
        for item in data["failed"]:
            self.assertRegex(item, r"^[0-9a-f]{16}$")
        refusal_state = re.compile(r"^r\d{8}-[0-9a-f]{6}$")
        self.add("Use make test; npm test does not work here", "--fails", "npm test")
        self.hook("PreToolUse", {"tool_name": "Bash", "tool_input": {"command": "npm test"}})
        with open(files[0]) as f:
            data = json.load(f)
        self.assertEqual(sorted(data), ["failed", "fails_refused"])
        for item in data["fails_refused"]:
            self.assertRegex(item, refusal_state)

    def test_piped_output_secrets_go_nowhere(self):
        token = gh_token()
        env_value = "Plumvalue" + "qqq"
        self.write(".env", "API_TOKEN=%s\n" % env_value)
        outputs = []
        for command, out in (
                ("npm test 2>&1 | tail", 'npm error Missing script: "test" %s %s'
                 % (token, env_value)),
                ("deploy %s | tail" % token, "deploy: command not found %s" % token),
                ("%s | tail" % env_value, "%s: command not found" % env_value)):
            r = self.hook("PostToolUse", {
                "tool_name": "Bash", "tool_input": {"command": command},
                "tool_response": {"stdout": out, "stderr": "API_TOKEN=" + env_value}})
            self.assertEqual(r.returncode, 0, r.stderr)
            outputs.append(r)
        self.assertIn("`npm test` failed here", context(outputs[0]))
        self.assertEqual((outputs[1].stdout, outputs[2].stdout), ("", ""))
        for needle in (token, env_value):
            self.assertNowhere(needle, *outputs)
        for path in glob.glob(os.path.join(self.data, "*", "session-*.json")):
            with open(path) as f:
                data = json.load(f)
            self.assertEqual(sorted(data), ["failed"])
            for item in data["failed"]:
                self.assertRegex(item, r"^[0-9a-f]{16}$")

    def test_hand_edited_rule_secrets_never_go_out(self):
        """Fix 1: a rule edited after SessionStart's rescan is scrubbed on the way out."""
        token = gh_token()
        env_value = "Plumvalue" + "qqq"
        self.write(".env", "API_TOKEN=%s\n" % env_value)
        rule_id = self.add("Use make test; npm test does not work here", "--fails", "npm test")
        self.assertEqual(self.hook("SessionStart", {"source": "startup"}).returncode, 0)
        path = os.path.join(self.proj, ".say-once", "rules", rule_id + ".json")
        with open(path) as f:
            rule = json.load(f)
        rule["text"] = "Use make test with token %s" % token
        rule["why"] = "the pass is %s" % env_value
        rule["fails"] = ["npm test", "deploy %s" % token, "%s run" % env_value]
        with open(path, "w") as f:
            json.dump(rule, f)
        outputs = []
        for n, command in enumerate(("npm test", "deploy %s" % token, "%s run" % env_value)):
            sid = "123e4567-e89b-42d3-a456-00000000000%d" % n
            r = self.hook("PreToolUse", {"tool_name": "Bash", "session_id": sid,
                                         "tool_input": {"command": command}})
            self.assertEqual(r.returncode, 0, r.stderr)
            self.assertIn("does not work in this project", denial(r))
            self.assertIn(rule_id, denial(r))
            outputs.append(r)
        r = self.hook("PostToolUseFailure", {"tool_name": "Bash", "is_interrupt": False,
                                             "tool_input": {"command": "make deploy"},
                                             "error": "make: *** No rule to make target"})
        outputs.append(r)
        r = self.hook("UserPromptSubmit", {"prompt": "no, use %s instead" % token})
        outputs.append(r)
        for needle in (token, env_value):
            for out in outputs:
                self.assertNotIn(needle, out.stdout)
                self.assertNotIn(needle, out.stderr)
            for dirpath, _, names in support.walk_state(self.data):
                for name in names:
                    with open(os.path.join(dirpath, name)) as f:
                        self.assertNotIn(needle, f.read())


if __name__ == "__main__":
    unittest.main()
