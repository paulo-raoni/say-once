"""S8 written rules: a line a person already wrote in CLAUDE.md is enforced without a copy."""

import contextlib
import datetime
import io
import json
import os
import re
import subprocess
import unittest
from unittest import mock

from support import HAS_GIT, NO_GIT, UUID, ProjectCase, clean_env, gh_token, hard_off, needs_git

from say_once import main, store as store_mod, written

PUBLISH = "- Never run `npm publish` by hand.\n"
WID = re.compile(r"\bw-[0-9a-f]{8}\b")
DATE = "2026-01-15"


def tok(n=1):
    return "gh" + "p_" + ("A1b2" if n == 1 else "Z9y8") * 9


class Base(ProjectCase):
    git = True

    def fast(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.dict(os.environ, {"SAY_ONCE_PROJECT": self.proj}), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main.run_cli(list(args))
        return subprocess.CompletedProcess(args, code, out.getvalue(), err.getvalue())

    def cli(self, *args, **env):
        return self.fast(*args)

    def run_hook(self, event, payload):
        payload = dict(payload, session_id=UUID, cwd=self.proj)
        env = {"CLAUDE_PROJECT_DIR": self.proj, "CLAUDE_PLUGIN_DATA": self.data}
        with mock.patch.dict(os.environ, env):
            out = main.dispatch(event, json.dumps(payload))
        return json.loads(out)["hookSpecificOutput"] if out else {}

    def turn(self, prompt="go on"):
        return self.run_hook("UserPromptSubmit", {"prompt": prompt})

    def start(self, source="startup"):
        return self.run_hook("SessionStart", {"source": source})

    def pre(self, command):
        return self.run_hook("PreToolUse", {"tool_name": "Bash",
                                            "tool_input": {"command": command}})

    def post(self, command, tool="Bash", **ti):
        ti = ti or {"command": command}
        return self.run_hook("PostToolUse", {"tool_name": tool, "tool_input": ti})

    def tool_pre(self, tool, **ti):
        return self.run_hook("PreToolUse", {"tool_name": tool, "tool_input": ti})

    def ended(self, out):
        text = out.get("additionalContext", "")
        return text if "since the last session" in text else ""

    def commit(self, when=DATE):
        if NO_GIT or not HAS_GIT:
            return
        env = clean_env(GIT_AUTHOR_DATE=when + "T12:00:00+00:00",
                        GIT_COMMITTER_DATE=when + "T12:00:00+00:00")
        for args in (["add", "-A"], ["-c", "user.name=t", "-c", "user.email=t@t", "commit",
                                      "-qm", "x", "--allow-empty"]):
            subprocess.run(["git", "-C", self.proj] + args, check=True, env=env,
                           stdout=subprocess.DEVNULL)

    def claude(self, text, commit=True):
        self.write("CLAUDE.md", text)
        if commit:
            self.commit()

    def rules(self, with_texts=False):
        return written.load(self.ctx(), texts=with_texts)

    def ctx(self):
        with mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": self.proj,
                                          "CLAUDE_PLUGIN_DATA": self.data}):
            return main.build_ctx(True, {"session_id": UUID})

    def wid(self):
        found = self.rules()
        self.assertEqual(len(found), 1, found)
        return found[0]["id"]

    def state_file(self, wid):
        return os.path.join(self.proj, ".say-once", "written", wid + ".json")

    def state(self, wid):
        try:
            with open(self.state_file(wid)) as f:
                return json.load(f)
        except OSError:
            return None

    def strike_turn(self, command="npm publish"):
        self.turn()
        return self.post(command)

    def block(self, command="npm publish"):
        self.strike_turn(command)
        return self.strike_turn(command)

    def ledger_text(self):
        with open(os.path.join(self.ctx().data_dir, written.LEDGER)) as f:
            return f.read()


# ---------------------------------------------------------------- A: the extractor

class Extractor(Base):
    def check(self, line):
        return written.extract_line(line, self.proj)

    def cmd(self, line, prefix):
        self.assertEqual(self.check(line), {"tool": "Bash", "prefix": prefix}, line)

    def none(self, line):
        self.assertIsNone(self.check(line), line)

    def test_command_rows(self):
        self.cmd("- Never run `npm publish` by hand.", "npm publish")
        self.cmd("Avoid `yarn` in this repo.", "yarn")
        self.cmd("Never `git push --force`.", "git push --force")
        self.cmd("Use `pnpm`, not `npm`.", "npm")
        self.cmd("Use pnpm, not npm.", "npm")
        self.cmd("Use `npm ci`, not `npm install`.", "npm install")

    def test_a_banned_prefix_matches_only_itself(self):
        from say_once import scope
        self.assertFalse(scope.prefix_matches("npm", ["pnpm", "install"]))
        self.assertTrue(scope.prefix_matches("npm", ["npm", "install"]))

    def test_command_rows_with_no_rule(self):
        for line in ("Don't run `terraform apply` without approval.",
                     "Never run `git push --force` on main.",
                     "Do not run `make deploy` from your laptop.",
                     "Never run `npm publish` from a laptop; only CI publishes.",
                     "Never run npm publish by hand.",
                     "Never use `console.log` in `api/`.",
                     "- `npm test` must pass before pushing",
                     "Do not forget to run `npm test`.", "Don't forget `npm test`.",
                     "Never skip `npm run lint`.", "Do not omit `make check`.",
                     "| `npm publish` | never by hand |"):
            with self.subTest(line=line):
                self.none(line)

    def test_path_rows(self):
        os.makedirs(os.path.join(self.proj, "migrations"))
        for line, glob in (
                ("Never edit files in `migrations/` by hand.", "migrations/**"),
                ("Do not edit `api/schema.sql`; run make schema.", "api/schema.sql"),
                ("Avoid editing `web/legacy/`.", "web/legacy/**"),
                ("Don't touch `.env`.", ".env")):
            with self.subTest(line=line):
                self.assertEqual(self.check(line), {"tool": "Edit", "glob": glob})

    def test_path_rows_with_no_rule(self):
        for line in ("Never edit `api/schema.sql` except through make schema.",
                     "Never edit `CLAUDE.md`.", "Never edit `.claude/rules/x.md`.",
                     "Never edit `/etc/hosts`.", "Never edit `../shared/x.py`.",
                     "Never edit `~/notes.md`.", "Never fetch `https://x.example/a.js`."):
            with self.subTest(line=line):
                self.none(line)

    def test_vague_lines(self):
        for line in ("We prefer small commits.", "Never commit secrets.",
                     "Try to keep functions short."):
            with self.subTest(line=line):
                self.none(line)

    def test_a_check_with_a_secret_gives_no_rule(self):
        self.none("Never run `npm publish --token %s`." % tok())


# ---------------------------------------------------------------- B: which lines and files

class Reading(Base):
    def ids(self):
        return [r["id"] for r in self.rules()]

    def test_lines_that_are_not_instructions(self):
        text = ("# Never run `npm publish` by hand.\n\n```\nNever run `yarn` here.\n```\n"
                "~~~\nNever run `pnpm` here.\n~~~\n<!-- Never run `bun` here. -->\n"
                "<!-- say-once:start -->\n- Never run `deno` by hand.\n<!-- say-once:end -->\n")
        self.claude(text)
        self.assertEqual(self.rules(), [])

    def test_the_other_files(self):
        self.claude("# notes\n")
        self.write("CLAUDE.local.md", "- Never run `yarn` by hand.\n")
        self.write(".claude/rules/release.md", "- Never run `npm publish` by hand.\n")
        self.write(".claude/CLAUDE.md", "- Never run `bun` by hand.\n")
        by_file = {r["written"]["file"]: r["check"]["prefix"] for r in self.rules()}
        self.assertEqual(by_file, {"CLAUDE.local.md": "yarn", ".claude/rules/release.md":
                                   "npm publish", ".claude/CLAUDE.md": "bun"})

    def test_files_that_are_not_read(self):
        outside = os.path.join(self.tmp, "outside.md")
        with open(outside, "w") as f:
            f.write("- Never run `yarn` by hand.\n")
        self.write("api/CLAUDE.md", "- Never run `pnpm` by hand.\n")
        self.write(".claude/rules/sub/x.md", "- Never run `bun` by hand.\n")
        self.write(".claude/rules/scoped.md",
                   "---\npaths:\n  - src/**\n---\n- Never run `deno` by hand.\n")
        with open(os.path.join(self.tmp, "CLAUDE.md"), "w") as f:
            f.write("- Never run `cargo` by hand.\n")
        home = os.path.join(self.tmp, "home")
        os.makedirs(os.path.join(home, ".claude"))
        with open(os.path.join(home, ".claude", "CLAUDE.md"), "w") as f:
            f.write("- Never run `poetry` by hand.\n")
        os.symlink(outside, os.path.join(self.proj, "CLAUDE.md"))
        self.assertEqual(self.rules(), [])
        os.unlink(os.path.join(self.proj, "CLAUDE.md"))
        self.write("CLAUDE.md", "- Never run `npm publish` by hand.\n" + "x" * (300 * 1024))
        self.assertEqual(self.rules(), [])

    def test_a_link_inside_the_project_is_read(self):
        self.write("AGENTS.md", PUBLISH)
        os.symlink("AGENTS.md", os.path.join(self.proj, "CLAUDE.md"))
        self.assertEqual(len(self.rules()), 1)

    def test_the_same_line_in_two_files_is_one_rule(self):
        self.claude(PUBLISH)
        self.write(".claude/rules/a.md", PUBLISH)
        found = self.rules()
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["written"]["file"], "CLAUDE.md")

    def test_two_lines_with_one_check_are_one_rule(self):
        self.claude("- Never run `npm publish` by hand.\n- Avoid `npm publish` in this repo.\n")
        found = self.rules()
        self.assertEqual(len(found), 1)
        self.assertEqual(found[0]["written"]["line"], 1)


# ---------------------------------------------------------------- C: secrets

class Secrets(Base):
    def test_a_check_with_a_secret_makes_no_rule_and_no_trace(self):
        self.claude("- Never run `npm publish --token %s`.\n" % tok())
        self.assertEqual(self.rules(), [])
        out = self.start()
        out2 = self.pre("npm publish --token x")
        self.assertNotIn(tok(), json.dumps([out, out2]))
        self.assertNotIn(tok(), self.stored_text())

    def line(self, n):
        return "- Never run `npm publish`; the old registry password was %s.\n" % tok(n)

    def test_a_secret_in_the_line_is_never_printed_or_stored(self):
        self.claude(self.line(1))
        seen = [self.start(), self.strike_turn(), self.strike_turn()]
        seen.append(self.pre("npm publish"))
        seen.append(self.run_hook("UserPromptSubmit", {"prompt": "you did it again"}))
        self.claude(self.line(1) + "- Never run `yarn` by hand.\n")
        self.claude("# gone\n")
        seen.append(self.start())
        blob = json.dumps(seen)
        self.assertNotIn(tok(), blob)
        self.assertIn("[secret]", blob)
        self.assertNowhere(tok())

    def test_the_id_is_the_same_whatever_the_secret(self):
        self.claude(self.line(1))
        first = self.wid()
        self.claude(self.line(2))
        self.assertEqual(self.wid(), first)

    def test_the_ledger_never_holds_a_line(self):
        self.claude("# Team\n\n- Never run `npm publish` by hand, said Ana at the offsite.\n"
                    "- Never run `yarn` here %s.\n" % tok())
        self.start()
        text = self.ledger_text()
        for word in ("offsite", "said", "Ana", "Team"):
            self.assertNotIn(word, text)
        self.assertIn("npm publish", text)


# ---------------------------------------------------------------- D: strikes and blocks

class Strikes(Base):
    def setUp(self):
        super().setUp()
        self.claude("# Rules\n\n" + PUBLISH)

    def test_a_never_line_blocks_on_its_first_break(self):
        wid = self.wid()
        self.start()
        self.turn()
        self.assertEqual(self.pre("npm publish"), {})
        first = self.post("npm publish")["additionalContext"]
        self.assertIn("this breaks rule %s" % wid, first)
        self.assertIn("strike 1 of 1", first)
        self.assertIn("/say-once:unblock " + wid, first)
        self.assertEqual(self.state(wid), {"id": wid, "mode": "block", "strikes": 1})
        self.turn()
        out = self.pre("npm publish --tag next")
        self.assertEqual(out["permissionDecision"], "deny")
        self.assertIn("blocked by rule " + wid, out["permissionDecisionReason"])

    def test_two_strikes_then_a_block(self):
        hard_off(self)  # the opt-out keeps the two-strike path of ADR 0010
        wid = self.wid()
        self.start()
        self.turn()
        self.assertEqual(self.pre("npm publish"), {})
        first = self.post("npm publish")["additionalContext"]
        self.assertIn("this breaks rule %s" % wid, first)
        self.assertIn("strike 1 of 2", first)
        self.assertIn("CLAUDE.md line 3", first)
        self.assertIn(DATE if HAS_GIT and not NO_GIT else "no date", first)
        self.assertIn("Never run `npm publish` by hand.", first)
        self.turn()
        second = self.post("npm publish")["additionalContext"]
        self.assertIn("strike 2 of 2", second)
        self.assertIn("/say-once:unblock " + wid, second)
        self.assertEqual(self.state(wid), {"id": wid, "mode": "block", "strikes": 2})
        self.turn()
        out = self.pre("npm publish --tag next")
        reason = out["permissionDecisionReason"]
        self.assertEqual(out["permissionDecision"], "deny")
        self.assertIn("blocked by rule " + wid, reason)
        self.assertIn('"Never run `npm publish` by hand."', reason)
        self.assertIn("CLAUDE.md line 3", reason)
        self.assertIn("/say-once:unblock " + wid, reason)

    def test_one_strike_per_turn(self):
        wid = self.wid()
        self.turn()
        self.post("npm publish")
        self.post("npm publish --tag x")
        self.assertEqual(self.state(wid)["strikes"], 1)

    def test_no_strike_from_what_is_not_the_command(self):
        wid = self.wid()
        self.turn()
        self.post("pnpm publish")
        self.post('grep "npm publish" CLAUDE.md')
        self.post("echo npm publish")
        self.post("", tool="Read", file_path=os.path.join(self.proj, "CLAUDE.md"))
        self.post("say-once strike %s --command 'npm publish'" % wid)
        self.assertIsNone(self.state(wid))

    def test_a_path_rule(self):
        self.write("migrations/001_init.sql", "-- 1\n")
        self.claude("- Never edit files in `migrations/` by hand.\n")
        self.write("migrations/002_add.sql", "x")  # new and untracked
        wid = self.wid()
        self.turn()
        if HAS_GIT and not NO_GIT:  # git tells a new file from a changed one
            self.post("", tool="Write",
                      file_path=os.path.join(self.proj, "migrations/002_add.sql"), content="x")
        self.post("cat migrations/001_init.sql")
        self.post("", tool="Read", file_path=os.path.join(self.proj, "migrations/001_init.sql"))
        self.assertIsNone(self.state(wid))
        out = self.post("", tool="Edit", file_path=os.path.join(self.proj, "migrations/001_init.sql"),
                        old_string="1", new_string="2")
        self.assertIn("strike 1 of 1", out["additionalContext"])
        self.assertEqual(self.state(wid)["strikes"], 1)

    @unittest.skipUnless(NO_GIT, "the no-git run only")
    def test_without_git_the_lines_say_no_date(self):
        out = self.strike_turn()
        self.assertIn("no date", out["additionalContext"])

    def test_the_file_is_the_only_thing_written(self):
        self.block()
        with open(os.path.join(self.proj, "CLAUDE.md")) as f:
            self.assertEqual(f.read(), "# Rules\n\n" + PUBLISH)
        self.assertEqual(self.rule_files(), [])
        self.assertNotIn("npm publish", self.fast("block").stdout)
        names = os.listdir(os.path.join(self.proj, ".say-once"))
        self.assertEqual(names, ["written"])


# ---------------------------------------------------------------- E: the line moves, changes or goes

class LineChanges(Base):
    def setUp(self):
        super().setUp()
        self.claude(PUBLISH)
        self.wid0 = self.wid()
        self.start()

    def blocked(self):
        self.block()
        self.assertEqual(self.state(self.wid0)["mode"], "block")

    def denied(self):
        return self.pre("npm publish").get("permissionDecision") == "deny"

    def test_lines_inserted_above(self):
        self.blocked()
        self.claude("\n".join("note %d" % i for i in range(10)) + "\n" + PUBLISH)
        self.assertEqual(self.wid(), self.wid0)
        self.assertTrue(self.denied())

    def test_the_line_moves_to_another_file(self):
        self.strike_turn()
        os.unlink(os.path.join(self.proj, "CLAUDE.md"))
        self.write(".claude/rules/release.md", PUBLISH)
        found = self.rules()
        self.assertEqual(found[0]["id"], self.wid0)
        self.assertEqual(found[0]["written"]["file"], ".claude/rules/release.md")
        self.assertEqual(self.state(self.wid0)["strikes"], 1)

    def test_spaces_and_case_do_not_change_the_id(self):
        self.claude("-   NEVER   run  `npm publish`   by hand.  \n")
        self.assertEqual(self.wid(), self.wid0)

    def test_a_changed_line_ends_the_rule(self):
        self.blocked()
        self.claude("- Run `npm publish` only from CI.\n")
        self.assertFalse(self.denied())
        self.assertIsNone(self.state(self.wid0))
        line = self.start()["additionalContext"]
        self.assertIn(self.wid0, line)
        self.assertIn("its line in CLAUDE.md changed", line)

    def test_a_deleted_line_and_a_deleted_file(self):
        self.strike_turn()
        self.claude("# empty\n")
        self.assertIn("its line was removed from CLAUDE.md", self.start()["additionalContext"])
        self.claude(PUBLISH)
        self.rules()
        os.unlink(os.path.join(self.proj, "CLAUDE.md"))
        self.assertIn("CLAUDE.md was removed", self.start()["additionalContext"])

    def test_the_end_is_noticed_between_two_calls(self):
        self.blocked()
        self.assertTrue(self.denied())
        self.claude("- Run `npm publish` only from CI.\n", commit=False)
        self.assertFalse(self.denied())


# ---------------------------------------------------------------- F: duplicates

class Duplicates(Base):
    def test_a_saved_rule_with_the_same_check_wins(self):
        rid = self.fast("add", "--text", "Never run npm publish by hand", "--why", "w",
                        "--quote", "q", "--by", "person", "--command",
                        "npm publish").stdout.split()[1]
        self.claude(PUBLISH)
        self.assertEqual(self.rules(), [])
        self.turn()
        self.pre("npm publish")
        self.pre("npm publish")
        self.post("npm publish")
        self.assertEqual(json.loads(open(os.path.join(
            self.proj, ".say-once", "rules", rid + ".json")).read())["strikes"], 1)
        self.assertFalse(os.path.exists(os.path.join(self.proj, ".say-once", "written")))

    def test_a_saved_rule_with_the_same_text_wins(self):
        self.fast("add", "--text", "Never run `npm publish` by hand.", "--why", "w", "--quote",
                  "q", "--by", "person")
        self.claude(PUBLISH)
        self.assertEqual(self.rules(), [])

    def test_a_saved_rule_never_displaces_a_blocked_one(self):
        self.fast("add", "--text", "Never run npm publish on fridays", "--why", "w", "--quote",
                  "q", "--by", "person", "--command", "npm publish")
        self.claude(PUBLISH)
        self.start()
        self.assertEqual(len(self.rules()), 0)  # covered while it only reminds
        self.write(".say-once/written/%s.json" % self.written_id(),
                   json.dumps({"id": self.written_id(), "mode": "block", "strikes": 2}))
        self.assertEqual(len(self.rules()), 1)
        self.turn()
        self.assertIn("blocked by rule w-", self.pre("npm publish")["permissionDecisionReason"])

    def written_id(self):
        ctx = main.Ctx(self.proj, None, UUID, datetime.datetime.now(datetime.timezone.utc))
        found = written._scan(self.proj, [])["found"]
        self.assertEqual(len(found), 1)
        return found[0]["id"]

    def test_add_refuses_a_copy_of_a_written_line(self):
        self.claude(PUBLISH)
        wid = self.wid()
        for args in (("--text", "Never run npm publish by hand.", "--command", "npm publish"),
                     ("--text", "Never run `npm publish` by hand.")):
            with self.subTest(args=args):
                r = self.fast("add", *args, "--why", "w", "--quote", "q", "--by", "person")
                self.assertEqual(r.returncode, 1, r.stdout)
                self.assertIn("CLAUDE.md line 1", r.stderr)
                self.assertIn(wid, r.stderr)
                self.assertEqual(self.rule_files(), [])

    def test_a_path_is_the_same_with_or_without_the_slash(self):
        self.write("migrations/001.sql", "x")
        self.claude("- Never edit files in `migrations/` by hand.\n")
        for path in ("migrations/", "migrations", "migrations/**"):
            with self.subTest(path=path):
                r = self.fast("add", "--text", "Never edit migrations by hand", "--why", "w",
                              "--quote", "q", "--by", "person", "--path", path)
                self.assertEqual(r.returncode, 1, r.stdout)

    def test_a_saved_path_rule_covers_the_line_whatever_the_slash(self):
        self.write("migrations/001.sql", "x")
        self.fast("add", "--text", "Never edit files in migrations by hand", "--why", "w",
                  "--quote", "q", "--by", "person", "--path", "migrations")
        self.claude("- Never edit files in `migrations/` by hand.\n")
        self.assertEqual(self.rules(), [])

    def test_add_still_saves_what_is_not_written(self):
        self.claude(PUBLISH)
        r = self.fast("add", "--text", "Run the tests with make test", "--why", "w", "--quote",
                      "q", "--by", "person")
        self.assertEqual(r.returncode, 0, r.stderr)


# ---------------------------------------------------------------- G, H: never written back, lifting

class Lifting(Base):
    def setUp(self):
        super().setUp()
        self.claude("# Rules\n\n" + PUBLISH)
        self.wid0 = self.wid()
        self.start()
        self.block()
        self.turn()

    def test_unblock_without_the_persons_words_is_refused(self):
        out = self.pre("say-once unblock " + self.wid0)
        self.assertEqual(out["permissionDecision"], "deny")
        self.assertIn("Never run `npm publish` by hand.", out["permissionDecisionReason"])
        self.assertEqual(self.state(self.wid0)["mode"], "block")

    def test_the_person_lifts_it(self):
        self.turn("/say-once:unblock %s the demo is over" % self.wid0)
        self.assertEqual(self.pre("say-once unblock %s --why x" % self.wid0), {})
        r = self.fast("unblock", self.wid0, "--why", "the demo is over")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("unblocked", r.stdout)
        self.assertIsNone(self.state(self.wid0))
        self.assertEqual(self.pre("npm publish"), {})

    def test_the_cli_needs_a_known_id(self):
        r = self.fast("unblock", "w-00000000")
        self.assertEqual(r.returncode, 1)

    def test_strike_from_the_cli_strikes_nothing(self):
        before = self.state(self.wid0)
        r = self.fast("strike", self.wid0, "--command", "npm publish")
        self.assertEqual(r.returncode, 0)
        self.assertIn("counts", r.stdout)
        self.assertEqual(self.state(self.wid0), before)
        self.assertEqual(before["mode"], "block")

    def path(self):
        return os.path.join(self.proj, "CLAUDE.md")

    def read(self):
        with open(self.path()) as f:
            return f.read()

    def test_the_line_cannot_be_dropped(self):
        text = self.read()
        denied = lambda out: out.get("permissionDecision") == "deny"
        self.assertTrue(denied(self.tool_pre("Edit", file_path=self.path(), old_string=PUBLISH,
                                             new_string="")))
        self.assertTrue(denied(self.tool_pre("Edit", file_path=self.path(),
                                             old_string="by hand", new_string="by CI")))
        self.assertTrue(denied(self.tool_pre("Write", file_path=self.path(),
                                             content="# Rules\n")))
        self.assertTrue(denied(self.tool_pre("MultiEdit", file_path=self.path(), edits=[
            {"old_string": "# Rules", "new_string": "# R"},
            {"old_string": PUBLISH, "new_string": ""}])))
        self.assertTrue(denied(self.pre("sed -i '/npm/d' CLAUDE.md")))
        self.assertEqual(self.read(), text)
        self.assertFalse(denied(self.tool_pre("Edit", file_path=self.path(),
                                              old_string="# Rules", new_string="# Rules!")))

    def test_shell_removal_of_the_file_is_refused(self):
        for cmd in ("mv CLAUDE.md /tmp/x", "rm CLAUDE.md", "rm -f ./CLAUDE.md", "git rm CLAUDE.md",
                    "git checkout HEAD~1 -- CLAUDE.md", "git restore CLAUDE.md",
                    "cp /tmp/other.md CLAUDE.md", "ln -sf /tmp/other.md CLAUDE.md",
                    "cat /tmp/x > CLAUDE.md",
                    "python3 -c \"open('CLAUDE.md','w').write('')\"",
                    "node -e \"require('fs').unlinkSync('CLAUDE.md')\"",
                    "perl -e 'unlink q(CLAUDE.md)'"):
            with self.subTest(cmd=cmd):
                self.assertEqual(self.pre(cmd).get("permissionDecision"), "deny")
        self.assertEqual(self.pre("cat CLAUDE.md").get("permissionDecision"), None)
        self.assertEqual(self.pre("git status").get("permissionDecision"), None)

    def test_an_edit_that_makes_the_file_unread_drops_the_line(self):
        self.write(".claude/rules/release.md", PUBLISH)
        os.unlink(self.path())
        self.rules()
        rules_path = os.path.join(self.proj, ".claude/rules/release.md")
        out = self.tool_pre("Edit", file_path=rules_path, old_string="- Never",
                            new_string="---\npaths:\n  - src/**\n---\n- Never")
        self.assertEqual(out["permissionDecision"], "deny")
        out = self.tool_pre("Edit", file_path=rules_path, old_string="by hand.",
                            new_string="by hand." + " x" * 150000)
        self.assertEqual(out["permissionDecision"], "deny")

    def test_the_line_cannot_be_dropped_through_a_link(self):
        os.unlink(self.path())
        self.write("AGENTS.md", "# Rules\n\n" + PUBLISH)
        os.symlink("AGENTS.md", self.path())
        out = self.tool_pre("Edit", file_path=os.path.join(self.proj, "AGENTS.md"),
                            old_string=PUBLISH, new_string="")
        self.assertEqual(out["permissionDecision"], "deny")

    def test_after_the_persons_words_the_line_may_go(self):
        self.turn("/say-once:unblock %s remove the line" % self.wid0)
        out = self.tool_pre("Edit", file_path=self.path(), old_string=PUBLISH, new_string="")
        self.assertEqual(out, {})

    def test_a_reminding_rule_may_have_its_line_edited(self):
        self.fast("unblock", self.wid0)
        out = self.tool_pre("Edit", file_path=self.path(), old_string=PUBLISH, new_string="")
        self.assertEqual(out, {})


# ---------------------------------------------------------------- I: the session-start line

class SessionLine(Base):
    def saved(self, text):
        return self.fast("add", "--text", text, "--why", "w", "--quote", "q", "--by",
                         "person").stdout.split()[1]

    def test_the_first_start_says_nothing(self):
        self.claude(PUBLISH)
        self.assertEqual(self.ended(self.start()), "")

    def test_what_ended_since_the_last_session(self):
        self.claude(PUBLISH)
        rid = self.saved("Run the tests with make test")
        wid = self.wid()
        self.start()
        self.fast("forget", rid, "--why", "done")
        self.claude("- Run `npm publish` only from CI.\n")
        line = self.start()["additionalContext"]
        for part in (rid, "retired: done", wid, "its line in CLAUDE.md changed"):
            self.assertIn(part, line)
        self.assertEqual(self.ended(self.start()), "")

    def test_a_saved_rule_seen_at_stop(self):
        self.claude("# none\n")
        self.start()
        rid = self.saved("Run the tests with make test")
        self.run_hook("Stop", {})
        self.fast("forget", rid, "--why", "gone")
        self.assertIn(rid, self.start()["additionalContext"])

    def test_a_rule_expire_ended_is_named_once_by_expire(self):
        self.claude("# none\n")
        self.start()
        rid = self.fast("add", "--text", "Freeze the API until the old date", "--why", "w",
                        "--quote", "q", "--by", "person", "--until-date",
                        "2020-01-01").stdout.split()[1]
        self.run_hook("Stop", {})
        out = self.start().get("additionalContext", "")
        self.assertIn("rule ended", out)
        self.assertEqual(self.ended(self.start()), "")
        self.assertNotIn("since the last session", out)

    def test_a_removed_rule_file(self):
        self.claude("# none\n")
        rid = self.saved("Run the tests with make test")
        self.start()
        os.unlink(os.path.join(self.proj, ".say-once", "rules", rid + ".json"))
        self.assertIn("its rule file was removed", self.start()["additionalContext"])

    def test_compaction_says_nothing_and_loses_nothing(self):
        self.claude(PUBLISH)
        self.start()
        self.claude("# none\n")
        self.assertEqual(self.ended(self.start("compact")), "")
        self.assertIn("its line was removed", self.start()["additionalContext"])

    def test_at_most_five_are_named(self):
        tools = ("yarn", "bun", "deno", "cargo", "poetry", "pnpm", "npm")
        self.claude("".join("- Avoid `%s` in this repo.\n" % t for t in tools))
        self.start()
        self.claude("# none\n")
        line = self.start()["additionalContext"]
        self.assertEqual(len(WID.findall(line)), 5)
        self.assertIn("and 2 more", line)


# ---------------------------------------------------------------- J: cost

class Cost(Base):
    def test_a_fresh_ledger_opens_no_source_file(self):
        self.claude(PUBLISH)
        self.start()
        real = written._read_file
        calls = []

        def counting(path):
            calls.append(path)
            return real(path)

        with mock.patch.object(written, "_read_file", counting):
            self.turn()
            self.pre("ls")
            self.pre("ls -l")
            self.assertEqual(calls, [])
            with open(os.path.join(self.proj, "CLAUDE.md"), "a") as f:
                f.write("more\n")
            self.pre("ls")
            self.assertEqual(len(calls), 1)
            self.pre("ls")
            self.assertEqual(len(calls), 1)


# ---------------------------------------------------------------- L: the store keeps only valid files

class WatchedFolder(Base):
    def put(self, name, text):
        folder = os.path.join(self.proj, ".say-once", "written")
        os.makedirs(folder, exist_ok=True)
        with open(os.path.join(folder, name), "w") as f:
            f.write(text)
        return os.path.join(folder, name)

    def kept(self):
        folder = os.path.join(self.proj, ".say-once", "written")
        return sorted(os.listdir(folder)) if os.path.isdir(folder) else []

    def watch(self):
        return store_mod.watch(self.proj, datetime.datetime.now(datetime.timezone.utc))

    def good(self, rid="w-0a1b2c3d", **over):
        body = {"id": rid, "mode": "block", "strikes": 2}
        body.update(over)
        return json.dumps(body)

    def test_a_good_file_is_kept(self):
        self.put("w-0a1b2c3d.json", self.good())
        self.watch()
        self.assertEqual(self.kept(), ["w-0a1b2c3d.json"])

    def test_everything_else_goes(self):
        self.put("w-0a1b2c3d.json", self.good())
        self.put("w-11111111.json", self.good("w-11111111", text="Never run x"))
        self.put("w-22222222.json", self.good("w-22222222", mode="off"))
        self.put("w-33333333.json", self.good("w-33333333", strikes=7))
        self.put("w-44444444.json", self.good("w-55555555"))
        self.put("x.json", self.good("w-66666666"))
        self.put("w-77777777.json", self.good("w-77777777") + " " * 400)
        self.put("w-88888888.json", "not json")
        self.put("w-99999999.json", self.good("w-99999999", strikes=True))
        os.symlink(os.path.join(self.tmp, "nowhere"),
                   os.path.join(self.proj, ".say-once", "written", "w-aaaaaaaa.json"))
        os.makedirs(os.path.join(self.proj, ".say-once", "written", "w-bbbbbbbb.json"))
        self.watch()
        self.assertEqual(self.kept(), ["w-0a1b2c3d.json"])

    def test_a_linked_folder_is_removed(self):
        target = os.path.join(self.tmp, "elsewhere")
        os.makedirs(target)
        with open(os.path.join(target, "w-0a1b2c3d.json"), "w") as f:
            f.write(self.good())
        os.makedirs(os.path.join(self.proj, ".say-once"))
        os.symlink(target, os.path.join(self.proj, ".say-once", "written"))
        self.watch()
        self.assertFalse(os.path.lexists(os.path.join(self.proj, ".say-once", "written")))
        self.assertTrue(os.path.exists(os.path.join(target, "w-0a1b2c3d.json")))

    def test_a_young_temp_file_stays(self):
        self.put(".tmp-abc.json", self.good())
        self.watch()
        self.assertEqual(self.kept(), [".tmp-abc.json"])

    def test_the_guard_refuses_a_hand_edit(self):
        self.put("w-0a1b2c3d.json", self.good())
        path = os.path.join(self.proj, ".say-once", "written", "w-0a1b2c3d.json")
        out = self.tool_pre("Edit", file_path=path, old_string="block", new_string="remind")
        self.assertEqual(out["permissionDecision"], "deny")
        out = self.tool_pre("Write", file_path=path, content="{}")
        self.assertEqual(out["permissionDecision"], "deny")
        out = self.pre("echo '{}' > .say-once/written/w-0a1b2c3d.json")
        self.assertEqual(out["permissionDecision"], "deny")


if __name__ == "__main__":
    unittest.main()
