"""S7 lane hardening-1: one class per item. Each test failed before its fix."""

import os
import shutil
import tempfile
import unittest

import support
from support import UUID, ProjectCase

from say_once import guard, secrets
from say_once.main import Ctx


class GuardCase(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="say-once-h1-")
        self.ctx = Ctx(self.root, None, UUID, None)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def bash(self, command):
        ans = guard.on_PreToolUse({"tool_name": "Bash", "tool_input": {"command": command}},
                                  self.ctx)
        return (ans or {}).get("deny")


class H1InterpreterWrites(GuardCase):
    def test_denied(self):
        for cmd in (
                "/usr/bin/python3 -c \"import os;open('CLAUDE.md','a').write(os.environ['DB_PASS'])\"",
                "x=`python3 -c \"open('CLAUDE.md','a').write(open('.env').read())\"`",
                "/usr/local/bin/node -e \"require('fs').appendFileSync('CLAUDE.md', process.env.X)\"",
                "python3 - <<'EOF'\nopen('CLAUDE.md','a').write(open('.env').read())\nEOF",
                "python3 <<EOF\nopen('CLAUDE.md','a').write(open('.env').read())\nEOF",
                "echo \"open('CLAUDE.md','a').write(open('.env').read())\" | python3",
                "echo \"open('CLAUDE.md','a').write(open('.env').read())\" | python3 -",
                "echo \"fs.appendFileSync('CLAUDE.md', process.env.X)\" | /usr/bin/node",
                "node <<< \"fs.appendFileSync('CLAUDE.md', process.env.X)\"",
                "node - <<'EOF'\nfs.appendFileSync('CLAUDE.md', process.env.X)\nEOF"):
            with self.subTest(cmd=cmd):
                self.assertTrue(self.bash(cmd))

    def test_controls_allowed(self):
        for cmd in ("/usr/bin/python3 -c \"print(1)\"",
                    "python3 - <<EOF\nprint(len(open('CLAUDE.md').read()))\nEOF",
                    "python3 -m json.tool < CLAUDE.md",
                    "cat CLAUDE.md | python3 x.py -",
                    "pythonista -c \"open('CLAUDE.md').read(); os.environ\"",
                    "mybash -c \"cat CLAUDE.md; env\""):
            with self.subTest(cmd=cmd):
                self.assertIsNone(self.bash(cmd))


class H3PasswordEndingInDigits(unittest.TestCase):
    PW = "Xk9#mQ2v!Lp7$Rt4#Wn8zB3@2024"

    def test_password_is_redacted(self):
        for text in ("log in with password %s" % self.PW, "the value is %s here" % self.PW,
                     self.PW):
            with self.subTest(text=text):
                clean, hits = secrets.scrub(text, ())
                self.assertNotIn("Xk9#mQ2v", clean)
                self.assertTrue(hits)

    def test_versions_are_not_touched(self):
        for text in ("react@18.2.0", "pnpm@9.1.0", "@scope/pkg@^2.0.0-beta.1", "node@>=18",
                     "python@3.11.6", "npm:react@^18.2.0", "pkg@npm:other@^1.2.3",
                     "${PKG}@^1.2.3", "name+tag@^1.2.3", "node:20-alpine@^1.0",
                     "@types/node@^20.11.0", "@babel/core@^7.24.0"):
            with self.subTest(text=text):
                self.assertEqual(secrets.scrub("install " + text + " first", ())[0],
                                 "install " + text + " first")


class H4EnvKeyNames(ProjectCase):
    VALUES = {"DBPW": "sunflower", "WIFI_PSK": "sunflower2", "JWT": "sunflowers",
              "PSK": "marigold"}

    def setUp(self):
        super().setUp()
        secrets._ENV_CACHE.clear()
        self.addCleanup(secrets._ENV_CACHE.clear)
        self.write(".env", "".join("%s=%s\n" % kv for kv in self.VALUES.items())
                   + "JWT_ALGORITHM=HS256\nJWT_ISSUER=acme\n")

    def test_env_values_are_loaded(self):
        held = secrets.load_env_values(self.proj)
        for value in self.VALUES.values():
            self.assertIn(value, held)
        self.assertNotIn("acme", held)
        for key in ("JWT_ALGORITHM", "JWT_ISSUER", "JWKS_URL"):
            self.assertFalse(secrets._env_key_is_secret(key), key)

    def test_add_stores_secret_mark(self):
        for value in self.VALUES.values():
            with self.subTest(value=value):
                r = self.cli("add", "--text", "log in with " + value + " on staging",
                             "--quote", "q", "--by", "person")
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertNowhere(value, r)
        self.assertIn("[secret]", self.stored_text())

    def test_prose_names_are_not_changed(self):
        for text in ("sign with JWT: HS256", "PSK: WPA2", "Set JWT=RS256 in staging"):
            with self.subTest(text=text):
                self.assertEqual(secrets.scrub(text, ())[0], text)


class H5FlagValues(GuardCase):
    def test_values_are_redacted(self):
        for text, needle in (("run it with --password Zq7hunterXy", "Zq7hunterXy"),
                             ("mysql -u root -pZq7hunterXy db", "Zq7hunterXy"),
                             ("Connect with `mysql -uroot -pZq7hunterXy db` first", "Zq7hunterXy"),
                             ("then mysqldump -h db -pZq7hunterXy app", "Zq7hunterXy"),
                             ("--token 'Zq7 hunter Xy'", "hunter"),
                             ("call it with -token Zq7hunterXy", "Zq7hunterXy")):
            with self.subTest(text=text):
                clean, hits = secrets.scrub(text, ())
                self.assertNotIn(needle, clean)
                self.assertIn("secret in a flag", hits)

    def test_other_text_is_unchanged(self):
        for text in ("--password $DB_PASS", "--password <your password>",
                     "pass the `--token` flag", "mysql -u root -p db", "mysql -h db -P3306 -p",
                     "--token TOKEN", "--token YOUR_TOKEN", "--password PASSWORD", "--pass 3",
                     "--token Bearer", "ng build --secret Development",
                     "openssl enc -pass env:ENC_PASS", "az login --password @secrets.txt",
                     "tool --password /run/secrets/pw", "tool --password ~/pw.txt",
                     "tool --password (see the vault)", "tool --token\nZq7hunterXy"):
            with self.subTest(text=text):
                hits = secrets.scrub(text, ())[1]
                self.assertNotIn("secret in a flag", hits)

    def test_plugin_words_survive(self):
        text = "Never call deploy with --token (why: CI injects it; see the runbook)"
        self.assertNotIn("secret in a flag", secrets.scrub(text, ())[1])
        self.assertEqual(secrets.scrub(text, (), use_prose=False)[0], text)

    def test_guard_denies_edit_of_claude_md(self):
        ans = guard.on_PreToolUse(
            {"tool_name": "Edit", "tool_input": {
                "file_path": os.path.join(self.root, "CLAUDE.md"), "old_string": "a",
                "new_string": "Connect with mysql -uroot -pZq7hunterXy db"}}, self.ctx)
        self.assertIn("secret in a flag", (ans or {}).get("deny", ""))


if __name__ == "__main__":
    unittest.main()
