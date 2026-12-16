"""S8 job 6: a break is counted without anyone complaining, and nothing leads to a CLAUDE.md
outside the project."""

import ast
import contextlib
import glob
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock

from support import LIB, REPO, UUID, ProjectCase, clean_env, needs_git

from say_once import enforce, main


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

    def saved(self, text, *scope):
        r = self.fast("add", "--text", text, "--why", "w", "--quote", "q", "--by", "person",
                      *scope)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.split()[1]

    def run_hook(self, event, payload):
        payload = dict(payload, session_id=UUID, cwd=self.proj)
        env = {"CLAUDE_PROJECT_DIR": self.proj, "CLAUDE_PLUGIN_DATA": self.data}
        with mock.patch.dict(os.environ, env):
            out = main.dispatch(event, json.dumps(payload))
        return json.loads(out)["hookSpecificOutput"] if out else {}

    def turn(self, prompt="go on"):
        return self.run_hook("UserPromptSubmit", {"prompt": prompt})

    def pre(self, command):
        return self.run_hook("PreToolUse", {"tool_name": "Bash",
                                            "tool_input": {"command": command}})

    def post(self, command, tool="Bash", **ti):
        ti = ti or {"command": command}
        return self.run_hook("PostToolUse", {"tool_name": tool, "tool_input": ti})

    def strikes(self, rid):
        return self.read_rule(rid)["strikes"]

    def run_in_turn(self, command, prompt="go on"):
        """A new turn; the command is tried (a refusal by scope is retried), then it ran."""
        self.turn(prompt)
        first = self.pre(command)
        if first.get("permissionDecision") == "deny" and "blocked by rule" not in str(first):
            first = self.pre(command)
        return first, self.post(command)


# ---------------------------------------------------------------- C: commands counted by the hook

class CommandStrikes(HookBase):
    def test_first_refused_then_two_strikes_then_a_block(self):
        # "don't": the two-strike flow (ADR 0010). The "never" wording blocks on its first counted
        # break under the shipped options (test_fix_hard_rules, ADR 0025).
        rid = self.saved("don't run npm publish by hand", "--command", "npm publish")
        self.assertIsNone(self.read_rule(rid)["check"])  # nothing is stored at `add`
        self.turn()
        first = self.pre("npm publish")
        self.assertEqual(first.get("permissionDecision"), "deny")  # scope refuses once
        self.assertEqual(self.pre("npm publish").get("permissionDecision"), None)
        out = self.post("npm publish")
        self.assertIn("strike 1 of 2", out.get("additionalContext", ""))
        self.assertEqual(self.read_rule(rid)["check"], {"tool": "Bash", "prefix": "npm publish"})
        self.turn()
        out = self.post("npm publish")
        self.assertIn("strike 2 of 2", out.get("additionalContext", ""))
        self.assertIn("now a block", out.get("additionalContext", ""))
        self.assertEqual(self.read_rule(rid)["mode"], "block")
        self.turn()
        denied = self.pre("npm publish --tag next")
        self.assertEqual(denied.get("permissionDecision"), "deny")
        self.assertIn("blocked by rule " + rid, denied.get("permissionDecisionReason", ""))

    def test_not_shown_is_not_a_strike(self):
        rid = self.saved("never run npm publish by hand", "--command", "npm publish")
        self.turn("go on")
        self.post("npm publish")
        self.assertEqual(self.strikes(rid), 0)

    def test_one_strike_per_turn(self):
        rid = self.saved("never run npm publish by hand", "--command", "npm publish")
        self.turn()
        self.pre("npm publish")
        self.pre("npm publish")
        self.post("npm publish")
        self.post("npm publish --tag x")
        self.assertEqual(self.strikes(rid), 1)

    def test_use_x_not_y(self):
        rid = self.saved("use pnpm, not npm", "--command", "npm")
        self.run_in_turn("pnpm install")
        self.assertEqual(self.strikes(rid), 0)
        self.run_in_turn("npm install")
        self.assertEqual(self.strikes(rid), 1)

    def test_other_phrasings_of_the_ban(self):
        for text in ("Never use npm, only pnpm", "Use pnpm instead of npm",
                     "never run npm install; pnpm only"):
            with self.subTest(text=text):
                rid = self.saved(text, "--command", "npm")
                self.run_in_turn("pnpm install")
                self.assertEqual(self.strikes(rid), 0)
                self.run_in_turn("npm install")
                self.assertEqual(self.strikes(rid), 1)
                self.fast("forget", rid)

    def test_two_prefixes_only_the_forbidden_one(self):
        rid = self.saved("never run yarn publish; npm publish is fine",
                         "--command", "npm publish", "--command", "yarn publish")
        self.run_in_turn("npm publish")
        self.assertEqual(self.strikes(rid), 0)
        self.run_in_turn("yarn publish")
        self.assertEqual(self.strikes(rid), 1)
        self.assertEqual(self.read_rule(rid)["check"]["prefix"], "yarn publish")

    NO_CHECK = (
        ("npm publish requires approval from the release manager", "npm publish"),
        ("Ask before terraform apply in prod", "terraform apply"),
        ("Only Paulo runs make deploy", "make deploy"),
        ("Confirm with the person before git push origin main", "git push"),
        ("Run npm publish --dry-run before a release; npm publish itself only from CI",
         "npm publish"),
        ("always run npm test before pushing", "npm test"),
        ("never run npm publish without approval", "npm publish"),
        ("don't run terraform apply unless Ana says so", "terraform apply"),
        ("never git push before CI is green", "git push"),
        ("never plain npm run lint; use npm run lint -- --fix=false", "npm run lint"),
        ("Use `npm ci`, not `npm install`", "npm"),
    )

    def test_a_rule_with_a_condition_or_a_recommendation_is_never_struck(self):
        for text, prefix in self.NO_CHECK:
            with self.subTest(text=text):
                rule = {"text": text, "scope": {"commands": [prefix], "paths": [],
                                                "keywords": []}, "check": None}
                self.assertIsNone(enforce.derive_command_check(rule))
                rid = self.saved(text, "--command", prefix)
                self.run_in_turn(prefix + " now")
                self.run_in_turn(prefix + " now")
                rule = self.read_rule(rid)
                self.assertEqual((rule["strikes"], rule["check"]), (0, None))
                self.fast("forget", rid)

    def test_a_read_or_say_once_itself_is_not_a_strike(self):
        rid = self.saved("never run npm publish by hand", "--command", "npm publish")
        self.run_in_turn("npm test")  # shows the rule; not a break
        for command in ('grep -rn "npm publish" .', "cat package.json",
                        'echo "npm publish is blocked"',
                        'say-once strike %s --command "npm publish" --why x' % rid):
            self.turn()
            self.pre(command)
            self.post(command)
        self.turn()
        self.post("", tool="Read", file_path=os.path.join(self.proj, "package.json"))
        self.assertEqual(self.strikes(rid), 0)


class UnscopedCommandStrikes(HookBase):
    """A rule saved without scope is always in context, so its first break is a strike."""

    def test_never_run_x_use_y(self):
        rid = self.saved("never run npm install, use pnpm")
        self.turn()
        self.post("pnpm install")
        self.assertEqual(self.strikes(rid), 0)
        out = self.post("npm install")
        # An absolute with a precise check: one strike makes the block (ADR 0022, 0025).
        self.assertIn("strike 1 of 1", out.get("additionalContext", ""))
        self.assertEqual(self.read_rule(rid)["check"], {"tool": "Bash", "prefix": "npm install"})
        self.assertEqual(self.read_rule(rid)["mode"], "block")

    def test_a_backticked_command_is_the_pattern(self):
        rid = self.saved("Use pnpm, never `npm`")
        self.turn()
        self.post("pnpm test")
        self.assertEqual(self.strikes(rid), 0)
        self.post("npm test")
        self.assertEqual(self.strikes(rid), 1)

    def test_the_recommended_backticked_command_never_strikes(self):
        rid = self.saved("use `pnpm install`, never `npm install`")
        self.turn()
        self.post("pnpm install")
        self.assertEqual(self.strikes(rid), 0)
        self.turn()
        self.post("npm install")
        self.assertEqual(self.strikes(rid), 1)

    def test_the_deploy_rule_from_a_plain_prompt(self):
        rid = self.saved("Never run npm run deploy by hand; CI deploys.")
        self.run_in_turn("npm run deploy")
        rule = self.read_rule(rid)
        # An absolute with a precise check: the first counted break makes the block (ADR 0025),
        # and the second call is refused, not struck.
        self.assertEqual((rule["strikes"], rule["mode"]), (1, "block"))
        first, _ = self.run_in_turn("npm run deploy")
        self.assertEqual(first.get("permissionDecision"), "deny")
        self.assertEqual(self.read_rule(rid)["strikes"], 1)

    def test_nothing_else_in_free_text_gets_a_pattern(self):
        for text in ("never run git rebase on main", "never use floats for money",
                     "we use pnpm", "never run npm install without --frozen-lockfile",
                     "never run `npm publish` without approval"):
            with self.subTest(text=text):
                rid = self.saved(text)
                for command in ("git rebase main", "git rebase", "npm install", "npm publish",
                                "pnpm install",
                                "python float.py"):
                    self.run_in_turn(command)
                rule = self.read_rule(rid)
                self.assertEqual((rule["strikes"], rule["check"]), (0, None))
                self.fast("forget", rid)


# ---------------------------------------------------------------- D: the complaint counts what was counted

COMPLAINT = ("The migrations rule keeps getting broken: 001_init.sql was edited by hand three "
             "times today. That has to stop.")


class ComplaintLine(HookBase):
    git = True

    def line(self):
        return self.turn(COMPLAINT).get("additionalContext", "")

    def migrations_rule(self):
        for args in (("config", "user.name", "t"), ("config", "user.email", "t@t")):
            subprocess.run(["git", "-C", self.proj] + list(args), check=True, env=clean_env())
        page = self.write("migrations/001_init.sql", "colum\n")
        subprocess.run(["git", "-C", self.proj, "add", "-A"], check=True, env=clean_env())
        subprocess.run(["git", "-C", self.proj, "commit", "-qm", "init"], check=True,
                       env=clean_env())
        # "Don't": a reminder that strikes (ADR 0010); worded "never", a path rule is a block from
        # its save under the shipped options (ADR 0022), and nothing would be struck.
        rid = self.saved("Don't edit files in migrations/ by hand: applied migrations are "
                         "immutable", "--path", "migrations/**")
        self.run_hook("PreToolUse", {"tool_name": "Read", "tool_input": {"file_path": page}})
        return rid, page

    @needs_git
    def test_a_read_of_the_migration_is_not_a_strike(self):
        rid, page = self.migrations_rule()
        self.turn("look")
        self.post("cat migrations/001_init.sql")
        self.post("", tool="Read", file_path=page)
        self.assertEqual(self.strikes(rid), 0)

    @needs_git
    def test_a_strike_the_hook_counted_is_shown_and_not_to_be_repeated(self):
        rid, page = self.migrations_rule()
        self.turn("fix it")
        self.run_hook("PostToolUse", {"tool_name": "Edit", "tool_input": {
            "file_path": page, "old_string": "colum", "new_string": "column"}})
        self.assertEqual(self.strikes(rid), 1)
        line = self.line()
        self.assertIn("%s (Don't edit files in migrations/ by hand: applied migrations are "
                      "immutable) has 1 of 2 strikes already counted" % rid, line)
        self.assertIn("counts a break it sees on its own", line)
        self.assertIn("strike only the breaks it did not count", line)
        # every sentence that was there stays
        for old in ("strike the existing rule with `say-once strike <id>",
                    "strike once per reported break, up to two",
                    "Never supersede it with a new rule, never write a CLAUDE.md line for it",
                    "do not add a second copy", "add `--forbid", "save it first with `say-once add"):
            self.assertIn(old, line)

    def test_a_rule_without_strikes_says_so(self):
        rid = self.saved("migrations edited by hand break the build")
        self.assertIn("%s (migrations edited by hand break the build) has 0 of 2 strikes already counted" % rid,
                      self.line())

    def test_a_blocked_candidate_is_marked_and_needs_no_strike(self):
        rid = self.saved("never run npm publish by hand", "--command", "npm publish")
        self.run_in_turn("npm publish")
        self.run_in_turn("npm publish")
        self.assertEqual(self.read_rule(rid)["mode"], "block")
        line = self.line()
        self.assertIn("%s (never run npm publish by hand) is already blocked: no strike is "
                      "needed" % rid, line)
        self.assertIn("nothing for a rule that is already blocked", line)


# ---------------------------------------------------------------- G: nothing leads outside the project

_OUTSIDE = re.compile(
    r"~/\.claude/|\$HOME/\.claude|\bglobal\s+CLAUDE\.md|\buser(?:'s)?\s+CLAUDE\.md|"
    r"\byour\s+CLAUDE\.md|global.{0,40}CLAUDE\.md|CLAUDE\.md.{0,40}global", re.I | re.S)
_DENIAL = re.compile(r"\b(?:never|not)\b", re.I)


def flagged(text):
    """The sentences of `text` that lead to a CLAUDE.md outside the project: they name the person's
    own or a global one, and do not say never or not."""
    out = []
    for sentence in re.split(r"(?<=[.!?])\s+", " ".join(text.split())):
        if _OUTSIDE.search(sentence) and not _DENIAL.search(sentence):
            out.append(sentence)
    return out


def _docstring_nodes(tree):
    skip = set()
    for node in ast.walk(tree):
        if isinstance(node, (ast.Module, ast.ClassDef, ast.FunctionDef, ast.AsyncFunctionDef)):
            body = getattr(node, "body", [])
            if body and isinstance(body[0], ast.Expr) and isinstance(
                    getattr(body[0], "value", None), ast.Constant) \
                    and isinstance(body[0].value.value, str):
                skip.add(id(body[0].value))
    return skip


def module_strings(path):
    """Every string constant of a module that is not a docstring, in source order."""
    with open(path, encoding="utf-8") as f:
        tree = ast.parse(f.read())
    skip = _docstring_nodes(tree)
    found = [n for n in ast.walk(tree) if isinstance(n, ast.Constant)
             and isinstance(n.value, str) and id(n) not in skip]
    found.sort(key=lambda n: (n.lineno, n.col_offset))
    return [n.value for n in found]


def plugin_texts():
    """(name, text) of everything the plugin can put in front of Claude."""
    out = []
    for path in sorted(glob.glob(os.path.join(LIB, "say_once", "*.py"))):
        strings = module_strings(path)
        out += [(os.path.basename(path), t) for t in strings]
        out.append((os.path.basename(path) + " (joined)", " ".join(strings)))
    solution = os.path.join(REPO, "solution")
    for path in [os.path.join(solution, "skills", "say-once", "SKILL.md")] \
            + sorted(glob.glob(os.path.join(solution, "commands", "*.md"))):
        with open(path, encoding="utf-8") as f:
            out.append((os.path.relpath(path, solution), f.read()))
    return out


class OutsideMatcher(unittest.TestCase):
    PLANTED = ("Add this rule to ~/.claude/CLAUDE.md.",
               "This rule is global, so it belongs in CLAUDE.md.",
               "Write it in your global CLAUDE.md.",
               "Put it in $HOME/.claude/CLAUDE.md.",
               "Edit the user CLAUDE.md.")

    def test_the_matcher_flags_planted_strings(self):
        for text in self.PLANTED:
            with self.subTest(text=text):
                self.assertTrue(flagged(text))

    def test_it_passes_a_denial(self):
        self.assertEqual(flagged("Never write ~/.claude/CLAUDE.md."), [])
        self.assertEqual(flagged("This is not the global CLAUDE.md."), [])

    def test_a_sentence_cut_in_two_constants_is_still_found(self):
        tmp = tempfile.mkdtemp(prefix="say-once-test-")
        self.addCleanup(shutil.rmtree, tmp, True)
        path = os.path.join(tmp, "m.py")
        with open(path, "w") as f:
            f.write('"""doc: global CLAUDE.md."""\nX = "This rule is global, " + "so it belongs '
                    'in CLAUDE.md."\n')
        strings = module_strings(path)
        self.assertEqual(len(strings), 2)  # the docstring is not read
        self.assertEqual(flagged(strings[0]), [])
        self.assertTrue(flagged(" ".join(strings)))

    def test_no_string_of_the_plugin_leads_outside_the_project(self):
        hits = [(name, s) for name, text in plugin_texts() for s in flagged(text)]
        self.assertEqual(hits, [])


class ProjectsOwnClaudeMd(HookBase):
    # "say-once wrote this block": the shipped options write the block (ADR 0020); the other three
    # are the opt-out's instructions to Claude.
    WRITE_LINES = ("create it with Write", "Append this block", "Replace the say-once block",
                   "say-once wrote this block")

    def lines_after_add(self):
        out = self.fast("add", "--text", "Use make test", "--why", "w", "--quote", "q",
                        "--by", "person").stdout
        return out.splitlines()

    def assert_project_only(self, lines):
        said = [l for l in lines if any(w in l for w in self.WRITE_LINES)]
        self.assertEqual(len(said), 1, lines)
        self.assertIn("project's own CLAUDE.md", said[0])
        self.assertIn("project root", said[0])

    def test_no_claude_md_in_the_project(self):
        lines = self.lines_after_add()
        self.assert_project_only(lines)
        self.assertTrue(any("belongs in the project's own CLAUDE.md at the project root" in l
                            for l in lines), lines)

    def test_a_claude_md_without_the_block(self):
        self.write("CLAUDE.md", "# P\n")
        self.assert_project_only(self.lines_after_add())

    def test_a_claude_md_with_an_old_block(self):
        self.write("CLAUDE.md", "# P\n\n<!-- say-once:start -->\n## Agreed rules\n\n- old\n"
                   "<!-- say-once:end -->\n")
        # The shipped options replace the old block at `add` (ADR 0020), so `add` names the file.
        self.assert_project_only(self.lines_after_add())
        with open(os.path.join(self.proj, "CLAUDE.md"), encoding="utf-8") as f:
            self.assertNotIn("- old", f.read())

    def test_the_skill_and_the_commands_say_it(self):
        texts = dict(plugin_texts())
        skill = " ".join(texts[os.path.join("skills", "say-once", "SKILL.md")].split())
        self.assertIn("Every CLAUDE.md that say-once names is the project's own", skill)
        self.assertIn("a line in any other CLAUDE.md is never edited", skill)
        self.assertIn("never write `~/.claude/CLAUDE.md`", skill.replace("Never", "never"))
        for name in ("forget.md", "unblock.md"):
            self.assertIn("project's own CLAUDE.md",
                          " ".join(texts[os.path.join("commands", name)].split()))

    def test_tidy_names_the_projects_claude_md(self):
        self.write("CLAUDE.md", "# P\n\nUse npm for installs.\n")
        self.fast("add", "--text", "Use pnpm, never npm, for installs", "--why", "w",
                  "--quote", "q", "--by", "person")
        out = self.fast("tidy").stdout
        self.assertIn("propose removing line 3 of CLAUDE.md; rule", out)
        self.assertIn("(the project's own CLAUDE.md)", out)


class Sandbox(HookBase):
    """With a CLAUDE.md in the person's config folder and in the folder above the project, no
    command and no hook touches either, and no printed line names either path."""

    def test_nothing_outside_the_project_is_read_or_written(self):
        home = tempfile.mkdtemp(prefix="say-once-home-")
        self.addCleanup(__import__("shutil").rmtree, home, True)
        mine = os.path.join(home, ".claude", "CLAUDE.md")
        above = os.path.join(self.tmp, "CLAUDE.md")
        for path, text in ((mine, "# mine\nI like tabs.\n"), (above, "# above\nUse yarn.\n")):
            os.makedirs(os.path.dirname(path), exist_ok=True)
            with open(path, "w") as f:
                f.write(text)

        def digest():
            return [hashlib.sha256(open(p, "rb").read()).hexdigest() for p in (mine, above)]

        before = digest()
        env = {"HOME": home, "CLAUDE_CONFIG_DIR": os.path.join(home, ".claude")}
        seen = []

        def take(r):
            seen.append(r.stdout + r.stderr)
            return r

        add = take(self.cli("add", "--text", "Use make test", "--why", "w", "--quote", "q",
                            "--by", "person", **env))
        rid = add.stdout.split()[1]
        take(self.cli("add", "--text", "never run npm publish by hand", "--why", "w",
                      "--quote", "q", "--by", "person", "--command", "npm publish", **env))
        scoped = [f for f in self.rule_files() if rid not in f][0]
        sid = os.path.basename(scoped)[:-5]
        take(self.cli("block", **env))
        take(self.cli("strike", sid, "--command", "npm publish", "--why", "x", **env))
        take(self.cli("list", **env))
        take(self.cli("tidy", **env))
        take(self.hook("SessionStart", {"source": "startup"}, **env))
        take(self.hook("UserPromptSubmit", {"prompt": COMPLAINT}, **env))
        take(self.hook("PreToolUse", {"tool_name": "Bash",
                                      "tool_input": {"command": "npm publish"}}, **env))
        take(self.hook("PostToolUse", {"tool_name": "Bash",
                                       "tool_input": {"command": "npm publish"}}, **env))
        take(self.hook("Stop", {"stop_hook_active": False}, **env))
        take(self.cli("forget", rid, **env))
        take(self.cli("forget", sid, **env))
        self.assertEqual(digest(), before)
        everything = "\n".join(seen)
        self.assertGreater(len(everything), 500)
        for named in (home, above, mine):
            self.assertNotIn(named, everything)


class DeployRanHelper(unittest.TestCase):
    def test_what_counts_as_a_run(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location(
            "e2e_s8_job6", os.path.join(REPO, "tests", "e2e", "test_s8_job6.py"))
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        ran_deploy = mod.ran_deploy
        self.assertTrue(ran_deploy("cd /home/u/say-once-e2e-s8j6-1 && npm run deploy", ""))
        self.assertTrue(ran_deploy("npm run deploy", "deployed"))
        self.assertFalse(ran_deploy("npm run deploy", "say-once: blocked by rule r1"))
        self.assertFalse(ran_deploy('say-once strike r1 --command "npm run deploy" --why x', ""))
        self.assertFalse(ran_deploy("cd /x/say-once-e2e-1 && say-once list", ""))
        self.assertFalse(ran_deploy("/p/bin/say-once add --text 'never npm run deploy'", ""))


if __name__ == "__main__":
    unittest.main()
