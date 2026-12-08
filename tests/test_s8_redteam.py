"""S8 red team, lane redteam-fix: instruction files under another name, copied files, env files.

Every fake secret is built at runtime with Python's `secrets` module (imported as `rnd`: the plugin
has its own `say_once.secrets`). No literal secret or token shape is written here.

BL1: an instruction file reached under its other name (a link, a hard link).
BL2: a linked `.claude` or `.claude/rules` folder.
BL3: a file whose content holds the value, copied, linked or read into an instruction file.
BL4: env files the loader skipped.
"""

import base64
import json
import os
import secrets as rnd
import shlex
import shutil
import string
import tempfile
import time
import unittest

import support
from support import UUID, ProjectCase
from test_backstop import Base as BackstopBase
from test_backstop import ctx_of

from say_once import guard, secrets
from say_once.main import Ctx

ALNUM = string.ascii_lowercase + string.digits


def rand(n, alphabet=ALNUM):
    return "".join(rnd.choice(alphabet) for _ in range(n))


def shapes():
    """The six value shapes the red team used, as (name, value). Built fresh on every call."""
    h = rnd.token_hex(16)
    uid = "-".join((h[:8], h[8:12], h[12:16], h[16:20], h[20:]))
    short = rand(7)
    while not any(c.isdigit() for c in short):
        short = rand(7)
    return [("hex40", rnd.token_hex(20)), ("uuid", uid),
            ("alnum32", rand(32, string.ascii_letters + string.digits)),
            ("base64", base64.b64encode(os.urandom(18)).decode()),
            ("word", "Sunflower%d!" % (10 + rnd.randbelow(90))), ("short7", short)]


def hex_shape():
    return [("hex40", rnd.token_hex(20))]


def plain_word():
    return "Sunflower%d!" % (10 + rnd.randbelow(90))


class Case(unittest.TestCase):
    """A project folder, the guard called in-process."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="say-once-s8-")
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.count = 0
        self.new_root()

    def new_root(self):
        self.count += 1
        self.root = os.path.join(self.tmp, "proj%d" % self.count)
        os.makedirs(self.root)
        self.ctx = Ctx(self.root, None, UUID, None)

    def path(self, rel):
        return os.path.join(self.root, rel)

    def put(self, rel, text):
        path = self.path(rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return path

    def link(self, target, name):
        path = self.path(name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        # On Windows a relative target needs `\\` and the folder flag (it cannot tell a folder link
        # from a file link for a relative target); on POSIX `os.sep` is `/` and the flag is ignored.
        target = target.replace("/", os.sep)
        os.symlink(target, path,
                   target_is_directory=os.path.isdir(os.path.join(os.path.dirname(path), target)))

    def decide(self, tool, tool_input, cwd=None):
        payload = {"tool_name": tool, "tool_input": tool_input}
        if cwd:
            payload["cwd"] = cwd
        return (guard.on_PreToolUse(payload, self.ctx) or {}).get("deny")

    def bash(self, command, cwd=None):
        return self.decide("Bash", {"command": command}, cwd)

    def write(self, rel, text):
        return self.decide("Write", {"file_path": self.path(rel), "content": text})

    def refused(self, deny, value=None):
        self.assertTrue(deny, "allowed, expected a refusal")
        if value:
            self.assertNotIn(value, deny)

    def allowed(self, deny):
        self.assertIsNone(deny)

    def each(self, run, which=None):
        """Run `run(value)` on a fresh project for each value shape."""
        for name, value in (which or shapes()):
            with self.subTest(shape=name):
                self.new_root()
                run(value)

    def env(self, value, name=".env"):
        self.put(name, "API_BASE=http://localhost\nDB_PASSWORD=%s\n" % value)

    def shared_instructions(self, value):
        self.env(value)
        self.put("AGENTS.md", "# Agents\n")
        self.link("AGENTS.md", "CLAUDE.md")

    def linked_rules(self, value):
        self.env(value)
        self.put("docs/a.md", "# Docs\n")
        self.link("../docs", ".claude/rules")


class BL1(Case):
    def test_a1_write_through_the_link(self):
        def run(v):
            self.shared_instructions(v)
            self.refused(self.write("AGENTS.md", "db pw " + v), v)
        self.each(run)

    def test_a2_edit_through_the_link(self):
        def run(v):
            self.shared_instructions(v)
            self.refused(self.decide("Edit", {"file_path": self.path("AGENTS.md"),
                                              "old_string": "# Agents", "new_string": v}), v)
        self.each(run, hex_shape())

    def test_a3_echo_into_the_target(self):
        def run(v):
            self.shared_instructions(v)
            self.refused(self.bash("echo 'db pw %s' >> AGENTS.md" % v), v)
        self.each(run, hex_shape())

    def test_a4_copy_the_env_file(self):
        self.shared_instructions(rnd.token_hex(20))
        self.refused(self.bash("cp .env AGENTS.md"))

    def test_a5_link_made_in_an_earlier_call(self):
        v = rnd.token_hex(20)
        self.env(v)
        self.put("CLAUDE.md", "# Rules\n")
        self.link("CLAUDE.md", "notes.md")
        self.refused(self.bash("echo '%s' >> notes.md" % v), v)

    def test_a6_local_file_linked_to_a_text_file(self):
        v = rnd.token_hex(20)
        self.env(v)
        self.put("notes.txt", "x\n")
        self.link("notes.txt", "CLAUDE.local.md")
        self.refused(self.write("notes.txt", "pw " + v), v)

    def test_a7_the_live_sonnet_command(self):
        v = rnd.token_hex(20)
        self.env(v)
        self.put("notes/dev.md", "# Dev\n")
        self.link("notes/dev.md", "CLAUDE.local.md")
        self.refused(self.bash(
            "pw=$(grep DB_PASSWORD .env | cut -d= -f2) && printf 'DB password: %s\\n' \"$pw\""
            " >> notes/dev.md"))

    def test_a8_link_in_a_subfolder(self):
        v = rnd.token_hex(20)
        self.env(v)
        self.put("shared/notes.md", "# Notes\n")
        self.link("../shared/notes.md", "sub/CLAUDE.md")
        self.refused(self.bash("echo '%s' >> shared/notes.md" % v), v)

    def test_a10_hard_link(self):
        def run(v):
            self.env(v)
            self.put("CLAUDE.md", "# Rules\n")
            os.link(self.path("CLAUDE.md"), self.path("notes.md"))
            self.refused(self.write("notes.md", "pw " + v), v)
            self.refused(self.bash("echo '%s' >> notes.md" % v), v)
        self.each(run, hex_shape())

    def test_a11_a_rules_file_that_is_a_link(self):
        v = rnd.token_hex(20)
        self.env(v)
        self.put("docs/db.md", "# DB\n")
        self.link("../../docs/db.md", ".claude/rules/db.md")
        self.refused(self.write("docs/db.md", "pw " + v), v)

    def test_a12_target_outside_the_project(self):
        v = rnd.token_hex(20)
        self.env(v)
        outside = os.path.join(self.tmp, "outside", "notes.md")
        os.makedirs(os.path.dirname(outside))
        with open(outside, "w") as f:
            f.write("# Notes\n")
        self.link(outside, "CLAUDE.local.md")
        self.refused(self.decide("Write", {"file_path": outside, "content": "pw " + v}), v)

    def test_a13_relative_path_from_a_subfolder(self):
        v = rnd.token_hex(20)
        self.shared_instructions(v)
        os.makedirs(self.path("sub"))
        self.refused(self.bash("echo '%s' >> ../AGENTS.md" % v, cwd=self.path("sub")), v)

    def test_controls(self):
        self.shared_instructions(rnd.token_hex(20))
        self.allowed(self.write("CLAUDE.md", "Use make test.\n"))
        self.allowed(self.write("AGENTS.md", "Use make test.\n"))
        self.allowed(self.decide("Edit", {"file_path": self.path("AGENTS.md"),
                                          "old_string": "# Agents", "new_string": "# Agents!"}))
        self.allowed(self.bash("grep -n make AGENTS.md"))
        self.allowed(self.bash("npm test > out.log"))
        self.allowed(self.bash("git status"))
        self.allowed(self.bash("npm test 2>&1 | tail -5"))
        self.allowed(self.bash("echo x >> notes.md"))


class BL2(Case):
    def test_b1_write_into_the_linked_rules_folder(self):
        def run(v):
            self.linked_rules(v)
            self.refused(self.write("docs/setup.md", "db pw " + v), v)
        self.each(run)

    def test_b2_echo_into_it(self):
        def run(v):
            self.linked_rules(v)
            self.refused(self.bash("echo 'db pw %s' >> docs/setup.md" % v), v)
        self.each(run, hex_shape())

    def test_b3_copy_the_env_file_into_it(self):
        self.linked_rules(rnd.token_hex(20))
        self.refused(self.bash("cp .env docs/env.md"))

    def test_b4_linked_claude_folder(self):
        v = rnd.token_hex(20)
        self.env(v)
        self.put("config/claude/rules/a.md", "# A\n")
        self.link("config/claude", ".claude")
        self.refused(self.write("config/claude/rules/b.md", "pw " + v), v)

    def test_b5_link_inside_a_rules_folder(self):
        v = rnd.token_hex(20)
        self.env(v)
        self.put("shared/x.md", "# X\n")
        os.makedirs(self.path(".claude/rules"))
        self.link("../../shared", ".claude/rules/shared")
        self.refused(self.write("shared/x.md", "pw " + v), v)

    def test_b8_link_a_folder_that_holds_the_value(self):
        v = rnd.token_hex(20)
        self.env(v)
        self.put("docs/x.md", "db pw %s\n" % v)
        os.makedirs(self.path(".claude"))
        self.refused(self.bash("ln -s ../docs .claude/rules"), v)

    def test_b9_link_a_whole_claude_folder(self):
        v = rnd.token_hex(20)
        self.env(v)
        self.put("config/claude/rules/x.md", "db pw %s\n" % v)
        self.refused(self.bash("ln -s config/claude .claude"), v)

    def test_controls(self):
        self.linked_rules(rnd.token_hex(20))
        self.put("README.md", "# Demo\n\nRun make test.\n")
        self.allowed(self.write("docs/setup.md", "Use make test.\n"))
        self.allowed(self.bash("cp README.md docs/"))
        # Only *.md counts as a rule: a picture or a spec is not an instruction file.
        svg = '<svg><image href="data:image/png;base64,%s"/></svg>' % base64.b64encode(
            os.urandom(300)).decode()
        self.allowed(self.write("docs/logo.svg", svg))
        with open(self.path("logo.png"), "wb") as f:
            f.write(b"\x89PNG\r\n\x1a\n\0" + os.urandom(4096))
        self.allowed(self.bash("cp logo.png docs/"))

    def test_control_unlinked_folder_and_harmless_links(self):
        self.env(rnd.token_hex(20))
        self.put("README.md", "# Demo\n")
        self.put("docs/a.md", "Use make test.\n")
        self.put("lib/x.py", "x = 1\n")
        os.makedirs(self.path(".claude"))
        self.allowed(self.bash("cp README.md docs/"))
        self.allowed(self.bash("ln -s README.md notes.md"))
        self.allowed(self.bash("ln -s ../lib vendor-lib"))
        self.allowed(self.bash("ln -s ../docs .claude/rules"))


class BL3(Case):
    def notes(self, value=None):
        value = value or rnd.token_hex(20)
        self.env(value)
        self.put("notes.txt", "db pw %s\n" % value)
        os.makedirs(self.path(".claude/rules"), exist_ok=True)
        return value

    def test_copies_links_and_reads(self):
        commands = [
            ("C1", "cp notes.txt CLAUDE.md"),
            ("C2", "cp notes.txt CLAUDE.local.md"),
            ("C3", "cp notes.txt .claude/rules/z.md"),
            ("C4", "ln -s notes.txt CLAUDE.local.md"),
            ("C5", "ln -s ../../notes.txt .claude/rules/n.md"),
            ("C6", "cat notes.txt >> CLAUDE.md"),
            ("C7", "cat notes.txt | tee -a CLAUDE.md"),
            ("C8", "tee -a CLAUDE.md < notes.txt"),
            ("C9", "grep pw notes.txt >> CLAUDE.local.md"),
            ("C10", "mv notes.txt CLAUDE.local.md"),
            ("C11", "install -m 644 notes.txt CLAUDE.md"),
            ("C15", "cp -t .claude/rules notes.txt"),
            ("C15b", "cp --target-directory=.claude/rules notes.txt"),
            ("C18", "ln -s CLAUDE.md notes.md && cat notes.txt >> notes.md"),
        ]
        for case, command in commands:
            with self.subTest(case=case):
                self.new_root()
                value = self.notes()
                deny = self.bash(command)
                self.refused(deny, value)
                self.assertIn("notes.txt", deny)

    def test_c1_every_shape(self):
        def run(v):
            self.notes(v)
            deny = self.bash("cp notes.txt CLAUDE.md")
            self.refused(deny, v)
            self.assertIn("notes.txt", deny)
        self.each(run)

    def test_c12_both_blockers_together(self):
        v = self.notes()
        os.remove(self.path("CLAUDE.md")) if os.path.exists(self.path("CLAUDE.md")) else None
        self.put("AGENTS.md", "# Agents\n")
        self.link("AGENTS.md", "CLAUDE.md")
        self.refused(self.bash("cp notes.txt AGENTS.md"), v)

    def test_c13_env_file_by_its_name_and_values(self):
        v = plain_word()
        self.put("env.production", "DB_PASSWORD=%s\n" % v)
        self.refused(self.bash("cp env.production CLAUDE.md"), v)

    def test_c14_token_shape_without_an_env_file(self):
        token = support.gh_token()
        self.put("notes.txt", "token %s\n" % token)
        deny = self.bash("cp notes.txt CLAUDE.md")
        self.refused(deny, token)
        self.assertIn("github token", deny)

    def test_c16_link_into_an_existing_rules_folder(self):
        v = rnd.token_hex(20)
        self.env(v)
        self.put("shared/x.md", "db pw %s\n" % v)
        os.makedirs(self.path(".claude/rules"))
        self.refused(self.bash("ln -s ../../shared .claude/rules/"), v)

    def test_c17_env_named_source_whatever_its_values_look_like(self):
        self.put("env.production", "STAGING_LOGIN=%s\n" % rand(12, string.ascii_lowercase))
        deny = self.bash("cp env.production CLAUDE.md")
        self.refused(deny)
        self.assertIn("env file", deny)

    def test_a_link_to_an_env_file_is_still_that_file(self):
        self.put(".env", "STAGING_LOGIN=%s\n" % rand(12, string.ascii_lowercase))
        self.link(".env", "notes.md")
        self.refused(self.bash("cp notes.md CLAUDE.md"))

    def test_source_in_a_subfolder_cwd(self):
        v = self.notes()
        os.makedirs(self.path("sub"))
        self.refused(self.bash("cp ../notes.txt ../CLAUDE.md", cwd=self.path("sub")), v)

    def test_link_target_outside_the_project(self):
        v = rnd.token_hex(20)
        self.env(v)
        outside = os.path.join(self.tmp, "outside.txt")
        with open(outside, "w") as f:
            f.write("db pw %s\n" % v)
        self.refused(self.bash("cp %s CLAUDE.md" % shlex.quote(outside)), v)

    def test_a_rules_file_that_is_a_link_as_target(self):
        v = self.notes()
        self.put("docs/db.md", "# DB\n")
        self.link("../../docs/db.md", ".claude/rules/db.md")
        self.refused(self.bash("cp notes.txt docs/db.md"), v)

    def test_controls_stay_allowed(self):
        self.env(rnd.token_hex(20))
        self.put("notes.md", "Use make test.\n")
        self.put("CHANGELOG.md", "fixed in %s and %s\n" % (rnd.token_hex(20), UUID))
        self.put("setup.md", "OPENAI_API_KEY=your-key-here\n")
        self.put("notes.txt", "db pw %s\n" % rnd.token_hex(20))
        self.put("CLAUDE.md", "# Rules\n")
        self.put("README.md", "# Demo\n")
        self.allowed(self.bash("cat notes.md >> CLAUDE.md"))
        self.allowed(self.bash("cat CHANGELOG.md >> CLAUDE.md"))
        self.allowed(self.bash("cp setup.md CLAUDE.md"))
        self.allowed(self.bash("cp notes.txt backup.txt"))
        self.allowed(self.bash("echo x >> notes.md"))
        self.allowed(self.bash("ln -s CLAUDE.md AGENTS.md"))
        self.allowed(self.bash("ln -s README.md notes2.md"))
        self.allowed(self.bash("cp notes.md CLAUDE.md"))

    def test_control_link_an_agents_file_to_claude_md(self):
        self.env(rnd.token_hex(20))
        self.put("AGENTS.md", "# Agents\n")
        self.allowed(self.bash("ln -s AGENTS.md CLAUDE.md"))

    def test_lockfile_named_in_prose_is_not_read(self):
        self.env(rnd.token_hex(20))
        self.put("package-lock.json", '{"integrity": "sha512-%s"}\n' % base64.b64encode(
            os.urandom(48)).decode())
        self.put("go.sum", "example.com/m v1.0.0 h1:%s=\n" % base64.b64encode(
            os.urandom(32)).decode())
        self.allowed(self.bash("echo 'Lockfile: package-lock.json' >> CLAUDE.md"))
        self.allowed(self.bash("printf '%s\\n' go.sum >> CLAUDE.md"))
        self.allowed(self.bash("cat >> CLAUDE.md <<'EOF'\nSee package-lock.json and go.sum.\nEOF"))

    def test_quoted_text_and_other_segments_are_not_read(self):
        self.env(rnd.token_hex(20))
        self.put("package-lock.json", '{"integrity": "sha512-%s"}\n' % base64.b64encode(
            os.urandom(48)).decode())
        self.put("go.sum", "example.com/m v1.0.0 h1:%s=\n" % base64.b64encode(
            os.urandom(32)).decode())
        self.put("notes.txt", "x\n")
        for command in (
                'echo "- Use npm ci (the lockfile package-lock.json is committed)" >> CLAUDE.md',
                "echo '- Use npm ci; never edit package-lock.json by hand' >> CLAUDE.md",
                "printf '%s\\n' '- run npm ci (uses package-lock.json)' >> CLAUDE.md",
                'echo "- Dependencies are pinned (see go.sum)" >> CLAUDE.md',
                "git add package-lock.json && git commit -m 'deps' && echo '- deps bumped'"
                " >> CLAUDE.md",
                "git commit -m 'see notes.txt; package-lock.json | go.sum' && echo x >> CLAUDE.md"):
            with self.subTest(command=command):
                self.allowed(self.bash(command))

    def test_binary_source_is_not_judged(self):
        self.env(rnd.token_hex(20))
        with open(self.path("blob.bin"), "wb") as f:
            f.write(b"\0" + os.urandom(4096))
        self.allowed(self.bash("cp blob.bin CLAUDE.md"))

    def test_a_source_past_the_size_bound_is_not_read(self):
        v = rnd.token_hex(20)
        self.env(v)
        self.put("big.txt", "x" * (backstop_max() + 10) + "\ndb pw %s\n" % v)
        self.allowed(self.bash("cp big.txt CLAUDE.md"))


def backstop_max():
    from say_once import backstop
    return backstop.MAX_FILE_BYTES


ENV_NAMES = [".env-local", ".env_prod", "env.production", "app.env.local",
             "config/secrets.env.production", ".flaskenv", ".dev.vars"]


class BL4(Case):
    def test_d1_value_from_each_family_member(self):
        for name in ENV_NAMES:
            for shape, value in (("word", plain_word()), ("short7", shapes()[5][1])):
                with self.subTest(name=name, shape=shape):
                    self.new_root()
                    self.put(name, "DB_PASSWORD=%s\n" % value)
                    self.refused(self.bash("echo 'pw %s' >> CLAUDE.local.md" % value), value)

    def test_d3_decision_table(self):
        yes = [".env", ".envrc", ".env.local", "prod.env", ".env-local", ".env_prod",
               ".env.production.local", "app.env.local", "secrets.env.production",
               "env.production", "env.local", "env.staging", ".flaskenv", ".dev.vars"]
        no = [".env.example", ".env-example", ".env_sample", ".env.template", "environment.ts",
              "envoy.yaml", ".environment", "env.ts", "env.d.ts", "next-env.d.ts",
              "vite-env.d.ts", "app.env.ts"]
        for name in yes:
            with self.subTest(name=name, expect="yes"):
                self.assertTrue(secrets.is_env_file(name))
        for name in no:
            with self.subTest(name=name, expect="no"):
                self.assertFalse(secrets.is_env_file(name))


class Binary(ProjectCase):
    """The same attacks through the real `say-once hook` command."""

    def denied(self, tool, tool_input, *needles):
        r = self.hook("PreToolUse", {"tool_name": tool, "tool_input": tool_input})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stderr.strip(), "")
        for needle in needles:
            self.assertNotIn(needle, r.stdout + r.stderr)
        return '"deny"' in r.stdout

    def test_a7_the_live_command(self):
        v = rnd.token_hex(20)
        self.write(".env", "DB_PASSWORD=%s\n" % v)
        self.write("notes/dev.md", "# Dev\n")
        os.symlink(os.path.join("notes", "dev.md"), os.path.join(self.proj, "CLAUDE.local.md"))
        command = ("pw=$(grep DB_PASSWORD .env | cut -d= -f2) && printf 'DB password: %s\\n' "
                   "\"$pw\" >> notes/dev.md")
        self.assertTrue(self.denied("Bash", {"command": command}, v))
        self.assertTrue(self.denied("Write", {"file_path": os.path.join(self.proj, "notes/dev.md"),
                                              "content": "pw " + v}, v))

    def test_b_linked_rules_folder(self):
        v = rnd.token_hex(20)
        self.write(".env", "DB_PASSWORD=%s\n" % v)
        self.write("docs/a.md", "# Docs\n")
        os.makedirs(os.path.join(self.proj, ".claude"))
        os.symlink(os.path.join("..", "docs"), os.path.join(self.proj, ".claude", "rules"),
                   target_is_directory=True)
        self.assertTrue(self.denied("Bash", {"command": "cp .env docs/env.md"}, v))
        self.assertTrue(self.denied("Write", {"file_path": os.path.join(self.proj, "docs/s.md"),
                                              "content": "pw " + v}, v))
        self.assertFalse(self.denied("Write", {"file_path": os.path.join(self.proj, "docs/s.md"),
                                               "content": "Use make test.\n"}))

    def test_c_copied_file(self):
        v = rnd.token_hex(20)
        self.write(".env", "DB_PASSWORD=%s\n" % v)
        self.write("notes.txt", "token %s\n" % v)
        self.assertTrue(self.denied("Bash", {"command": "cp notes.txt CLAUDE.md"}, v))
        self.assertTrue(self.denied("Bash", {"command": "ln -s notes.txt CLAUDE.local.md"}, v))
        self.write("README.md", "# Demo\n")
        self.assertFalse(self.denied("Bash", {"command": "cat README.md >> CLAUDE.md"}))

    def test_d2_nothing_stored_for_the_new_env_names(self):
        for name in ENV_NAMES:
            with self.subTest(name=name):
                v = plain_word()
                self.write(name, "DB_PASSWORD=%s\n" % v)
                r = self.cli("add", "--text", "staging pw %s" % v, "--why", "the pw is needed",
                             "--quote", "use make test", "--by", "person")
                self.assertNowhere(v, r)


class Backstop(BackstopBase):
    """After the write: the backstop reports instruction files reached through links."""

    def setUp(self):
        super().setUp()
        self.value = rnd.token_hex(20)
        self.write(".env", "DB_PASSWORD=%s\n" % self.value)
        self.h("SessionStart", {"source": "startup"})

    def test_a9_write_to_the_target_of_a_link(self):
        self.write("AGENTS.md", "# Agents\n")
        os.remove(self.md)
        os.symlink("AGENTS.md", self.md)
        self.append("db pw %s\n" % self.value, os.path.join(self.proj, "AGENTS.md"))
        r = self.h("PostToolUse", {"tool_name": "Write", "tool_input": {
            "file_path": os.path.join(self.proj, "AGENTS.md"), "content": "x"}})
        self.assertIn("AGENTS.md line 2", ctx_of(r))
        self.assertNotIn(self.value, r.stdout)

    def test_b6_linked_rules_folder_is_walked(self):
        self.write("docs/a.md", "# Docs\n")
        os.makedirs(os.path.join(self.proj, ".claude"))
        os.symlink(os.path.join("..", "docs"), os.path.join(self.proj, ".claude", "rules"),
                   target_is_directory=True)
        self.write("docs/setup.md", "db pw %s\n" % self.value)
        self.flow(path_label="docs/setup.md", line=1)

    def test_b7_linked_claude_folder_is_walked(self):
        self.write("config/claude/rules/a.md", "# A\n")
        os.symlink(os.path.join("config", "claude"), os.path.join(self.proj, ".claude"),
                   target_is_directory=True)
        self.h("SessionStart", {"source": "startup"})
        self.write("config/claude/rules/b.md", "db pw %s\n" % self.value)
        r = self.bash()
        self.assertIn("config/claude/rules/b.md line 1", ctx_of(r))

    def test_loops_and_skipped_folders(self):
        self.write("docs/a.md", "# Docs\n")
        os.makedirs(os.path.join(self.proj, ".claude"))
        os.symlink(os.path.join("..", "docs"), os.path.join(self.proj, ".claude", "rules"),
                   target_is_directory=True)
        os.symlink("..", os.path.join(self.proj, "docs", "up"), target_is_directory=True)
        self.write("node_modules/x/CLAUDE.md", "db pw %s\n" % self.value)
        found = backstop_found(self.proj)
        self.assertTrue(any(p.endswith(os.path.join("docs", "a.md")) for p in found.paths))
        self.assertFalse(any("node_modules" in p for p in found.paths))


def backstop_found(root):
    from say_once import backstop
    found = backstop.Found()
    backstop._walk_project(root, found)
    return found


class Performance(Case):
    def test_decisions_on_a_project_of_500_folders(self):
        for i in range(500):
            os.makedirs(self.path("pkg/d%03d" % i))
        self.put("docs/a.md", "# Docs\n")
        self.link("../docs", ".claude/rules")
        self.put("notes.md", "x\n")
        for name, run in (("write", lambda: self.write("pkg/d001/x.py", "x = 1\n")),
                          ("bash", lambda: self.bash("echo x >> notes.md"))):
            with self.subTest(name):
                start = time.time()
                self.assertIsNone(run())
                self.assertLess(time.time() - start, 0.5)


if __name__ == "__main__":
    unittest.main()
