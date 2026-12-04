"""S7 fix round for secrets-instr: ordinary rule text must pass with nothing redacted or refused.

The cases come from the landing review of the lane. Every fake secret is built at runtime.
"""

import os
import shutil
import tempfile
import unittest

import support
from support import UUID

from say_once import guard, secrets
from say_once.main import Ctx

FLAGS_AND_VERSIONS = (
    "--max-warnings=0", "--testTimeout=10000", "--threshold=80", "--durations=10",
    "--maxWorkers=50%", "-Dserver.port=8081", "--platform=linux/amd64",
    "--build-arg=VERSION=1.2.3", "eslint@^8.57.0", "@types/node@20", "node@>=18.17",
    "python>=3.10,<3.13", "'requests>=2.31,<3'", "react@18.2.0", "--cov-fail-under=90",
    "--randomly-seed=12345", "--seed=12345",
)

PROSE = (
    "seed=12345", "signature: HMAC-SHA256", "the signature = sha256 of the body",
    "Python pin is 3.11.6", "the pin: react@18.2.0", "pin: true in renovate.json",
    "the passcode is printed on the badge", "run eslint . --max-warnings=0 before pushing",
    "set `--maxWorkers=50%` in CI", 'the payload is {"id":42,"name":"x"}',
    "the name regex is ^[a-z0-9_-]{3,16}$", "pip install 'requests>=2.31,<3' first",
    "pin the dependency version", "the random seed is 42", "signature: true",
)


class NothingRedacted(unittest.TestCase):
    def test_flags_versions_and_prose(self):
        for text in FLAGS_AND_VERSIONS + PROSE:
            with self.subTest(text=text):
                clean, hits = secrets.scrub(text, [])
                self.assertEqual((clean, hits), (text, []))

    def test_real_pins_and_passwords_still_redact(self):
        for text, needle in (("the pin is 4821", "4821"), ("pin: 904412", "904412"),
                             ("seed=Xk3!f9", "Xk3!f9"), ("signature: aB3xQ9zLm2Kp", "aB3xQ9zLm2Kp"),
                             ("the passcode is x9", "x9")):
            with self.subTest(text=text):
                clean, hits = secrets.scrub(text, [])
                self.assertNotIn(needle, clean)
                self.assertTrue(hits)


class KeyParts(unittest.TestCase):
    def test_suffix_only(self):
        for name in ("PW", "DB_PW", "ADMIN_PIN", "GITHUB_PAT", "OTP_SEED", "WEBHOOK_SIGNATURE",
                     "USER_CREDS", "APP_PASSCODE"):
            with self.subTest(name=name):
                self.assertTrue(secrets.is_secret_name(name))
        for name in ("PAT_SCOPES", "CREDS_PROVIDER", "SEED_FILE", "PIN_COUNT", "OTP_ISSUER",
                     "SIGNATURE_ALGO", "PW_POLICY", "HMAC_ALGO"):
            with self.subTest(name=name):
                self.assertFalse(secrets.is_secret_name(name))

    def test_short_plain_word_under_a_new_key_is_not_matched(self):
        root = tempfile.mkdtemp(prefix="say-once-fp-")
        self.addCleanup(shutil.rmtree, root, True)
        with open(os.path.join(root, ".env"), "w") as f:
            f.write("PAT_SCOPES=repo\nCREDS_PROVIDER=aws\nGITHUB_PAT=repo\nDB_PW=ab\n")
        values = secrets.load_env_values(root)
        text = "grant the repo scope in aws, ab"
        self.assertEqual(secrets.scrub(text, values), (text, []))


class Guard(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="say-once-fp-")
        self.addCleanup(shutil.rmtree, self.root, True)
        self.ctx = Ctx(self.root, None, UUID, None)

    def pre(self, tool, tool_input):
        ans = guard.on_PreToolUse({"tool_name": tool, "tool_input": tool_input}, self.ctx)
        return (ans or {}).get("deny")

    def test_instruction_text_is_not_refused(self):
        for text in FLAGS_AND_VERSIONS + PROSE:
            with self.subTest(text=text):
                self.assertIsNone(self.pre("Write", {"file_path": "CLAUDE.md",
                                                     "content": "- " + text + "\n"}))
                self.assertIsNone(self.pre("Bash", {"command": "echo '- %s' >> CLAUDE.md"
                                                    % text.replace("'", "").replace("`", "")}))

    def test_one_liner_refusal_stays_in_its_segment(self):
        for cmd in ("node -e 'console.log(1)' && cat .say-once/rules/x.json",
                    "pytest -c pytest.ini && ls .say-once",
                    "python3 -m pytest -c pytest.ini tests && ls .say-once",
                    "python3 manage.py check && git -c core.pager=cat log -- .say-once",
                    "python3 -c 'print(1)'\ncat .say-once/rules/x.json"):
            with self.subTest(cmd=cmd):
                self.assertIsNone(self.pre("Bash", {"command": cmd}))
        for cmd in ("python3 -c \"x = 1; open('.say-once/n', 'w')\"",
                    "node -e \"a(); b() && require('fs').rmSync('.say-once')\"",
                    "true && python3 -c 'import os; os.remove(\".say-once/a\")'"):
            with self.subTest(cmd=cmd):
                self.assertEqual(self.pre("Bash", {"command": cmd}), guard.STORE_REFUSAL)


class ThroughAdd(support.ProjectCase):
    def test_rule_with_a_flag_keeps_its_text_and_scope(self):
        text = "run pytest with --cov-fail-under=90 before pushing"
        r = self.cli("add", "--text", text, "--why", "the gate is 90", "--quote", "use 90",
                     "--by", "person", "--command", "pytest --cov-fail-under=90")
        self.assertEqual(r.returncode, 0, r.stderr)
        rule = self.read_rule(r.stdout.split()[1])
        self.assertEqual(rule["text"], text)
        self.assertEqual(rule["scope"]["commands"], ["pytest --cov-fail-under=90"])
        self.assertNotIn("[secret]", self.stored_text())


if __name__ == "__main__":
    unittest.main()
