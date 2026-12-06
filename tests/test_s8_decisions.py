"""S8 lane "decisions": a rule's own command goes through, and a commit hash that git confirms
is kept.

Every secret-shaped value is built at runtime, so this file holds no secret shape.
"""

import contextlib
import io
import json
import os
import subprocess
import unittest
import uuid
from unittest import mock

from support import ProjectCase

from say_once import main, scope


class HookBase(ProjectCase):
    """The CLI in-process and the hooks through main.dispatch, with a data dir."""

    def fast(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.dict(os.environ, {"SAY_ONCE_PROJECT": self.proj}), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main.run_cli(list(args))
        return subprocess.CompletedProcess(args, code, out.getvalue(), err.getvalue())

    def cli(self, *args, **env):
        return self.fast(*args)

    def saved(self, text, *scope_args):
        r = self.fast("add", "--text", text, "--why", "w", "--quote", "q", "--by", "person",
                      *scope_args)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.split()[1]

    def run_hook(self, event, payload, session=None):
        payload = dict(payload, session_id=session or str(uuid.uuid4()), cwd=self.proj)
        env = {"CLAUDE_PROJECT_DIR": self.proj, "CLAUDE_PLUGIN_DATA": self.data}
        with mock.patch.dict(os.environ, env):
            out = main.dispatch(event, json.dumps(payload))
        return json.loads(out)["hookSpecificOutput"] if out else {}

    def pre(self, command, session=None):
        return self.run_hook("PreToolUse", {"tool_name": "Bash",
                                            "tool_input": {"command": command}}, session)


# ------------------------------------------------------------------ A: the rule's own command

class RecommendsBase(HookBase):
    def refused(self, out, rid):
        self.assertEqual(out.get("permissionDecision"), "deny", out)
        self.assertIn(rid, out.get("permissionDecisionReason", ""))

    def allowed(self, out, rid):
        self.assertNotEqual(out.get("permissionDecision"), "deny", out)
        self.assertIn(rid, out.get("additionalContext", ""), out)

    def refuse_all(self, text, prefix, commands, *extra):
        rid = self.saved(text, "--command", prefix, *extra)
        for command in commands:
            self.refused(self.pre(command), rid)

    def allow_then_refuse(self, text, prefix, ok, plain, *extra):
        rid = self.saved(text, "--command", prefix, *extra)
        self.allowed(self.pre(ok), rid)
        for command in plain:
            self.refused(self.pre(command), rid)  # a fresh session each time
        return rid


LINT = "npm run lint"
FIX_FALSE = "npm run lint -- --fix=false"

# (name, rule text, prefix, commands that must still be refused once)
MUST_REFUSE = [
    ("01_publish_requires_approval", "npm publish requires approval from the release manager",
     "npm publish", ["npm publish", "npm publish --tag next"]),
    ("02_terraform_ask_before", "Ask before terraform apply in prod", "terraform apply",
     ["terraform apply", "terraform apply -auto-approve"]),
    ("03_only_paulo", "Only Paulo runs make deploy", "make deploy", ["make deploy"]),
    ("04_confirm_with_the_person", "Confirm with the person before git push origin main",
     "git push", ["git push origin main"]),
    ("05_dry_run_then_ci_only",
     "Run npm publish --dry-run before a release; npm publish itself only from CI",
     "npm publish", ["npm publish --dry-run", "npm publish"]),
    ("06_never_by_hand", "never run npm publish by hand", "npm publish", ["npm publish"]),
    ("07_fix_is_wrong", "`npm run lint -- --fix` is wrong; use `npm run lint -- --fix=false`",
     LINT, ["npm run lint -- --fix"]),
    ("16_never_ever", "Never, ever use `npm ci` here", "npm", ["npm ci"]),
    ("17_under_any_circumstances", "Do not, under any circumstances, use `npm ci`", "npm",
     ["npm ci"]),
    ("18_under_no_circumstances", "Under no circumstances should you use `npm ci`", "npm",
     ["npm ci"]),
    ("19_must_not_ever", "You must not ever, for any reason at all, use `git push --force`",
     "git push", ["git push --force"]),
    ("20_curly_apostrophe", "Don’t use `npm ci`", "npm", ["npm ci"]),
    ("21_now_banned", "We used to use `npm ci` (now banned)", "npm", ["npm ci"]),
    ("21b_capitals", "NEVER use `npm ci`", "npm", ["npm ci"]),
    # Only the nearest-positive-word check (A4) refuses this one.
    ("22_no_positive_word", "`npm run lint -- --fix=true` rewrites the vendored files", LINT,
     ["npm run lint -- --fix=true"]),
    # Only the strictly-longer check (A1) refuses this one.
    ("23_same_as_prefix", "Use `npm publish`", "npm publish", ["npm publish"]),
]


def _refuse_test(text, prefix, commands):
    def test(self):
        self.refuse_all(text, prefix, commands)
    return test


class MustStillRefuse(RecommendsBase):
    """Every restricted command still refuses once."""


for _name, _text, _prefix, _commands in MUST_REFUSE:
    setattr(MustStillRefuse, "test_refuses_" + _name, _refuse_test(_text, _prefix, _commands))


class RecommendedCommand(RecommendsBase):
    def test_08_never_plain_use_full(self):
        self.allow_then_refuse("never plain npm run lint; use npm run lint -- --fix=false", LINT,
                               FIX_FALSE, [LINT, "npm run lint -- --fix"])

    def test_09_long_sentence(self):
        self.allow_then_refuse(
            "In this repo lint is run with npm run lint -- --fix=false, never plain npm run "
            "lint, because plain lint rewrites the vendored files", LINT, FIX_FALSE, [LINT])

    def test_10_use_make_test(self):
        self.allow_then_refuse("Use `make test` instead of `make`", "make", "make test", ["make"])

    def test_11_npm_ci_not_install(self):
        self.allow_then_refuse("Use `npm ci`, not `npm install`", "npm", "npm ci",
                               ["npm install"])

    def test_12_fix_is_wrong_allows_fix_false(self):
        rid = self.saved("`npm run lint -- --fix` is wrong; use `npm run lint -- --fix=false`",
                         "--command", LINT)
        self.allowed(self.pre(FIX_FALSE), rid)

    def test_13_write_hit_in_same_call_wins(self):
        rid = self.saved("never plain npm run lint; use npm run lint -- --fix=false",
                         "--command", LINT)
        self.refused(self.pre(FIX_FALSE + " && npm run lint"), rid)

    def test_14_path_write_wins(self):
        rid = self.saved("never plain npm run lint; use npm run lint -- --fix=false",
                         "--command", LINT, "--path", "src/**")
        self.refused(self.pre(FIX_FALSE + " > src/out.txt"), rid)

    def test_15_after_allowed_call_plain_is_not_refused(self):
        # Today's "refuse once": any earlier show of the rule in the session ends the refusal.
        rid = self.saved("never plain npm run lint; use npm run lint -- --fix=false",
                         "--command", LINT)
        self.allowed(self.pre(FIX_FALSE, "same"), rid)
        self.assertEqual(self.pre(LINT, "same"), {})

    def test_read_in_the_same_call_does_not_refuse_it(self):
        rid = self.saved("never plain npm run lint; use npm run lint -- --fix=false",
                         "--command", LINT, "--path", "src/**")
        self.allowed(self.pre("cat src/a.js; " + FIX_FALSE), rid)
        self.allowed(self.pre(FIX_FALSE + "; cat src/a.js"), rid)

    def test_the_rule_is_marked_shown(self):
        rid = self.saved("never plain npm run lint; use npm run lint -- --fix=false",
                         "--command", LINT)
        self.allowed(self.pre(FIX_FALSE, "s1"), rid)
        self.assertTrue(scope.was_shown(self._ctx("s1"), rid))

    def _ctx(self, session):
        with mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": self.proj,
                                          "CLAUDE_PLUGIN_DATA": self.data}):
            return main.build_ctx(True, {"session_id": session, "cwd": self.proj})


class RecommendsUnit(unittest.TestCase):
    def test_signature_and_pure(self):
        text = "never plain npm run lint; use npm run lint -- --fix=false"
        words = FIX_FALSE.split()
        self.assertTrue(scope.recommends(text, LINT, words))
        self.assertFalse(scope.recommends(text, LINT, LINT.split()))
        self.assertFalse(scope.recommends(text, LINT, ["npm", "run", "lint", "--fix"]))

    def test_known_limits(self):
        # Two sentences the rule cannot read; named in the audit as known limits.
        self.assertTrue(scope.recommends("use `git push --force` and you are fired", "git push",
                                         ["git", "push", "--force"]))
        self.assertTrue(scope.recommends("prefer `npm ci`. It is banned on CI though", "npm",
                                         ["npm", "ci"]))


if __name__ == "__main__":
    unittest.main()
