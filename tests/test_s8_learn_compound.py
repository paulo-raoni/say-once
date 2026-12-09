"""S8 lane "learn-compound": a failed compound command is learned from the part that failed."""

import importlib.util
import os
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

    def test_two_runners_keep_the_first_segment_guess(self):
        # Never quieter than main: an unnamed failure of two real commands is main's guess.
        self.assertIn("`npm run lint` failed here",
                      self.nudge("npm run lint; python3 app/cli.py hello"))

    def test_the_error_naming_a_segment_wins(self):
        error = "Exit code 127\nbash: line 1: jest: command not found"
        self.assertIn("`jest` failed here", context(self.failed("ls app; npm test; jest", error)))
        self.setUp()  # a signature is nudged once per session
        self.assertIn("`jest` failed here", context(self.failed("ls app && jest", error)))

    def test_pwd_is_read_only(self):
        self.assertTrue(failures.is_read_only(["pwd"]))


def _load_main():
    spec = importlib.util.spec_from_file_location(
        "failures_main", os.path.join(os.path.dirname(__file__), "fixtures",
                                      "failures_main_484691c.py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def main_pick(command, error):
    """The segment main's hook (frozen copy at 484691c) would learn from, or None."""
    ref = _load_main()
    segs = ref.segments(command)
    first = ref._first_segment(segs or [])
    if not first or ref.is_read_only(first) or not ref.looks_unusable(error):
        return None
    return first


def branch_pick(command, error):
    segs = failures.segments(command)
    if not segs or not failures.looks_unusable(error):
        return None
    return failures._failed_segment(segs, error)


def _bash(tool):
    return "Exit code 127\nbash: line 1: %s: command not found" % tool


NO_PKG = ("Exit code 1\nnpm error code ENOENT\nnpm error enoent Could not read package.json: "
          "no such file or directory, open 'package.json'")
# (command, error): the branch must pick what main picks.
SAME_AS_MAIN = (
    ("uv sync && uv run pytest", _bash("uv")),
    ("bun install && bun test", _bash("bun")),
    ("poetry install && poetry run pytest", _bash("poetry")),
    ("make && make test", _bash("make")),
    ("npm install && npm test", NO_PKG),
    ("pip install -r requirements.txt && python3 app.py",
     "Exit code 1\nERROR: Could not open requirements file: [Errno 2] No such file or directory: "
     "'requirements.txt'"),
    ("./gradlew build && ./gradlew test", "Exit code 127\n./gradlew: No such file or directory"),
    ("python3 app.py && touch done",
     "Exit code 2\npython3: can't open file 'app.py': [Errno 2] No such file or directory"),
    ("python3 app/cli.py hello | tee out.log", IMPORT_ERROR),
    ("npm run build 2>&1 | tee build.log", 'npm error Missing script: "build"'),
    ("python3 app.py | jq .", IMPORT_ERROR),
    ("python3 app.py | sort | uniq -c", IMPORT_ERROR),
    ("python3 app.py | cut -d, -f1", IMPORT_ERROR),
    ("python3 app.py | xargs echo", IMPORT_ERROR),
    ("npm test", _bash("npm")),
    ("uv run pytest || python3 -m pytest",
     "Exit code 127\nbash: line 1: uv: command not found\n"
     "/usr/bin/python3: No module named pytest"),
    ("npm test || yarn test",
     "Exit code 127\nbash: line 1: npm: command not found\nbash: line 1: yarn: command not found"),
    ("python3 -m pytest || pytest",
     "Exit code 127\n/usr/bin/python3: No module named pytest\n"
     "bash: line 1: pytest: command not found"),
    ("pnpm test || npm test",
     "Exit code 127\nbash: line 1: pnpm: command not found\nbash: line 1: npm: command not found"),
    ("npm run lint; python3 app/cli.py hello", IMPORT_ERROR),
)


class NeverQuieterThanMain(unittest.TestCase):
    def test_same_pick_as_main(self):
        for command, error in SAME_AS_MAIN:
            with self.subTest(command=command):
                want = main_pick(command, error)
                self.assertIsNotNone(want)
                self.assertEqual(branch_pick(command, error), want)

    def test_unnamed_pipe_helpers_are_not_runners(self):
        got = branch_pick("python3 app.py | jq .", IMPORT_ERROR)
        self.assertEqual(got[0], "python3")
        # With a helper first, the real command is picked where main guessed the helper.
        got = branch_pick("mkdir -p out && python3 app.py", IMPORT_ERROR)
        self.assertEqual(got[0], "python3")
        self.assertEqual(main_pick("mkdir -p out && python3 app.py", IMPORT_ERROR)[0], "mkdir")


class ShellBuiltinFailed(HookCase):
    def test_cd_and_source_lines_name_that_segment(self):
        for command, error in (
                ("cd nope && npm test",
                 "Exit code 1\n/bin/bash: line 1: cd: nope: No such file or directory"),
                ("cd nope && npm test",
                 "Exit code 1\nbash: cd: nope: No such file or directory"),
                ("source .venv/bin/activate && pytest",
                 "Exit code 1\nbash: line 1: source: .venv/bin/activate: No such file or "
                 "directory"),
                (". .venv/bin/activate && pytest",
                 "Exit code 1\nbash: line 1: .: .venv/bin/activate: No such file or directory"),
                ("cd nope && npm test",
                 "Exit code 1\nbash: line 1: cd: nope: No such file or directory")):
            with self.subTest(command=command, error=error):
                self.setUp()  # a signature is nudged once per session: dedup hides nothing
                self.assertIsNone(self.failed(command, error))


if __name__ == "__main__":
    unittest.main()
