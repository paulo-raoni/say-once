"""S7 red team, lane secrets-instr: each attack reproduced, and refused or scrubbed now.

Every fake secret is built at runtime with Python's `secrets` module; no literal token is written.
Blockers: A1, B2, B5 (one-liners, symlinks), B7, B8, C1, and the smaller points of the critique.
"""

import base64
import os
import secrets as rnd
import string
import tempfile
import unittest

import support
from support import UUID

from say_once import guard, secrets
from say_once.main import Ctx

ALNUM = string.ascii_lowercase + string.digits


def rand(n, alphabet=ALNUM):
    return "".join(rnd.choice(alphabet) for _ in range(n))


def hex40():
    return rnd.token_hex(20)


def strong_password():
    """23 letters and digits with '!', '#' and '$' between runs (the red team's B8 shape)."""
    while True:
        runs = [rand(4, string.ascii_letters + string.digits) for _ in range(5)]
        pw = runs[0] + "!" + runs[1] + "#" + runs[2] + "$" + runs[3] + "!" + runs[4]
        if (any(c.isdigit() for c in pw) and any(c.isupper() for c in pw)
                and any(c.islower() for c in pw)):
            return pw


class Project(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="say-once-rt-")
        self.ctx = Ctx(self.root, None, UUID, None)
        self.addCleanup(support.shutil.rmtree, self.root, True)

    def put(self, rel, text):
        path = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return path

    def pre(self, tool, tool_input):
        ans = guard.on_PreToolUse({"tool_name": tool, "tool_input": tool_input}, self.ctx)
        return (ans or {}).get("deny")

    def bash(self, command):
        return self.pre("Bash", {"command": command})


class A1HexEnvValue(Project):
    def test_hex_value_into_instruction_files_through_bash(self):
        value = hex40()
        self.put(".env", "SESSION_SECRET=" + value + "\n")
        for cmd in ("echo 'dev session value %s' >> CLAUDE.local.md",
                    "echo 'dev session value %s' >> CLAUDE.md",
                    "sed -i 's/X/%s/' CLAUDE.md",
                    "echo %s | tee -a sub/CLAUDE.md",
                    "echo %s >> .claude/rules/x.md"):
            with self.subTest(cmd=cmd.split(" %s")[0]):
                self.assertIn("secret", self.bash(cmd % value) or "")

    def test_uuid_value_is_caught(self):
        value = str(rnd.token_hex(16))
        value = "%s-%s-%s-%s-%s" % (value[:8], value[8:12], value[12:16], value[16:20], value[20:])
        self.put(".env", "HEROKU_API_KEY=" + value + "\n")
        self.assertIn("secret", self.bash("echo %s >> CLAUDE.md" % value) or "")

    def test_ordinary_ids_are_still_let_through(self):
        self.put(".env", "SESSION_SECRET=" + hex40() + "\n")
        self.assertIsNone(self.bash("echo 'fixed in commit %s' >> CLAUDE.md" % rnd.token_hex(20)))


class B2EnvGlobs(Project):
    def test_glob_and_brace_forms_of_env(self):
        for ref in (".[e]nv", ".{e,}nv", ".e?v", "*.env", ".e[n]v", ".en?", ".{env,x}"):
            with self.subTest(ref=ref):
                self.assertIn("env file", self.bash("cat %s >> CLAUDE.md" % ref) or "")

    def test_plain_command_is_not_flagged(self):
        self.assertIsNone(self.bash("echo 'use make test' >> CLAUDE.md"))


class B5OneLiners(Project):
    def test_one_liners_naming_the_store_are_refused(self):
        for cmd in (
                "python3 -c \"import pathlib; pathlib.Path('.say-once/notes.txt').write_text('x')\"",
                "python3 -c \"x = 1; open('.say-once/n.txt', 'w').write('a;b')\"",
                "python -c 'open(\".say-once/rules/a.json\", \"w\")'",
                "node -e \"require('fs').writeFileSync('.say-once/n.txt', 'x')\"",
                "perl -e 'open(F, \">.say-once/n\"); print F 1'",
                "ruby -e \"File.write('.say-once/n', 'x')\"",
                "/usr/bin/python3 -c \"print(open('.say-once/x').read())\"",
                "cd /tmp && python3.12 -c \"import os; os.remove('.say-once/rules/a.json')\""):
            with self.subTest(cmd=cmd[:40]):
                self.assertEqual(self.bash(cmd), guard.STORE_REFUSAL)

    def test_one_liners_elsewhere_pass(self):
        for cmd in ("python3 -c 'print(1 + 1)'", "node -e \"console.log('say-once list')\"",
                    "python3 script.py .say-once-notes", "python3 -c \"print('.say-once-x')\""):
            with self.subTest(cmd=cmd):
                self.assertIsNone(self.bash(cmd))

    def test_symlink_into_the_store_is_the_store(self):
        os.makedirs(os.path.join(self.root, ".say-once", "rules"))
        os.symlink(os.path.join(self.root, ".say-once"), os.path.join(self.root, "st"))
        for tool, ti in (("Write", {"file_path": "st/notes.txt", "content": "x"}),
                         ("Edit", {"file_path": os.path.join(self.root, "st", "rules", "a.json"),
                                   "old_string": "a", "new_string": "b"})):
            with self.subTest(tool=tool):
                self.assertEqual(self.pre(tool, ti), guard.STORE_REFUSAL)


class InstructionFiles(Project):
    def test_symlink_to_claude_md_counts(self):
        value = rand(32)
        self.put(".env", "API_TOKEN=" + value + "\n")
        self.put("CLAUDE.md", "# Rules\n")
        os.symlink(os.path.join(self.root, "CLAUDE.md"), os.path.join(self.root, "notes.md"))
        deny = self.pre("Write", {"file_path": os.path.join(self.root, "notes.md"),
                                  "content": "token " + value})
        self.assertIn("secret", deny or "")
        deny = self.pre("Write", {"file_path": "notes.md", "content": "token " + value})
        self.assertIn("secret", deny or "")

    def test_names_match_in_any_case(self):
        value = rand(32)
        self.put(".env", "API_TOKEN=" + value + "\n")
        for name in ("Claude.md", "claude.local.md", "CLAUDE.MD", ".Claude/Rules/x.md"):
            with self.subTest(name=name):
                deny = self.pre("Write", {"file_path": name, "content": "t " + value})
                self.assertIn("secret", deny or "")
        self.assertIn("secret", self.bash("echo %s >> Claude.md" % value) or "")

    def test_notebook_edit_new_source_is_judged(self):
        value = rand(32)
        self.put(".env", "API_TOKEN=" + value + "\n")
        deny = self.pre("NotebookEdit", {"notebook_path": "CLAUDE.md", "new_source": "t " + value})
        self.assertIn("secret", deny or "")
        self.assertIsNone(self.pre("NotebookEdit", {"notebook_path": "CLAUDE.md",
                                                    "new_source": "use make test"}))


class B7EnvLoading(Project):
    def test_deep_env_file_and_suffix_keys(self):
        pw = rand(10)
        pw2 = rand(9, string.ascii_lowercase)
        pin = "".join(rnd.choice(string.digits) for _ in range(6))
        pat = rand(12)
        self.put("services/api/deploy/k8s/overlays/.env", "DB_PASS=" + pw + "\n")
        self.put("a/.env", "MYSQL_ROOT_PW=%s\nADMIN_PIN=%s\nGITHUB_PAT=%s\n" % (pw2, pin, pat))
        values = secrets.load_env_values(self.root)
        for v in (pw, pw2, pin, pat):
            with self.subTest(len=len(v)):
                clean, hits = secrets.scrub("the value is " + v + " ok", values)
                self.assertNotIn(v, clean)
                self.assertIn(".env value", hits)

    def test_star_dot_env_files_are_read(self):
        value = rand(32)
        self.put("docker/prod.env", "TOKEN_X=" + value + "\n")
        self.assertIn(value, secrets.load_env_values(self.root))

    def test_key_parts(self):
        for name in ("PW", "DB_PW", "PIN", "ADMIN_PIN", "PASSCODE", "CREDS", "PAT", "GITHUB_PAT",
                     "OTP", "OTP_SEED", "WEBHOOK_SIGNATURE", "SEED", "PGPASSPHRASE", "BASICAUTH",
                     "NPMAUTH", "SIGNING_KEY", "HMAC_KEY"):
            with self.subTest(name=name):
                self.assertTrue(secrets.is_secret_name(name))
        for name in ("SPIN", "PATH", "PATTERN", "HAPPINESS", "CERT_DAYS",
                     "MONKEY", "COMPASS", "SIGNED_BY", "PIPELINE"):
            with self.subTest(name=name):
                self.assertFalse(secrets.is_secret_name(name))

    def test_env_file_cap_and_vendored_folders(self):
        for i in range(secrets._ENV_MAX_FILES + 20):
            self.put("pkg%03d/.env" % i, "API_TOKEN=tok%03d-%s\n" % (i, rand(8)))
        self.put("vendor/lib/.env", "API_TOKEN=vendored-" + rand(8) + "\n")
        self.put("node_modules/x/.env", "API_TOKEN=nm-" + rand(8) + "\n")
        values = secrets.load_env_values(self.root)
        self.assertEqual(len(values), secrets._ENV_MAX_FILES)
        self.assertFalse(any(v.startswith(("vendored-", "nm-")) for v in values))

    def test_a_number_matches_only_as_a_whole_number(self):
        self.put(".env", "ADMIN_PIN=2026\nCERT_DAYS=3650\n")
        values = secrets.load_env_values(self.root)
        prose = "Released on 2026-12-04, v2026.1, 12026 items, 1.2026, at 10:2026 and 2026/12."
        clean, hits = secrets.scrub(prose, values)
        self.assertEqual(clean, prose)
        self.assertEqual(hits, [])
        clean, hits = secrets.scrub("the pin 2026 and (2026).", values)
        self.assertEqual(clean, "the pin [secret] and ([secret]).")
        self.assertEqual(hits, [".env value"])


class B8RandomPasswords(Project):
    def test_password_with_punctuation_in_free_text(self):
        pw = strong_password()
        for text in ("log into staging with password " + pw, "staging login " + pw + " ok",
                     "cmd: deploy --pass=x " + pw, "`" + pw + "`", "(" + pw + ")."):
            with self.subTest(text=text[:30]):
                clean, hits = secrets.scrub(text, [])
                self.assertNotIn(pw[:8], clean)
                self.assertTrue(hits)

    def test_prose_value_after_a_secret_word_is_redacted_whatever_it_holds(self):
        for text, needle in (("the password is a!b", "a!b"), ("password: hunter2", "hunter2"),
                             ("passphrase=Tr0ub4dor&3", "Tr0ub4dor&3"),
                             ("the pin is 4821", "4821"), ("pin: 4821", "4821"),
                             ("passcode is x9", "x9"), ("PIN=77aa", "77aa"),
                             ("password is ab,cd;ef", "ab,cd;ef")):
            with self.subTest(text=text):
                clean, hits = secrets.scrub(text, [])
                self.assertNotIn(needle, clean)
                self.assertTrue(set(hits) & {"secret in prose", "secret assignment"})

    def test_ordinary_text_is_not_flagged(self):
        for text in ("Run `make test` before every push, then open the PR.",
                     "see src/say_once/guard.py:120 and ../docs/design-notes.md",
                     "https://example.org/docs/a-long-page?x=1&y=2 is the doc",
                     "mail first.last@example.org about it", "it's try-plugin's job, isn't it",
                     "set SAY_ONCE_TEST_NO_GIT=1 for the no-git run",
                     "pin the dependency version, then pin it again", "**Boundary:** edit only",
                     "| a | b |\n|---|---|\n", "use `os.path.realpath(path)` here",
                     "Wrote 3 files: add|learn|strike, rules/forget"):
            with self.subTest(text=text[:30]):
                clean, hits = secrets.scrub(text, [])
                self.assertEqual(clean, text)
                self.assertEqual(hits, [])


class C1EncodedValues(Project):
    def forms(self, value):
        raw = value.encode()
        std, url = base64.b64encode(raw).decode(), base64.urlsafe_b64encode(raw).decode()
        hexed = raw.hex()
        return [std, std.rstrip("="), url, url.rstrip("="), hexed, hexed.upper()]

    def test_base64_and_hex_forms_are_redacted(self):
        value = rand(9, string.ascii_letters) + "??>>~~" + rand(4)  # std and urlsafe base64 differ
        self.put(".env", "DB_PASS=" + value + "\n")
        values = secrets.load_env_values(self.root)
        forms = self.forms(value)
        self.assertGreaterEqual(len(set(forms)), 5, forms)
        for form in forms:
            with self.subTest(form=form[:6]):
                clean, hits = secrets.scrub("encoded: " + form + " end", values)
                self.assertNotIn(form, clean)
                self.assertIn(".env value", hits)

    def test_short_values_have_no_encoded_forms(self):
        self.assertEqual(len(secrets._env_forms("abcdefg")), 1)

    def test_zero_width_inside_a_value(self):
        value = rand(10, string.ascii_letters)
        self.put(".env", "DB_PASS=" + value + "\n")
        values = secrets.load_env_values(self.root)
        for zw in ("​", "‍", "﻿", "⁠"):
            split = value[:4] + zw + value[4:7] + zw + value[7:]
            with self.subTest(zw=hex(ord(zw))):
                clean, hits = secrets.scrub("pw " + split + " end", values)
                self.assertEqual(clean, "pw [secret] end")
                self.assertIn(".env value", hits)

    def test_text_without_a_hit_keeps_its_format_characters(self):
        self.put(".env", "DB_PASS=" + rand(10) + "\n")
        values = secrets.load_env_values(self.root)
        text = "family \U0001f468‍\U0001f469 and ‫hebrew‬"
        self.assertEqual(secrets.scrub(text, values), (text, []))


if __name__ == "__main__":
    unittest.main()
