"""S8 fix lane "fix-secret-nested": an assignment hidden behind another name is still judged on
its own name, and the prose pass takes a backslash-glued tail.

Every fake value is built at run time with Python's `secrets` module (imported as `rnd`: the
plugin has its own `say_once.secrets`). None has the shape of a provider key. Values are 8 to 10
characters so that `name=value` stays under the 24 characters the entropy pass needs.

Part A: leaks that fail on main (default scrub, or with the entropy pass off).
Part B: cases the prose pass already caught; they fail on main only with the prose pass off.
Part C: default-scrub pins that pass on both main and the branch.
Part D: what must stay as on main.
Part E: over-scrubbing the author accepted, pinned as it stands on 2026-12-06.
Part F: known limits. Part G: linear time.
"""

import secrets as rnd
import time
import unittest

import support  # noqa: F401  (puts solution/lib on sys.path)

from say_once import secrets

SECRET = secrets.SECRET


def val():
    """A short value: letters and digits, 8 to 10 characters, no provider shape."""
    return "".join(rnd.choice("abcdefghjkmnpqrstuvwxyz") for _ in range(5)) + str(rnd.randbelow(9000) + 1000)


def clean(text, **kw):
    return secrets.scrub(text, [], **kw)[0]


class MustChange(unittest.TestCase):
    """Fail on main: the whole value reaches storage."""

    TEMPLATES = [
        "config: DB_PASSWORD={v}",
        "env:DB_PASSWORD={v}",
        "settings = DB_PASSWORD={v}",
        "cfg:a:b:DB_PASSWORD={v}",
        "curl https://x.io/api?access_token={v}",
        "url: https://x.io/?access_token={v}",
        "export URL=https://x.io/?access_token={v}",
        '{{"url": "https://x.io/?access_token={v}"}}',
        "https://a.io/?auth_token={v}",
        "https://a.io/?x=1&auth_token={v}",
        "https://host/path?client_secret={v}&x=1",
        "  db: db_password={v}",
        '{{"cmd": "DB_PASSWORD={v} npm start"}}',
        '{{"env": "DB_PASSWORD={v}"}}',
        "env: {{DB_PASSWORD: {v}}}",
        "env:DB_PASSWORD={v};tail",
    ]

    def test_default_scrub(self):
        for t in self.TEMPLATES:
            v = val()
            out = clean(t.format(v=v))
            self.assertNotIn(v, out, (t, out))
            self.assertNotIn("tail", out, (t, out))
            self.assertTrue(all(ord(c) < 0xE000 or ord(c) > 0xF8FF for c in out), out)

    def test_entropy_off(self):
        for t in self.TEMPLATES:
            v = val()
            out = clean(t.format(v=v), use_entropy=False)
            self.assertNotIn(v, out, (t, out))

    def test_prose_backslash_tail(self):
        h, t = val(), val()
        for text in ["the password is %s\\%s", "token: %s\\%s", "api key is %s\\%s"]:
            out = clean(text % (h, t))
            self.assertNotIn(t, out, out)
            self.assertNotIn(h, out, out)

    def test_later_secret_after_nested_tail(self):
        v = val()
        out = clean("config: DB_PASSWORD=%s|mysql -u r -phunter42" % v)
        self.assertNotIn(v, out)
        self.assertNotIn("hunter42", out)


class ProseCaughtOnMain(unittest.TestCase):
    """Fail on main only with the prose and entropy passes off (the callers that turn them off)."""

    def test_prose_off(self):
        for t in ["settings = API_KEY={v}", "  db: password={v}", "https://a.io/?api_key={v}",
                  "https://a.io/?x=1&token={v}", "https://a.io/?password={v}&y=2",
                  "https://a.io/?x=1&api_key={v}", "https://a.io/?token={v}"]:
            v = val()
            out = clean(t.format(v=v), use_prose=False, use_entropy=False)
            self.assertNotIn(v, out, (t, out))


class PinsOnBoth(unittest.TestCase):
    """Pass on main and on the branch: scrubbed by the prose pass, or already by another rule."""

    def test_default_scrub(self):
        v = val()
        for t in ["settings = API_KEY={v}", "  db: password={v}", "https://a.io/?api_key={v}",
                  "https://a.io/?x=1&token={v}", "postgres:" + "//u:{v}" + "@h/db", "DATABASE_URL=postgres:" + "//u:{v}" + "@h",
                  "Server=h;Database=d;Password={v};", "Driver={{ODBC}};Server=h;Pwd={v};",
                  "jdbc:postgresql://h/d?user=u&password={v}", "X-Token: a={v}", "Authorization: token={v}",
                  "Cookie: a=1; session_token={v}", "Set A=1 B=2 DB_PASSWORD={v} in CI"]:
            self.assertNotIn(v, clean(t.format(v=v)), t)


class MustStay(unittest.TestCase):
    """Exactly as on main."""

    def test_unchanged(self):
        for t in ["https://x.io/list?page=2&sort=asc", "https://x.io/cb?state=xyz",
                  "https://x.io/login?redirect_uri=https://app.io/home", "run --flag=value",
                  "NODE_ENV=production", "config: debug=true", "C:\\Users\\x", "the password is in C:\\Users\\x",
                  "time: 12:30:45", "image: nginx:1.25", "labels: app=web,tier=db",
                  "env:DB_PASSWORD=$DB_PASSWORD", "config: DB_PASSWORD=${DB_PASSWORD}",
                  "see https://example.com/docs?lang=en"]:
            self.assertEqual(clean(t), t, t)


class AcceptedOverScrubbing(unittest.TestCase):
    """The author accepted these on 2026-12-06: the same rule main applies at top level, now also
    at a nested position. Pinned so a change is noticed."""

    def test_pinned(self):
        pins = {
            "https://x.io/cb?token_type=bearer": "https://x.io/cb?token_type=[secret]",
            "https://x.io/cb?session_id=abc123def": "https://x.io/cb?session_id=[secret]",
            "config: token_ttl=3600": "config: token_ttl=[secret]",
            "the secret is C:\\Users\\x\\key.pem": "the secret is [secret]",
        }
        for text, want in pins.items():
            self.assertEqual(clean(text), want, text)

    def test_same_family(self):
        for text in ["https://x.io/?key=value1234", "config: password_policy=strict",
                     "config: secret_name=prod-db", "settings: api_key_header=X-Api-Key"]:
            self.assertIn(SECRET, clean(text), text)
        # the top-level rule that these follow
        self.assertEqual(clean("token_ttl=3600"), "token_ttl=[secret]")


class KnownLimits(unittest.TestCase):
    """Leaks this rule accepts, pinned on 2026-12-06 so a change is noticed."""

    def test_escape_stop(self):
        # The tail rule stops before \n, \t and \r (JSON escapes), as for PASSWORD=abc\ndef.
        self.assertIn("\\tiger99", clean("token is ab12\\tiger99"))
        self.assertIn("\\nightowl", clean("the password is monkey53\\nightowl"))


class Linear(unittest.TestCase):
    """The re-scan stays linear: 50 KB adversarial chains finish fast."""

    def test_chains(self):
        n = 25000
        texts = ["a=" * n, "x:x=" * (n // 2), "token=[secret]" * (n // 7), "n=" + "abcdefgh=" * (n // 4),
                 "a: " * (n // 2), "https://h/p?" + "k=v&" * (n // 2), "config: " + "a.b=" * (n // 3),
                 "token=[secret]x=" * (n // 8), "x:" + "password=" * (n // 5)]
        for t in texts:
            start = time.perf_counter()
            clean(t)
            took = time.perf_counter() - start
            self.assertLess(took, 0.25, (t[:20], took))


if __name__ == "__main__":
    unittest.main()
