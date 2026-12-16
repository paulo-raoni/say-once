"""S8 lane "decisions": a rule's own command goes through, and a commit hash that git confirms
is kept.

Every secret-shaped value is built at runtime, so this file holds no secret shape.
"""

import contextlib
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
import unittest
import uuid
from unittest import mock

from support import ProjectCase, clean_env, needs_git, sync_off

from say_once import gitrun, main, scope, secrets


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
    # Landing review of learn-import, finding 1: at equal length the rule's own words must hold
    # no ban, condition or approval word, or the bare command refuses once.
    ("24_but_only_after_approval",
     "Use `npm publish`, but only after the release manager approves", "npm publish",
     ["npm publish"]),
    ("25_but_ask_first", "Use `npm publish`, but ask the owner first", "npm publish",
     ["npm publish"]),
    ("26_forbidden_without_approval", "Use `npm publish`, it is forbidden without approval",
     "npm publish", ["npm publish"]),
    ("27_never_to_main", "Run `git push`; never to main without review", "git push",
     ["git push"]),
    ("28_approval_first_then", "Get approval first. Then run `npm publish`.", "npm publish",
     ["npm publish"]),
    ("29_ask_first_then", "Ask the owner first. Then run `npm publish`", "npm publish",
     ["npm publish"]),
    ("30_not_on_fridays", "Do not deploy on Fridays. Use `npm publish`", "npm publish",
     ["npm publish"]),
    ("31_with_permission", "Use `npm publish` with permission from Ana", "npm publish",
     ["npm publish"]),
    ("32_once_ci_is_green", "Run `git push` once CI is green", "git push", ["git push"]),
    ("33_when_the_owner_says", "Run `git push` when the owner says so", "git push",
     ["git push"]),
    ("34_needs_sign_off", "Use `npm publish` - needs sign-off", "npm publish", ["npm publish"]),
    ("35_needs_a_flag", "Run `npm test` with `--runInBand`", "npm test", ["npm test"]),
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

    def test_23_same_as_prefix(self):
        # Owner, 2026-12-06 (plan/slices.md, "Owner answers and the order to the freeze", item 2):
        # "A command a rule recommends goes through on first use; test 23 changes by this
        # ruling." It was a must-refuse row; a recommended command equal to the prefix now
        # goes through.
        rid = self.saved("Use `npm publish`", "--command", "npm publish")
        self.allowed(self.pre("npm publish"), rid)

    def test_run_them_with_npm_test_not_jest(self):
        rid = self.saved("Run them with `npm test`, not Jest", "--command", "npm test")
        self.allowed(self.pre("npm test", "same"), rid)
        self.assertEqual(self.pre("npm test", "same"), {})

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


# ------------------------------------------------------------------ B: commit hashes

HEX_ARG = re.compile(r"[0-9a-f]{7,64}\Z")
FULL_ARG = re.compile(r"(?:[0-9a-f]{40}|[0-9a-f]{64})\Z")


def allowed_shape(args, confined):
    """The only git calls the scrubber may make, and always confined."""
    if confined is not True:
        return False
    if args == ["config", "--get-regexp", r"^(extensions\.partialclone|remote\..*\.promisor)$"]:
        return True
    if len(args) == 3 and args[:2] == ["cat-file", "-e"] and args[2].endswith("^{commit}"):
        return bool(HEX_ARG.match(args[2][:-len("^{commit}")]))
    if len(args) == 2 and args[0] == "rev-parse" and args[1].startswith("--disambiguate="):
        return bool(HEX_ARG.match(args[1][len("--disambiguate="):]))
    if len(args) == 3 and args[:2] == ["cat-file", "-t"]:
        return bool(FULL_ARG.match(args[2]))
    return False


def made_up(n, length=40):
    """A hex string that no repository holds and that the entropy pass redacts."""
    i = 0
    while True:
        i += 1
        h = hashlib.sha256(("made up %d %d" % (n, i)).encode()).hexdigest()[:length]
        if secrets._looks_entropic(h):
            return h


@needs_git
class CommitCase(HookBase):
    """A test project that is a real git repository with commits."""

    git = True

    def setUp(self):
        super().setUp()
        self.secret_calls = []
        real = gitrun.run

        def spy(root, args, timeout, input_text=None, confined=False):
            if sys._getframe(1).f_globals.get("__name__") == "say_once.secrets":
                self.secret_calls.append((list(args), confined))
            return real(root, args, timeout, input_text, confined)

        patcher = mock.patch.object(gitrun, "run", spy)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.addCleanup(self.assert_every_call_is_pure_hex)
        self.addCleanup(secrets.set_project_root, None)
        self.H = self.commit(self.proj, "first")

    def assert_every_call_is_pure_hex(self):
        for args, confined in self.secret_calls:
            self.assertTrue(allowed_shape(args, confined), (args, confined))

    def g(self, repo, *args, **env):
        r = subprocess.run(["git", "-C", repo] + list(args), stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, universal_newlines=True, env=clean_env(**env))
        return r.stdout.strip() if r.returncode == 0 else None

    def commit(self, repo, message):
        """Commit until the hash is one the entropy pass redacts; return it."""
        for i in range(40):
            self.g(repo, "-c", "user.name=t", "-c", "user.email=t@localhost", "commit",
                   "--allow-empty", "-q", "-m", "%s %d" % (message, i))
            head = self.g(repo, "rev-parse", "HEAD")
            if secrets._looks_entropic(head):
                return head
        self.fail("no entropic hash")

    def other_repo(self, name):
        path = os.path.join(self.tmp, name)
        os.makedirs(path)
        subprocess.run(["git", "init", "-q", path], check=True, env=clean_env())
        return path, self.commit(path, name)

    def scrub(self, text, root=True, env=()):
        secrets.clear_env_cache()
        secrets.set_project_root(self.proj if root is True else root)
        try:
            return secrets.scrub(text, env)[0]
        finally:
            secrets.set_project_root(None)

    def hex_calls(self, hexstr):
        return [a for a, _ in self.secret_calls if any(hexstr in x for x in a)]

    def rule_text(self, rid):
        return self.read_rule(rid)["text"]


class KeptHash(CommitCase):
    def text(self, h=None):
        return "Never revert commit %s: it fixes the rounding bug" % (h or self.H)

    def test_13_added_listed_and_recalled(self):
        self.assertNotIn(self.H, secrets.scrub(self.text())[0], "no root: redacted")
        rid = self.saved(self.text())
        self.assertIn(self.H, self.rule_text(rid))
        self.assertIn(self.H, self.fast("list").stdout)
        self.run_hook("SessionStart", {"source": "startup"})
        self.assertIn(self.H, self.claude_md())

    def test_13_recalled_with_the_opt_out(self):
        sync_off(self)  # the opt-out recalls the rule in the context
        self.saved(self.text())
        started = self.run_hook("SessionStart", {"source": "startup"})
        self.assertIn(self.H, started.get("additionalContext", ""))

    def claude_md(self):
        with open(os.path.join(self.proj, "CLAUDE.md"), encoding="utf-8") as f:
            return f.read()

    def test_made_up_hash_is_still_redacted(self):
        fake = made_up(1)
        rid = self.saved(self.text(fake))
        self.assertNotIn(fake, self.rule_text(rid))
        self.assertIn("[secret]", self.rule_text(rid))
        self.assertNotIn(fake, self.fast("list").stdout)

    def test_15_hash_in_a_path_segment(self):
        url = "https://github.com/org/repo/commit/" + self.H
        self.assertNotIn(self.H, secrets.scrub(url)[0])
        self.assertIn(self.H, self.scrub(url))

    def test_16_guard_lets_an_edit_through(self):
        claude = self.write("CLAUDE.md", "a\n")
        payload = {"tool_name": "Edit", "tool_input": {
            "file_path": claude, "old_string": "a", "new_string": "Do not revert " + self.H}}
        self.assertNotIn("permissionDecision", self.run_hook("PreToolUse", payload))

    def test_24_character_prefix_of_a_real_hash_is_a_commit_prefix(self):
        # A real prefix of this repo's commit is a hash git confirms; a tag with that name does
        # not change that, because the check never resolves a name.
        prefix = self.H[:24]
        self.g(self.proj, "tag", prefix, "HEAD")
        self.assertIn(prefix, self.scrub("revert " + prefix))

    def test_8_one_git_call_per_hash_in_a_dispatch(self):
        self.saved(self.text())
        self.secret_calls.clear()
        self.run_hook("SessionStart", {"source": "startup"})
        self.assertIn(self.H, self.claude_md())
        cat = [a for a in self.hex_calls(self.H) if a[0] == "cat-file"]
        self.assertEqual(len(cat), 1, self.secret_calls)

    def test_8_one_git_call_per_hash_in_a_dispatch_with_the_opt_out(self):
        sync_off(self)
        self.saved(self.text())
        self.secret_calls.clear()
        started = self.run_hook("SessionStart", {"source": "startup"})
        self.assertIn(self.H, started.get("additionalContext", ""))
        cat = [a for a in self.hex_calls(self.H) if a[0] == "cat-file"]
        self.assertEqual(len(cat), 1, self.secret_calls)

    def test_8_the_same_hash_five_times_is_one_call(self):
        secrets.set_project_root(self.proj)
        self.addCleanup(secrets.set_project_root, None)
        for _ in range(5):
            self.assertIn(self.H, secrets.scrub("revert " + self.H)[0])
        cat = [a for a in self.hex_calls(self.H) if a[0] == "cat-file"]
        self.assertEqual(len(cat), 1, self.secret_calls)


class RedactedHash(CommitCase):
    def test_1_env_value_equal_to_a_commit(self):
        for line in ("DEPLOY_SHA=%s\n", "API_KEY=%s\n"):
            with self.subTest(line=line):
                self.write(".env", line % self.H)
                rid = self.saved("Never revert commit %s: rounding" % self.H)
                self.assertNotIn(self.H, self.rule_text(rid))
                # a call site that passes no .env values still redacts it
                self.assertNotIn(self.H, self.scrub("revert " + self.H))

    def test_1_guard_denies_an_env_value(self):
        self.write(".env", "DEPLOY_SHA=%s\n" % self.H)
        claude = self.write("CLAUDE.md", "a\n")
        payload = {"tool_name": "Edit", "tool_input": {
            "file_path": claude, "old_string": "a", "new_string": "Do not revert " + self.H}}
        self.assertEqual(self.run_hook("PreToolUse", payload).get("permissionDecision"), "deny")

    def test_1_env_value_that_holds_or_is_held_by_the_hash(self):
        self.write(".env", "SOME_VALUE=%s\n" % self.H[5:35])
        self.assertNotIn(self.H, self.scrub("revert " + self.H))
        self.write(".env", "SOME_VALUE=%sABC\n" % self.H)
        self.assertNotIn(self.H, self.scrub("revert " + self.H))

    def test_short_env_values_do_not_block(self):
        self.write(".env", "PORT=3000\nDEBUG=1\n")
        self.assertIn(self.H, self.scrub("revert " + self.H))

    def test_2_not_an_object(self):
        for text in (made_up(2), made_up(3, 24)):
            self.assertNotIn(text, self.scrub("revert " + text))

    def test_3_tree_and_blob(self):
        self.write("a.txt", "hello\n")
        self.g(self.proj, "add", "a.txt")
        self.commit(self.proj, "second")
        tree = self.g(self.proj, "rev-parse", "HEAD^{tree}")
        blob = self.g(self.proj, "rev-parse", "HEAD:a.txt")
        tried = 0
        for h in (tree, blob):
            for form in (h, h[:24], h[:30]):
                if secrets._looks_entropic(form):
                    tried += 1
                    self.assertNotIn(form, self.scrub("revert " + form), form)
        self.assertGreaterEqual(tried, 3)

    def test_4_no_git_answer(self):
        with mock.patch.object(gitrun, "run", return_value=None):
            self.assertNotIn(self.H, self.scrub("revert " + self.H))

    def test_4_project_without_a_repository(self):
        plain = os.path.join(self.tmp, "plain")
        os.makedirs(plain)
        self.assertNotIn(self.H, self.scrub("revert " + self.H, root=plain))

    def test_5_a_timeout_stops_all_calls(self):
        calls = []

        def fake(root, args, timeout, input_text=None, confined=False):
            calls.append(list(args))
            return None

        three = [made_up(i) for i in (4, 5, 6)]
        with mock.patch.object(gitrun, "run", fake):
            out = self.scrub(" ".join(three))
        self.assertEqual(len(calls), 1, calls)
        for h in three:
            self.assertNotIn(h, out)

    def test_6_only_pure_lowercase_hex_reaches_git(self):
        for text in (self.H.upper(), self.H + "xyz", "sha-" + self.H, self.H + "_suffix",
                     "x" + self.H):
            with self.subTest(text=text):
                self.secret_calls.clear()
                out = self.scrub("revert " + text)
                self.assertNotIn(self.H, out)
                self.assertNotIn(self.H.upper(), out)
                self.assertEqual(self.secret_calls, [], text)

    def test_7_a_cap_per_hook(self):
        many = [made_up(i) for i in range(10, 22)]
        out = self.scrub(" ".join(many))
        self.assertLessEqual(len(self.secret_calls), 8, len(self.secret_calls))
        for h in many:
            self.assertNotIn(h, out)

    def test_11_a_budget_of_time_per_hook(self):
        ticks = iter(range(0, 1000))
        many = [made_up(i) for i in range(30, 36)]
        with mock.patch.object(secrets, "_now", lambda: float(next(ticks))):
            out = self.scrub(" ".join(many))
        self.assertLessEqual(len(self.secret_calls), 2, self.secret_calls)
        for h in many:
            self.assertNotIn(h, out)

    def test_9_a_hash_inside_a_secret_phrase(self):
        for text in ("the token is %s" % self.H, "API_TOKEN=%s" % self.H,
                     "run it --token %s" % self.H, "password: %s" % self.H):
            with self.subTest(text=text):
                self.secret_calls.clear()
                self.assertNotIn(self.H, self.scrub(text))
                self.assertEqual(self.hex_calls(self.H), [], text)

    def test_10_root_unknown_after_a_hook_and_a_command(self):
        self.run_hook("UserPromptSubmit", {"prompt": "hello"})
        self.assertNotIn(self.H, secrets.scrub("revert " + self.H)[0])
        self.fast("list")
        self.assertNotIn(self.H, secrets.scrub("revert " + self.H)[0])

    def test_11_git_dir_in_the_environment(self):
        other, other_h = self.other_repo("other")
        env = {"GIT_DIR": os.path.join(other, ".git")}
        with mock.patch.dict(os.environ, env):
            self.assertNotIn(other_h, self.scrub("revert " + other_h))
            self.assertIn(self.H, self.scrub("revert " + self.H))

    def test_12_a_repository_above_the_project(self):
        sub = os.path.join(self.proj, "sub")
        os.makedirs(os.path.join(sub, ".say-once"))
        self.assertEqual(self.g(sub, "cat-file", "-t", self.H), "commit", "git alone finds it")
        self.assertNotIn(self.H, self.scrub("revert " + self.H, root=sub))

    def test_18_object_directories_of_another_repository(self):
        other, other_h = self.other_repo("other2")
        for name, value in (("GIT_ALTERNATE_OBJECT_DIRECTORIES", os.path.join(other, ".git", "objects")),
                            ("GIT_OBJECT_DIRECTORY", os.path.join(other, ".git", "objects"))):
            with self.subTest(name=name), mock.patch.dict(os.environ, {name: value}):
                self.assertNotIn(other_h, self.scrub("revert " + other_h))

    def test_environment_of_a_confined_call(self):
        names = ("GIT_OBJECT_DIRECTORY", "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_COMMON_DIR",
                 "GIT_NAMESPACE", "GIT_CONFIG_PARAMETERS", "GIT_CONFIG_COUNT", "GIT_CONFIG_KEY_0",
                 "GIT_CONFIG_VALUE_0", "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE")
        with mock.patch.dict(os.environ, {n: "x" for n in names}):
            confined = gitrun.environment(self.proj, True)
            loose = gitrun.environment(self.proj, False)
        for n in names:
            self.assertNotIn(n, confined)
        self.assertEqual(loose["GIT_CONFIG_COUNT"], "x")
        self.assertEqual(confined["GIT_NO_LAZY_FETCH"], "1")
        self.assertEqual(confined["GIT_NO_REPLACE_OBJECTS"], "1")
        self.assertNotIn("GIT_NO_LAZY_FETCH", loose)

    def test_17_partial_clone_never_runs_a_program(self):
        self.planted_program(hide_partial_clone=False)

    def test_17_the_environment_alone_stops_a_lazy_fetch(self):
        self.planted_program(hide_partial_clone=True)

    def planted_program(self, hide_partial_clone):
        origin, _ = self.other_repo("origin")
        self.g(origin, "config", "uploadpack.allowFilter", "true")
        self.g(origin, "config", "uploadpack.allowAnySHA1InWant", "true")
        clone = os.path.join(self.tmp, "clone")
        r = subprocess.run(["git", "clone", "-q", "--filter=blob:none", "file://" + origin, clone],
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=clean_env())
        if r.returncode != 0:
            self.skipTest("this git cannot make a partial clone here")
        marker = os.path.join(self.tmp, "marker")
        self.g(clone, "config", "protocol.ext.allow", "always")
        self.g(clone, "config", "remote.origin.url", "ext::sh -c touch%% %s" % marker)
        fake = made_up(40)
        # Sanity: git itself, left alone, runs the planted program for an unknown hash.
        subprocess.run(["git", "-C", clone, "cat-file", "-e", fake + "^{commit}"],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20,
                       env=clean_env())
        if not os.path.exists(marker):
            self.skipTest("this git does not fetch lazily for cat-file")
        os.remove(marker)
        real = gitrun.run

        def blind(root, args, timeout, input_text=None, confined=False):
            if hide_partial_clone and args[:1] == ["config"]:
                return 1, ""  # as if the config check had not been made
            return real(root, args, timeout, input_text, confined)

        with mock.patch.object(gitrun, "run", blind):
            out = self.scrub("revert " + fake, root=clone)
        self.assertNotIn(fake, out)
        self.assertFalse(os.path.exists(marker), "the planted program ran")

    def test_17_the_check_alone_stops_a_real_partial_clone(self):
        origin, _ = self.other_repo("origin3")
        self.g(origin, "config", "uploadpack.allowFilter", "true")
        self.g(origin, "config", "uploadpack.allowAnySHA1InWant", "true")
        clone = os.path.join(self.tmp, "clone3")
        r = subprocess.run(["git", "clone", "-q", "--filter=blob:none", "file://" + origin, clone],
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=clean_env())
        if r.returncode != 0:
            self.skipTest("this git cannot make a partial clone here")
        marker = os.path.join(self.tmp, "marker3")
        self.g(clone, "config", "protocol.ext.allow", "always")
        self.g(clone, "config", "remote.origin.url", "ext::sh -c touch%% %s" % marker)
        real_env = gitrun.environment

        def without_guard(root, confined):
            env = real_env(root, confined)
            env.pop("GIT_NO_LAZY_FETCH", None)
            return env

        fake = made_up(41)
        for unset in (None, "extensions.partialclone"):
            with self.subTest(unset=unset):
                if unset:  # only remote.origin.promisor is left to see
                    self.g(clone, "config", "--unset", unset)
                self.secret_calls.clear()
                with mock.patch.object(gitrun, "environment", without_guard):
                    out = self.scrub("revert " + fake, root=clone)
                self.assertNotIn(fake, out)
                self.assertEqual([a[0] for a, _ in self.secret_calls], ["config"])
                self.assertFalse(os.path.exists(marker), "the planted program ran")

    def test_partial_clone_config_stops_every_check(self):
        self.g(self.proj, "config", "extensions.partialClone", "origin")
        self.assertNotIn(self.H, self.scrub("revert " + self.H))
        self.assertEqual([a[0] for a, _ in self.secret_calls], ["config"], self.secret_calls)


class NamesAreNotCommits(CommitCase):
    """Ref names never count as commits."""

    def test_40_hex_ref_names(self):
        tree = self.g(self.proj, "rev-parse", "HEAD^{tree}")
        self.g(self.proj, "tag", tree, "HEAD")
        raw = subprocess.run(["git", "-C", self.proj, "cat-file", "-e", tree + "^{commit}"],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             env=clean_env()).returncode
        self.assertNotEqual(raw, 0, "git itself ignores a 40-hex ref name")
        if secrets._looks_entropic(tree):
            self.assertNotIn(tree, self.scrub("revert " + tree))
        nothing = made_up(50)
        self.g(self.proj, "tag", nothing, "HEAD")
        self.assertNotIn(nothing, self.scrub("revert " + nothing))

    def test_64_hex_ref_name_is_not_a_commit(self):
        name = made_up(51, 64)
        self.g(self.proj, "tag", name, "HEAD")
        raw = subprocess.run(["git", "-C", self.proj, "cat-file", "-e", name + "^{commit}"],
                             stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                             env=clean_env()).returncode
        self.assertEqual(raw, 0, "git resolves a 64-hex name as a ref in a 40-hex repository")
        self.assertNotIn(name, self.scrub("revert " + name))

    def test_prefix_of_a_tree_that_is_also_a_tag_name(self):
        for i in range(30):
            self.write("t%d.txt" % i, "tree %d\n" % i)
            self.g(self.proj, "add", "-A")
            self.commit(self.proj, "again %d" % i)
            tree = self.g(self.proj, "rev-parse", "HEAD^{tree}")
            if secrets._looks_entropic(tree[:24]):
                break
        self.assertTrue(secrets._looks_entropic(tree[:24]))
        self.g(self.proj, "tag", tree[:24], "HEAD")
        self.assertNotIn(tree[:24], self.scrub("revert " + tree[:24]))

    def test_28_hex_tag_name_that_is_no_prefix(self):
        name = made_up(52, 28)
        self.g(self.proj, "tag", name, "HEAD")
        self.assertNotIn(name, self.scrub("revert " + name))


if __name__ == "__main__":
    unittest.main()
