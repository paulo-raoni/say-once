"""The scrubber on its own: token shapes, assignments, prose, entropy and .env values."""

import os
import shutil
import tempfile
import unittest

import support  # noqa: F401  (puts solution/lib on sys.path)
from support import UUID, tokens

from say_once import secrets


def scrub(text, env=(), **kw):
    return secrets.scrub(text, list(env), **kw)


class TokenShapes(unittest.TestCase):
    def test_each_shape_is_redacted(self):
        for name, value, needle in tokens():
            with self.subTest(shape=name):
                clean, hits = scrub("the key is here: " + value + " ok")
                self.assertNotIn(needle, clean)
                self.assertIn(secrets.SECRET, clean)
                self.assertTrue(hits)
                for hit in hits:
                    self.assertNotIn(needle, hit)

    def test_hits_are_kinds_not_values(self):
        _, hits = scrub("x " + support.gh_token())
        self.assertEqual(hits, ["github token"])


class Assignments(unittest.TestCase):
    def test_secret_names(self):
        for line in ("API_KEY=abcd1", "export GITHUB_TOKEN=zzzz", "db_password='hunter22'",
                     "SENTRY_DSN=https://x.example", "MY_AUTH=\"qwer\""):
            with self.subTest(line=line):
                clean, hits = scrub(line + " && make test", use_entropy=False)
                value = line.split("=", 1)[1].strip("'\"")
                self.assertNotIn(value, clean)
                self.assertIn("make test", clean)
                self.assertTrue(hits)

    def test_short_or_plain_names_survive(self):
        for line in ("PORT=3000", "GITHUB_TOKEN=ab", "NODE_ENV=production"):
            with self.subTest(line=line):
                clean, hits = scrub(line, use_entropy=False)
                self.assertEqual(clean, line)
                self.assertEqual(hits, [])


class NameParts(unittest.TestCase):
    """Revision 5 item 5: a secret word must be a part of the name, not any substring."""

    def test_names(self):
        for name in ("api_key", "authToken", "DB_PASSWORD", "apikey", "authtoken", "APIKey",
                     "client-secret", "session.cookie", "GITHUB_TOKEN", "x_pwd", "dbpassword",
                     "SECRET", "privateKey", "DSN"):
            with self.subTest(name=name):
                self.assertTrue(secrets.is_secret_name(name))
        for name in ("monkey", "authors", "tokenizer", "keyboard", "passenger", "AuthorName",
                     "NODE_ENV", "PORT", "compass", "turkey"):
            with self.subTest(name=name):
                self.assertFalse(secrets.is_secret_name(name))

    def test_prose_like_colons_survive(self):
        for text in ("monkey: banana", "authors: list them in AUTHORS.md",
                     "tokenizer: use tiktoken2", "passenger: seat 12A"):
            with self.subTest(text=text):
                self.assertEqual(scrub(text), (text, []))
        for text, needle in (("api_key: Hq7w", "Hq7w"), ("authToken: Hq7w", "Hq7w"),
                             ("DB_PASSWORD=Hq7w", "Hq7w")):
            with self.subTest(text=text):
                self.assertNotIn(needle, scrub(text)[0])

    def test_env_keys_use_name_parts(self):
        root = tempfile.mkdtemp(prefix="say-once-env-")
        try:
            with open(os.path.join(root, ".env"), "w") as f:
                f.write("AUTHOR=paulo\nAPI_KEY=ab\nMONKEY_COUNT=3\n")
            values = secrets.load_env_values(root)
            self.assertEqual(sorted(values), ["ab"])
        finally:
            shutil.rmtree(root, ignore_errors=True)


class GluedNames(unittest.TestCase):
    """Revision 6 item 1: long secret words count with any prefix."""

    def test_names(self):
        for name in support.GLUED_KEYS:
            with self.subTest(name=name):
                self.assertTrue(secrets.is_secret_name(name))
        for name in ("monkey", "compass", "author", "tokenizer"):
            self.assertFalse(secrets.is_secret_name(name))

    def test_env_values_redacted(self):
        root = tempfile.mkdtemp(prefix="say-once-env-")
        try:
            env, values = support.glued_env()
            with open(os.path.join(root, ".env"), "w") as f:
                f.write(env)
            loaded = secrets.load_env_values(root)
            for key, value in values.items():
                with self.subTest(key=key):
                    clean, _ = scrub("use " + value + " here", loaded)
                    self.assertNotIn(value, clean)
            for text in ("monkey: banana", "the tokenizer is fast"):
                self.assertEqual(scrub(text, loaded), (text, []))
        finally:
            shutil.rmtree(root, ignore_errors=True)


class StateWords(unittest.TestCase):
    """Revision 6 item 2: a state word after "is"/"was" is not a value."""

    def test_state_sentences_survive(self):
        for text in support.STATE_SENTENCES:
            with self.subTest(text=text):
                self.assertEqual(scrub(text), (text, []))

    def test_values_still_redacted(self):
        for text, needle in (("the password is X7kq2Lmw9", "X7kq2Lmw9"),
                             ("the password is set to X7kq2Lmw9", "X7kq2Lmw9"),
                             ("the password is the X7kq2Lmw9", "X7kq2Lmw9"),
                             ("the password is a X7kq2Lmw9", "X7kq2Lmw9"),
                             ("the password is an X7kq2Lmw9", "X7kq2Lmw9"),
                             ("the password is set to the X7kq2Lmw9", "X7kq2Lmw9")):
            with self.subTest(text=text):
                self.assertNotIn(needle, scrub(text)[0])


class Prose(unittest.TestCase):
    def test_staging_password(self):
        clean, hits = scrub("the staging password is Winter2026x")
        self.assertNotIn("Winter2026x", clean)
        self.assertEqual(hits, ["secret in prose"])

    def test_forms(self):
        for text in ("password: abc123", "api key = zz9zz", "apikey=qq1", "token is hello99",
                     "passwd=letmein"):
            with self.subTest(text=text):
                clean, _ = scrub(text)
                self.assertIn(secrets.SECRET, clean)


class Entropy(unittest.TestCase):
    KEY = "aB3dE5gH7jK9mN1pQ2rS4tU6vW8xY0zC"  # 32 mixed-case characters

    def test_random_key_in_text_is_redacted(self):
        clean, hits = scrub("use key " + self.KEY + " for staging")
        self.assertNotIn(self.KEY, clean)
        self.assertEqual(hits, ["high-entropy string"])

    def test_entropy_step_can_be_off(self):
        clean, _ = scrub("key " + self.KEY, use_entropy=False)
        self.assertIn(self.KEY, clean)

    def test_ordinary_text_survives(self):
        for text in ("src/api/handlers/user_controller.py", "internationalization_settings",
                     "make test", "tests/fixtures/sample-app/api/app.py",
                     "apps/web/components/UserProfileCard2.tsx", "never use npm test"):
            with self.subTest(text=text):
                self.assertEqual(scrub(text), (text, []))

    def test_ids_survive_without_entropy(self):
        sha = "0123456789abcdef0123456789abcdef01234567"
        for text in (UUID, sha):
            self.assertEqual(scrub(text, use_entropy=False), (text, []))


class Phrasings(unittest.TestCase):
    """Review finding 1: each phrasing is redacted; ordinary paths still survive."""

    def test_each_phrasing_is_redacted(self):
        for name, text, needle in support.phrasing_cases():
            with self.subTest(case=name):
                clean, hits = scrub(text)
                self.assertNotIn(needle, clean)
                self.assertTrue(hits)

    def test_quoted_and_verb_joined_values(self):
        for name, text, needle in support.verb_cases():
            with self.subTest(case=name):
                clean, hits = scrub(text)
                self.assertNotIn(needle, clean)
                self.assertTrue(hits)

    def test_locations_are_not_values(self):
        for text in ("the token is in .env as API_TOKEN", "the password is stored in the vault",
                     "the password is kept in 1Password", "the api key is at ~/.config/app",
                     "the token was stored under ops/secrets"):
            with self.subTest(text=text):
                self.assertEqual(scrub(text), (text, []))

    def test_paths_with_slashes_survive(self):
        for text in ("see src/components/profile/UserProfileCard2.tsx",
                     "/usr/local/lib/python3.9/site-packages/requests",
                     "run ./scripts/make-sample ~/projects/sample-app-2024",
                     "docs/adr/0003-use-postgres-for-storage-and-queues.md",
                     "apps/api/v2/handlers/users_controller_2024.py"):
            with self.subTest(text=text):
                self.assertEqual(scrub(text), (text, []))

    def test_where_it_lives_survives(self):
        for text in ("the API token is in .env as API_TOKEN",
                     'password: "two words"'):
            with self.subTest(text=text):
                clean, _ = scrub(text)
                if text.startswith("password:"):
                    self.assertNotIn("two words", clean)
                else:
                    self.assertEqual(clean, text)


class Truncation(unittest.TestCase):
    def test_secret_across_the_cut(self):
        token = support.gh_token()
        text = "a" * 190 + " " + token + " tail"
        clean, hits = scrub(text, max_len=200)
        self.assertLessEqual(len(clean), 200)
        self.assertNotIn(token[:8], clean)
        self.assertTrue(hits)


class EnvFiles(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="say-once-env-")

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def put(self, rel, text):
        path = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)

    def test_forms_and_nesting(self):
        self.put(".env", 'DB_PASSWORD="quoted-pass-81"\nexport API_TOKEN=exported-tok-72\n'
                         "PLAIN_VALUE=unquoted-value-63 # comment\n")
        self.put("apps/api/.env", "NESTED_SECRET=nested-secret-54\n")
        self.put(".env.local", "LOCAL_KEY=local-key-45\n")
        self.put(".envrc", "export RC_TOKEN=rc-token-36\n")
        values = secrets.load_env_values(self.root)
        for v in ("quoted-pass-81", "exported-tok-72", "unquoted-value-63", "nested-secret-54",
                  "local-key-45", "rc-token-36"):
            self.assertIn(v, values)
            clean, hits = scrub("x " + v + " y", values)
            self.assertNotIn(v, clean)
            self.assertIn(".env value", hits)

    def test_skips(self):
        self.put(".env.example", "API_TOKEN=example-tok-99\n")
        self.put("node_modules/x/.env", "API_TOKEN=module-tok-99\n")
        self.put(".git/.env", "API_TOKEN=git-tok-99\n")
        self.put("a/b/c/d/e/.env", "API_TOKEN=deep-tok-99\n")
        self.put("a/b/c/d/.env", "API_TOKEN=depth-four-99\n")
        values = secrets.load_env_values(self.root)
        # B7: there is no depth limit now, so the five-deep file is read too.
        self.assertEqual(sorted(values), ["deep-tok-99", "depth-four-99"])

    def test_owner_rule_for_env_values(self):
        """Item 8: secret keys always redact; other keys keep only clearly harmless values."""
        url = "http://" + "proxy:" + "Hidden42pw" + "@proxy.local:8080"
        self.put(".env", "NODE_ENV=production\nPORT=3000\nDEBUG=true\nLOG_LEVEL=info\n"
                         "RATIO=0.75\nADMIN_CODE=letmein2024\nSESSION_NAME=x\nDB_PASS=ab\n"
                         "PROXY_URL=" + url + "\nAPI_HOST=api.internal.example\n"
                         "COOKIE_DOMAIN=example\nAPP_SALT=s\nTIMEOUT_LABEL=averyveryverylongword\n")
        values = secrets.load_env_values(self.root)
        for kept in ("production", "3000", "true", "info", "0.75"):
            self.assertNotIn(kept, values, kept)
        for redacted in ("letmein2024", "x", "ab", url, "api.internal.example", "s", "example",
                         "averyveryverylongword"):
            self.assertIn(redacted, values, redacted)
        text = ("deploy to production on port 3000 with debug true; code letmein2024; "
                "proxy " + url + "; session x; host api.internal.example")
        clean, hits = scrub(text, values)
        self.assertIn("deploy to production on port 3000 with debug true", clean)
        for needle in ("letmein2024", "Hidden42pw", "api.internal.example"):
            self.assertNotIn(needle, clean)
        self.assertIn("session [secret]", clean)
        self.assertIn(".env value", hits)

    def test_marker_is_not_a_keyword(self):
        """Revision 5 item 6: "[secret]" never reads as the keyword "secret"."""
        self.put(".env", "AUTH_CODE=x9\n")
        values = secrets.load_env_values(self.root)
        self.assertEqual(scrub("Step x9: run make", values)[0], "Step [secret]: run make")

    def test_flags_and_small_numbers_are_harmless(self):
        """Revision 5 item 8 (owner): true/false and 1-3 digit numbers, under any key."""
        self.put(".env", "SESSION_SECURE=true\nAUTH_ENABLED=1\nAPI_RETRIES=250\n"
                         "DEBUG_TOKEN=false\nDB_PASSWORD=4321\nSESSION_TTL=30.5\n")
        values = secrets.load_env_values(self.root)
        self.assertEqual(sorted(values), ["30.5", "4321"])

    def test_short_values_match_whole_tokens(self):
        self.put(".env", "AUTH_CODE=a7\n")
        values = secrets.load_env_values(self.root)
        clean, _ = scrub("retry a77 times, wait a7 s", values)
        self.assertEqual(clean, "retry a77 times, wait [secret] s")

    def test_url_encoded(self):
        self.put(".env", "DB_PASSWORD=p@ss w0rd!\n")
        values = secrets.load_env_values(self.root)
        clean, _ = scrub("postgres://db/app?password=p%40ss%20w0rd%21 and p%40ss+w0rd%21", values)
        self.assertNotIn("p%40ss", clean)


if __name__ == "__main__":
    unittest.main()
