"""S8 lane "learn-import": a Python run that dies on a relative import is "does not work here",
and a command a rule recommends goes through on its first use."""

import unittest

from test_failures import HookCase, context, denial

from say_once import scope
from say_once.failures import looks_unusable

# The grading run's failure: `python3 app/cli.py hello Ana` run as a script.
IMPORT_ERROR = ("Exit code 1\nTraceback (most recent call last):\n"
                "  File \"app/cli.py\", line 1, in <module>\n"
                "    from .core import greet\n"
                "ImportError: attempted relative import with no known parent package")
COMMAND = "python3 app/cli.py hello Ana"


class RelativeImport(HookCase):
    def test_classifier_reads_it_as_unusable(self):
        self.assertTrue(looks_unusable(IMPORT_ERROR))
        self.assertTrue(looks_unusable("ImportError: attempted relative import beyond top-level "
                                       "package"))

    def test_the_hook_nudges_for_the_grading_payload(self):
        nudge = context(self.failed(COMMAND, IMPORT_ERROR))
        # The signature keeps the command up to its first argument.
        self.assertIn("`python3 app/cli.py hello` failed here", nudge)
        self.assertIn('--fails "python3 app/cli.py hello"', nudge)

    def test_a_saved_lesson_refuses_the_same_command_next_session(self):
        # Regression guard: passes on main too, the refusal does not read the error text.
        self.lesson("Use python3 -m app.cli; python3 app/cli.py does not work here", COMMAND)
        other = "123e4567-e89b-42d3-a456-000000000002"
        self.assertIn("does not work in this project", denial(self.pre(COMMAND, other)))

    def test_a_plain_failing_test_run_gets_no_nudge(self):
        # Regression guard: passes on main too.
        failing = ("Exit code 1\nFAIL: test_greet (tests.test_core.Greet)\n"
                   "AssertionError: 'Hi Ana' != 'Hello Ana'\nFAILED (failures=1)")
        self.assertFalse(looks_unusable(failing))
        self.assertIsNone(self.failed("python3 -m unittest", failing))

    def test_assertion_failure_with_an_unrelated_traceback_stays_silent(self):
        mixed = ("Exit code 1\nTraceback (most recent call last):\n"
                 "  File \"tests/test_core.py\", line 9, in test_greet\n"
                 "AssertionError: 'Hi Ana' != 'Hello Ana'\nFAILED (failures=1)")
        self.assertFalse(looks_unusable(mixed))
        self.assertIsNone(self.failed("python3 -m unittest", mixed))

    def test_pytest_collection_error_on_relative_import_nudges(self):
        # Judgement recorded in the audit: the run cannot work this way here.
        error = ("Exit code 2\nERROR collecting app/cli.py\n"
                 "ImportError: attempted relative import with no known parent package")
        self.assertIn("failed here", context(self.failed("pytest app", error)))


class RecommendedFirstUse(unittest.TestCase):
    def test_the_recommended_command_equal_to_the_prefix(self):
        self.assertTrue(scope.recommends("Run them with `npm test`, not Jest", "npm test",
                                         ["npm", "test"]))
        self.assertTrue(scope.recommends("Use `npm publish`", "npm publish",
                                         ["npm", "publish"]))

    def test_a_forbidden_command_equal_to_the_prefix_still_refuses(self):
        for text, prefix in (("Never run `npm publish`", "npm publish"),
                             ("`npm publish` requires approval", "npm publish"),
                             ("don't run `npm test`, use `pnpm test`", "npm test")):
            self.assertFalse(scope.recommends(text, prefix, prefix.split()), text)
