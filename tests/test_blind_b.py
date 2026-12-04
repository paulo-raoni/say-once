"""S7 lane blind-b: ends stated in plain words, and the lessons from failures.

Every case here failed on main before the change. Each is at hook level.
"""

import os
import unittest

import test_expire
from support import UUID, ProjectCase, needs_git
from test_expire import ctx_text
from test_failures import HookCase, context, denial

from say_once import expire, failures, state
from say_once import store as store_mod

# What `npm test 2>&1 | tail -40` printed in the grader's Node 24 project (finding 3): the
# script is `node --test test/`, and node cannot load the folder as a module.
GRADER_NPM_TEST = """
> shop@1.0.0 test
> node --test test/

node:internal/modules/cjs/loader:1580
  throw err;
  ^

Error: Cannot find module '/work/shop/test'
    at Module._resolveFilename (node:internal/modules/cjs/loader:1576:15)
    at Module._load (node:internal/modules/cjs/loader:1343:5)
    at node:internal/main/run_main_module:33:47 {
  code: 'MODULE_NOT_FOUND',
  requireStack: []
}

Node.js v24.23.0
✖ test (24.333511ms)
ℹ tests 1
ℹ pass 0
ℹ fail 1

✖ failing tests:

test at test:1:1
✖ test (24.333511ms)
  'test failed'
"""

# A real test failure, no cannot-run marker: the plugin learns nothing from it, by design.
GRADER_RED_TEST = """
> shop@1.0.0 test
> node --test test/money.test.js

✖ cents (1.2ms)
  AssertionError: 99 !== 100
ℹ tests 1
ℹ pass 0
ℹ fail 1
"""


# ---------------------------------------------------------------- items 4, 5 of the task

class PipedNode(HookCase):
    def test_the_grader_case_nudges_on_the_npm_segment(self):
        text = context(self.ran("npm test 2>&1 | tail -40", GRADER_NPM_TEST))
        self.assertIn("`npm test` failed here", text)
        self.assertIn('--fails "npm test"', text)

    def test_the_banner_is_what_ties_it_to_npm(self):
        self.assertIsNone(self.ran("node --test test/ 2>&1 | tail -40",
                                   GRADER_NPM_TEST.split("Error:")[1]))
        self.assertIsNone(self.ran("npm test 2>&1 | tail -40",
                                   GRADER_NPM_TEST.split("Error:")[1]))

    def test_a_script_run_through_yarn_and_run(self):
        out = GRADER_NPM_TEST.replace("> shop@1.0.0 test", "> shop@1.0.0 e2e")
        self.assertIn("`npm run e2e` failed here",
                      context(self.ran("npm run e2e 2>&1 | tail", out)))

    def test_a_red_test_is_a_test_failure_and_gives_nothing(self):
        self.assertIsNone(self.ran("npm test 2>&1 | tail -40", GRADER_RED_TEST))

    def test_another_script_is_not_named(self):
        self.assertIsNone(self.ran("npm run lint 2>&1 | tail -40", GRADER_NPM_TEST))
        self.assertIsNone(self.ran("npm test | tail; npm test --workspace x | tail",
                                   GRADER_NPM_TEST))


class Probes(HookCase):
    def test_version_and_help_probes_give_nothing(self):
        for command in ("python3 -m pip --version", "node -V", "npm --help", "make -h",
                        "cd web && deploytool --version", "tool --help | head"):
            self.assertIsNone(self.failed(command), command)
        self.assertIsNone(self.ran("python3 -m pip --version",
                                   "No module named pip\n"))
        self.assertIsNone(self.ran("npm --help 2>&1 | tail", GRADER_NPM_TEST))

    def test_the_command_itself_still_nudges(self):
        self.assertIn("failed here", context(self.failed("python3 -m pip install x")))


if __name__ == "__main__":
    unittest.main()
