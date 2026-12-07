"""S8 lane "learn-compound": a failed compound command is learned from the part that failed."""

import unittest

from test_failures import HookCase, context

from say_once import failures

IMPORT_ERROR = ("Exit code 1\nTraceback (most recent call last):\n"
                "  File \"app/cli.py\", line 1, in <module>\n"
                "    from .core import greet\n"
                "ImportError: attempted relative import with no known parent package")
PY = "`python3 app/cli.py hello` failed here"


class FailingPart(HookCase):
    def nudge(self, command, error=IMPORT_ERROR):
        return context(self.failed(command, error))

    def test_a_read_only_probe_before_the_runner_is_skipped(self):
        for command in ("ls app; python3 app/cli.py hello Ana",
                        "ls app && python3 app/cli.py hello Ana",
                        "test -f app/cli.py || python3 app/cli.py hello Ana",
                        "pwd && python3 app/cli.py hello Ana",
                        "ls app\npython3 app/cli.py hello Ana"):
            with self.subTest(command=command):
                self.setUp()
                self.assertIn(PY, self.nudge(command))

    def test_the_signature_is_the_runners_not_the_probes(self):
        text = self.nudge("pwd && python3 app/cli.py hello Ana")
        self.assertNotIn("`pwd`", text)

    def test_cd_then_command_still_nudges(self):
        # Regression guard: passes on main too.
        self.assertIn("`python3 cli.py hello` failed here",
                      self.nudge("cd app && python3 cli.py hello Ana"))

    def test_a_failed_read_only_part_gives_no_nudge_for_the_rest(self):
        for command, error in (
                ("ls nope && npm run build",
                 "Exit code 2\nls: cannot access 'nope': No such file or directory"),
                ("cat missing.txt && make build",
                 "Exit code 1\ncat: missing.txt: No such file or directory"),
                ("grep -q foo x.txt && ./deploy.sh",
                 "Exit code 2\ngrep: x.txt: No such file or directory"),
                ("rg foo src && npm test", "Exit code 127\nbash: line 1: rg: command not found"),
                ("cd nope && npm test",
                 "Exit code 1\nbash: line 1: cd: nope: No such file or directory")):
            with self.subTest(command=command):
                self.assertIsNone(self.failed(command, error))

    def test_two_runners_stay_ambiguous(self):
        self.assertIsNone(self.failed("npm run lint; python3 app/cli.py hello", IMPORT_ERROR))

    def test_the_error_naming_a_segment_wins(self):
        error = "Exit code 127\nbash: line 1: jest: command not found"
        self.assertIn("`jest` failed here", context(self.failed("ls app; npm test; jest", error)))
        self.setUp()  # a signature is nudged once per session
        self.assertIn("`jest` failed here", context(self.failed("ls app && jest", error)))

    def test_pwd_is_read_only(self):
        self.assertTrue(failures.is_read_only(["pwd"]))


if __name__ == "__main__":
    unittest.main()
