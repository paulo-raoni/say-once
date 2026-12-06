"""S7 lane blind-b: ends stated in plain words, and the lessons from failures.

Every case here failed on main before the change. Each is at hook level.
"""

import os
import unittest

import test_expire
from support import UUID, ProjectCase, needs_git
from test_expire import ctx_text
from test_failures import HookCase, context, denial

from say_once import expire, failures, gitrun, state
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


# ---------------------------------------------------------------- item 1: ends in plain words

class PlainEnd(test_expire.ExpireCase):
    TEXT = "Leave packages/web/src/Checkout.jsx alone until the redesign PR #42 is merged; "\
           "Ana is rewriting it."

    def prompt(self, text, ctx=None):
        return ctx_text(expire.on_UserPromptSubmit({"prompt": text}, ctx or self.ctx()))

    def test_the_grader_moment_gives_the_line(self):
        rule = self.add(self.TEXT)
        self.assertIsNone(rule.get("until"))
        text = self.prompt("FYI the checkout redesign PR #42 was merged this morning.")
        self.assertEqual(text, "say-once: rule ended: %s (held until 'the redesign PR #42 is "
                         "merged'; the person said PR #42 was merged)." % self.TEXT)
        self.assertEqual(self.get(rule["id"])["status"], "expired")

    def test_the_number_must_be_the_same(self):
        self.add("Hold the freeze until PR #42 is merged")
        self.assertEqual(self.prompt("FYI PR #43 was merged"), "")
        self.assertEqual(self.prompt("PR #43 merged"), "")
        self.assertIn("until 'PR #42 is merged'", self.prompt("FYI PR #42 was merged"))

    def test_plain_condition_needs_a_completion_word_and_a_key_word(self):
        rule = self.add("Do not touch the invoices module until the audit is finished")
        self.assertEqual(self.prompt("the audit is a big job"), "")
        self.assertEqual(self.prompt("the weather is over"), "")
        self.assertIn(rule["id"], self.prompt("The audit is finished"))

    def test_each_completion_word(self):
        for word in ("merged", "done", "over", "landed", "shipped", "finished", "released",
                     "ended"):
            self.assertTrue(expire.COMPLETION.search("the redesign is %s" % word), word)

    def test_once_per_rule_and_one_line(self):
        rule = self.add("Freeze checkout until the redesign PR #42 is merged")
        ctx = self.ctx()
        text = self.prompt("the redesign PR #42 is merged", ctx)
        self.assertIn("rule ended", text)  # the ended line names no id
        self.assertEqual(self.get(rule["id"])["status"], "expired")
        self.assertEqual(len(text.splitlines()), 1)
        self.assertEqual(self.prompt("the redesign PR #42 is merged", ctx), "")

    def test_saved_until_text_also_wants_the_same_number(self):
        self.add("Hold it", until={"text": "PR #42 is merged"})
        self.assertEqual(self.prompt("PR #43 merged"), "")
        self.assertIn("PR #42 is merged", self.prompt("PR #42 merged"))

    def test_asked_once_at_session_start_like_a_text_condition(self):
        rule = self.add(self.TEXT)
        text = ctx_text(expire.on_SessionStart({"source": "startup"}, self.ctx()))
        self.assertIn('say-once: rule %s holds until "the redesign PR #42 is merged"'
                      % rule["id"], text)
        again = ctx_text(expire.on_SessionStart({"source": "resume"}, self.ctx()))
        self.assertNotIn(rule["id"], again)

    # ---- fix round, item 2 (from the landing review)

    def test_a_standing_gate_is_not_an_end(self):
        rule = self.add("Never push until CI is green")
        text = ctx_text(expire.on_SessionStart({"source": "startup"}, self.ctx()))
        self.assertNotIn("holds until", text)
        self.assertNotIn(rule["id"], text)
        self.assertEqual(self.prompt("CI is green, we're done here"), "")
        for gate in ("the tests pass", "the build works", "the PR is approved",
                     "the change is reviewed", "it builds", "the checks are passing"):
            self.assertIsNone(expire._text_like({"until": None,
                                                 "text": "Do not merge until %s" % gate}), gate)

    def test_only_a_named_event_is_an_end(self):
        for cond in ("PR #42 is merged", "the redesign is merged", "2026-12-31",
                     "the `release/2.0` branch is cut", "release/2.0 is merged"):
            self.assertEqual(expire._text_like({"until": None,
                                                "text": "Hold it until %s" % cond}), cond, cond)

    def test_false_alarms_from_the_review(self):
        self.add("Do not edit the schema until the migration is done")
        for prompt in ("write a migration for users and tell me when you're done",
                       "is the migration script over 200 lines?",
                       "if the migration is done we can go on, so tell me",
                       "I'll tell you once the migration is done",
                       "do the migration before it is done"):
            self.assertEqual(self.prompt(prompt), "", prompt)
        self.add("Hold the freeze until PR #42 is merged")
        self.assertEqual(self.prompt("merged 42 files today"), "")
        self.assertEqual(self.prompt("42 files were merged"), "")
        self.assertIn("PR #42 is merged", self.prompt("FYI PR #42 was merged"))

    def test_every_key_word_must_be_in_the_prompt(self):
        self.add("Do not touch checkout until the checkout redesign is merged")
        self.assertEqual(self.prompt("FYI the redesign is merged"), "")
        self.assertIn("checkout redesign", self.prompt("the checkout redesign is merged"))

    def test_a_rule_with_no_until_word_is_left_alone(self):
        self.add("Run the tests with make test")
        self.assertEqual(self.prompt("the redesign is merged and done"), "")
        text = ctx_text(expire.on_SessionStart({"source": "startup"}, self.ctx()))
        self.assertNotIn("holds until", text)


# ---------------------------------------------------------------- item 2 and 4: the save nudge

class SaveNudge(test_expire.ExpireCase):
    def nudge(self, text):
        rule = self.add(text)
        payload = {"tool_name": "Bash", "tool_input": {"command": "say-once add --text x"},
                   "tool_response": {"stdout": "saved %s\n" % rule["id"], "stderr": "",
                                     "interrupted": False}}
        return ctx_text(expire.on_PostToolUse(payload, self.ctx()))

    def test_an_order_of_steps_is_not_an_end(self):
        for text in ("Use make test (after npm run build) instead",
                     "Run the linter after npm run build",
                     "Deploy after `make build` finishes",
                     "Run it after git pull",
                     "Start the worker after ./setup.sh"):
            self.assertEqual(self.nudge(text), "", text)

    def test_an_end_is_still_named(self):
        for text, cond in (("Freeze the API once the launch is done", "the launch is done"),
                           ("Keep the banner after 2026-12-31", "2026-12-31"),
                           ("Keep the old API after the migration is merged",
                            "the migration is merged")):
            self.assertIn("ends '%s'" % cond, self.nudge(text), text)

    def test_until_is_read_by_the_prompt_hook_so_no_save_nudge(self):
        self.assertEqual(self.nudge("Freeze the API until the launch is done"), "")
        self.assertEqual(self.nudge("Leave it alone until PR #42 is merged"), "")


# ---------------------------------------------------------------- item 3: stale paths

class StalePaths(test_expire.ExpireCase):
    def md(self, text):
        self.write("CLAUDE.md", text)
        return ctx_text(expire.on_SessionStart({"source": "startup"}, self.ctx()))

    @needs_git
    def test_a_path_that_never_existed_is_not_warned_about(self):
        self.repo()
        text = self.md("Planned: `src/mod2.py` and `api/never.py`.\n")
        self.assertNotIn("CLAUDE.md line", text)

    @needs_git
    def test_a_path_in_history_is_warned_about_once_per_session(self):
        self.repo()
        self.git("rm", "-q", "api/app.py")
        self.git("commit", "-q", "-m", "drop app")
        text = self.md("The API: `api/app.py`. Planned: `src/mod2.py`.\n")
        self.assertIn("CLAUDE.md line 1 names `api/app.py`", text)
        self.assertNotIn("mod2", text)
        self.assertNotIn("CLAUDE.md line", ctx_text(
            expire.on_SessionStart({"source": "resume"}, self.ctx())))

    @needs_git
    def test_one_git_log_call_for_all_the_paths(self):
        self.repo()
        for i in range(4):
            self.write("api/m%d.py" % i)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "more")
        self.git("rm", "-q", "-r", "api")
        self.git("commit", "-q", "-m", "drop api")
        self.write("CLAUDE.md", "".join("- `api/m%d.py`\n" % i for i in range(4)))
        ctx = self.ctx()
        calls = []
        real = gitrun.subprocess.run

        def spy(args, **kw):
            calls.append(tuple(args))
            return real(args, **kw)
        gitrun.subprocess.run = spy
        try:
            text = ctx_text(expire.on_SessionStart({"source": "startup"}, ctx))
        finally:
            gitrun.subprocess.run = real
        self.assertEqual(text.count("CLAUDE.md line"), 4)
        logs = [c for c in calls if "log" in c and "--name-only" in c and "--all" in c]
        self.assertEqual(len(logs), 1, calls)

    @needs_git
    def test_the_history_log_has_its_own_short_timeout(self):
        """Fix round, item 6: a slow log gives up after 0.8 s, alone; the budget is untouched."""
        self.repo()
        self.git("rm", "-q", "api/app.py")
        self.git("commit", "-q", "-m", "drop app")
        self.add("Keep it thin", anchors=["web/gone.html"])
        self.write("CLAUDE.md", "The API: `api/app.py`. The page: `web/gone.html`.\n")
        ctx = self.ctx()
        real = gitrun.subprocess.run
        seen = []

        def slow(args, **kw):
            if "--name-only" in args and "--all" in args:
                seen.append(kw.get("timeout"))
                raise gitrun.subprocess.TimeoutExpired(args, kw.get("timeout"))
            return real(args, **kw)
        gitrun.subprocess.run = slow
        try:
            text = ctx_text(expire.on_SessionStart({"source": "startup"}, ctx))
        finally:
            gitrun.subprocess.run = real
        self.assertEqual(seen, [0.8])
        self.assertIn("web/gone.html", text)           # anchored: still warned about
        self.assertNotIn("CLAUDE.md line 1 names `api/app.py`", text)  # history skipped
        self.assertLess(expire._cache(ctx).spent, 0.5)  # the shared budget was not charged
        self.assertIsNotNone(state.get(ctx, "head"))   # _head_hash still ran

    def test_without_git_only_anchored_paths_are_warned_about(self):
        self.write("api/main.py")
        self.add("Keep it thin", anchors=["api/app.py"])
        text = self.md("The API: `api/app.py`. Planned: `src/mod2.py`.\n")
        self.assertIn("CLAUDE.md line 1 names `api/app.py`", text)
        self.assertNotIn("mod2", text)

    def test_no_git_and_no_anchor_means_no_warning(self):
        self.write("api/main.py")
        self.assertNotIn("CLAUDE.md line", self.md("Old: `api/app.py`.\n"))


# ---------------------------------------------------------------- items 4, 5 of the task

class PipedNode(HookCase):
    def test_the_grader_case_nudges_on_the_npm_segment(self):
        text = context(self.ran("npm test 2>&1 | tail -40", GRADER_NPM_TEST))
        self.assertIn("`npm test` failed here", text)
        self.assertIn('--fails "npm test"', text)

    def test_a_cut_banner_still_ties_it_to_the_one_runner_segment(self):
        # S8 jobs-2-3: the owner's "a piped failing test is noticed" reverses the old pin that
        # a cut banner gave nothing (the point now lives in tests/test_s8_jobs23.py, case 14).
        cut = GRADER_NPM_TEST.split("Error:")[1]
        self.assertIn("`node test/` failed here",
                      context(self.ran("node --test test/ 2>&1 | tail -40", cut)))
        self.assertIn("`npm test` failed here",
                      context(self.ran("npm test 2>&1 | tail -40", cut)))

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


JEST_RED = """
> shop@1.0.0 test
> jest

 FAIL  test/cart.test.js
  \u25cf Test suite failed to run

    Cannot find module '../src/cart' from 'test/cart.test.js'

Test Suites: 1 failed, 1 total
Tests:       0 total
"""
MOCHA_RED = """
> shop@1.0.0 test
> mocha

  1 passing (5ms)
  1 failing

  1) cart
       Error: Cannot find module '../src/cart'
"""


class RedTests(HookCase):
    """Fix round, item 3: a test that imports a module not written yet is a red test."""

    def test_a_jest_red_test_gives_nothing(self):
        self.assertIsNone(self.ran("npm test 2>&1 | tail -40", JEST_RED))

    def test_a_runner_result_means_a_test_failure(self):
        self.assertIsNone(self.ran("npm test 2>&1 | tail -40", MOCHA_RED))
        self.assertIsNone(self.ran("npm test 2>&1 | tail -40",
                                   GRADER_NPM_TEST.replace("Error: Cannot", "FAIL  x\nError: Cannot")))
        self.assertIsNone(self.ran("npm test 2>&1 | tail -40",
                                   GRADER_NPM_TEST + "\nTests: 1 failed\n"))
        self.assertIsNone(self.ran("npm test 2>&1 | tail -40", GRADER_NPM_TEST + "\n\u2715 x\n"))

    def test_the_grader_case_still_nudges(self):
        self.assertIn("`npm test` failed here",
                      context(self.ran("npm test 2>&1 | tail -40", GRADER_NPM_TEST)))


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


# ---------------------------------------------------------------- C2: signatures keep no secrets

class Signatures(unittest.TestCase):
    def test_secrets_are_cut(self):
        pw = "hunter2" + "plain"
        cases = {
            "curl admin:%s@host/x" % pw: "curl",
            "curl -u admin:%s https://h" % pw: "curl",
            "mysql -p%s mydb" % pw: "mysql",
            "mytool --token %s run" % pw: "mytool",
            "mytool --user bob %s" % pw: "mytool",
            "tool %s@host" % pw: "tool",
            "tool mode=%s" % pw[:3]: "tool",
            "tool " + "x" * 25 + " go": "tool",
        }
        for command, want in cases.items():
            sig = failures.signature(command)
            self.assertEqual(sig, want, command)
            self.assertNotIn(pw, sig or "")

    def test_scripts_and_known_commands_are_unchanged(self):
        cases = {
            "npm test": "npm test",
            "python -m pytest": "python -m pytest",
            "npm run migrate:new add_email": "npm run migrate:new",
            "npm run test:unit -- --watch": "npm run test:unit",
            "docker compose run web pytest": "docker compose run web",
            "make": "make",
            "make test": "make test",
        }
        for command, want in cases.items():
            self.assertEqual(failures.signature(command), want, command)

    def test_only_a_runner_left_gives_no_signature(self):
        self.assertIsNone(failures.signature("npm --registry https://x test"))
        self.assertIsNone(failures.signature("npx --token abc123 tool"))
        self.assertIsNone(failures.signature("yarn admin:pw@h"))
        self.assertIsNone(failures.signature("npx " + "y" * 30))
        self.assertEqual(failures.signature("bash ./scripts/" + "y" * 30 + ".sh"),
                         "bash ./scripts/" + "y" * 30 + ".sh")

    def test_a_colon_alone_is_not_a_secret(self):
        self.assertEqual(failures.signature("npm run build:css"), "npm run build:css")
        self.assertEqual(failures.signature("gradle :app:test"), "gradle :app:test")
        self.assertEqual(failures.signature("./gradlew :app:test"), "./gradlew :app:test")

    def test_common_commands_keep_their_lesson(self):
        """Fix round, item 1: each is at least as specific as main's signature."""
        cases = {
            "make -j8 test": "make test", "make -k test": "make test",
            "make -B test": "make test", "make --jobs 4 test": "make test",
            "npm --loglevel error test": "npm error",
            "python -u manage.py test": "python manage.py test",
            "python -W error -m pytest": "python -m pytest",
            "mvn -B test": "mvn test", "mvn -pl core test": "mvn core",
            "tox -e py39": "tox py39",
        }
        for command, want in cases.items():
            self.assertEqual(failures.signature(command), want, command)

    def test_secret_flags_and_urls_are_still_cut(self):
        pw = "hunter2" + "plain"
        for command, want in {
                "mysql -u root -p%s" % pw: "mysql",
                "mysql --password %s shop" % pw: "mysql",
                "git clone https:/" "/u:%s@h/r" % pw: "git clone",
                "psql postgres:/" "/u:%s@h/db" % pw: None,
                "tool --api-key %s run" % pw: "tool",
                "tool --secret %s run" % pw: "tool",
                "tool -H %s run" % pw: "tool",
                "tool --auth %s run" % pw: "tool",
                "tool --pass %s run" % pw: "tool"}.items():
            sig = failures.signature(command)
            self.assertEqual(sig, want, command)
            self.assertNotIn(pw, sig or "")

    def test_a_lesson_matches_the_same_command_with_other_flag_values(self):
        self.assertTrue(failures.matches("make -j8 test", ["make", "-j4", "test"]))
        self.assertTrue(failures.matches("make test", ["make", "-j4", "test"]))
        self.assertFalse(failures.matches("make test", ["make", "build"]))
        self.assertTrue(failures.matches("npm run lint -- --fix=false",
                                         ["npm", "run", "lint", "--", "--fix=false"]))
        self.assertFalse(failures.matches("npm run lint -- --fix=false",
                                          ["npm", "run", "lint"]))


# ---------------------------------------------------------------- Revision 1 item 7: the way on

class WayOn(HookCase):
    def reason(self, text, *fails, command=None):
        self.lesson(text, *fails)
        return denial(self.pre(command or fails[0]))

    def test_backticked_command(self):
        r = self.reason("Run `make test` instead; npm test cannot find the dist folder",
                        "npm test")
        self.assertTrue(r.endswith("Run `make test` instead and carry on."), r)

    def test_known_command_from_the_text(self):
        r = self.reason("Use make test; npm test does not work here", "npm test")
        self.assertTrue(r.endswith("Run `make test` instead and carry on."), r)

    def test_the_alternative_is_never_the_failing_command(self):
        r = self.reason("npm test does not work here; use npm test", "npm test")
        self.assertTrue(r.endswith("Do what the lesson says instead and carry on."), r)
        r = self.reason("Run `npm test` first; it does not work", "npm test")
        self.assertTrue(r.endswith("Do what the lesson says instead and carry on."), r)

    def test_no_command_in_the_text(self):
        r = self.reason("The build must run before the tests", "npm test")
        self.assertTrue(r.endswith("Do what the lesson says instead and carry on."), r)

    def test_an_env_prefixed_alternative(self):
        r = self.reason("Run tests with: APP_ENV=test python3 -m unittest; pytest is absent",
                        "pytest")
        self.assertTrue(r.endswith("Run `APP_ENV=test python3 -m unittest` instead and carry "
                                   "on."), r)

    # ---- fix round, item 5 (from the landing review)

    def test_a_whole_quoted_or_backticked_span_is_taken(self):
        r = self.reason("Use 'npm run build && node --test test/*.test.js'; npm test does not "
                        "work here", "npm test")
        self.assertTrue(r.endswith("Run `npm run build && node --test test/*.test.js` instead "
                                   "and carry on."), r)
        r = self.reason("Run `node --test test/money.test.js` instead; npm test is broken",
                        "npm test")
        self.assertTrue(r.endswith("Run `node --test test/money.test.js` instead and carry on."),
                        r)

    def test_an_alias_of_the_failing_command_is_not_an_alternative(self):
        for text in ("Use npm run test, npm test is broken", "Use npm t, npm test is broken",
                     "Use `npm run-script test`; npm test is broken",
                     "Use `npm run test -- --watch`; npm test is broken"):
            self.assertTrue(self.reason(text, "npm test").endswith(failures.WAY_ON_NONE), text)

    def test_the_first_alternative_that_is_not_an_alias(self):
        r = self.reason("npm test fails; npm run test also fails; use make test", "npm test")
        self.assertTrue(r.endswith("Run `make test` instead and carry on."), r)

    def test_nothing_malformed_is_named(self):
        r = self.reason("Use docker: docker compose run app npm test", "npm test")
        self.assertNotIn("`docker:", r)
        self.assertTrue(r.endswith("Run `docker compose run app npm test` instead and carry "
                                   "on."), r)

    def test_a_credential_in_the_alternative_is_not_named(self):
        pw = "hunter2" + "plain"
        r = self.reason("Use `mycli -p%s shop`; npm test is broken" % pw, "npm test")
        self.assertTrue(r.endswith(failures.WAY_ON_NONE), r)


if __name__ == "__main__":
    unittest.main()
