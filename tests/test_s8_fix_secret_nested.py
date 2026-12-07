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
Part H (fix round): the nested scrub never gives less than the prose pass gave, never hides text
from the later passes, and the property "a character the scrub replaced without the re-scan stays
replaced with it" holds over the repository's own strings.
"""

import difflib
import glob
import os
import re
import random
import secrets as rnd
import time
import types
import unittest

import support  # noqa: F401  (puts solution/lib on sys.path)

from say_once import secrets

SECRET = secrets.SECRET


def val():
    """A short value: letters and digits, 8 to 10 characters, no provider shape."""
    # No first letter n, t or r: after a backslash it would read as a JSON escape (a known limit).
    return rnd.choice("abcdefghjkmpqsuvwxyz") + "".join(
        rnd.choice("abcdefghjkmnpqrstuvwxyz") for _ in range(4)) + str(rnd.randbelow(9000) + 1000)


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
    """The re-scan stays linear: adversarial chains of 50, 100 and 200 KB finish fast."""

    @staticmethod
    def shapes(kb):
        n = kb * 500
        return ["a=" * n, "x:x=" * (n // 2), "token=[secret]" * (n // 7), "n=" + "abcdefgh=" * (n // 4),
                "a: " * (n // 2), "https://h/p?" + "k=v&" * (n // 2), "config: " + "a.b=" * (n // 3),
                "token=[secret]x=" * (n // 8), "x:" + "password=" * (n // 5),
                "x:" + "token:in:" * (n // 4), "x:" + "password:at:" * (n // 6),
                "x:" + "pin=abc " * (n // 4), "x:" + "token:in:token=" * (n // 8),
                "x:" + "pin:in:" * (n // 6), "x:" + "seed:at:" * (n // 8), "cfg=" + "signature:on:" * (n // 13),
                "x:" + "passcode:in:" * (n // 12), "x:" + "db_pin:in:" * (n // 10),
                "x:" + "PIN:in:" * (n // 6), 'x: "' + "pin:in:" * (n // 6),
                "x:" + "api_key:no:" * (n // 10), "x:" + "secret_seed:to:pass:" * (n // 20)]

    @staticmethod
    def timed(t, times=1):
        start = time.perf_counter()
        for _ in range(times):
            clean(t)
        return time.perf_counter() - start

    def test_chains(self):
        # Relative, not wall-clock, so a slow or busy runner cannot turn it red. A round is k = kb / 50
        # back-to-back calls on the 50 KB text, then one call on the large text: the two sides last
        # about as long, so a scheduler slice or steal time hits both alike. The best large call must be
        # under 2.5 times the best of the k small ones; a round under the limit ends the shape (a quiet
        # machine pays one round), up to 5 rounds. A quadratic pass is 4 times over at 200 KB, but only
        # 2 times at 100 KB: that size guards against gross blow-ups only, and n^1.5 growth is not
        # caught at these sizes. The 5 s x kb / 50 ceiling is a backstop about 20 times a local run.
        small = self.shapes(50)
        for kb in (100, 200):
            k = kb // 50
            for i, t in enumerate(self.shapes(kb)):
                big_best = small_best = None
                for _ in range(5):
                    s = self.timed(small[i], k)
                    big = self.timed(t)
                    small_best = s if small_best is None else min(small_best, s)
                    big_best = big if big_best is None else min(big_best, big)
                    if big_best < 2.5 * small_best:
                        break
                self.assertLess(big_best, 2.5 * small_best, (kb, t[:20], big_best, small_best))
                self.assertLess(big_best, 5 * kb / 50, (kb, t[:20], big_best))


class FixRoundSignedUrls(unittest.TestCase):
    """The reviewer's shapes: the prose pass scrubbed the value up to the next space, over the
    next key's value. The nested scrub must not give less. These fail on the first commit."""

    def test_keyword_value_runs_to_whitespace(self):
        v, w = val(), val()
        for t in ["curl https://x.io/?token={v}&sig={w}", "url: https://x.io/?api_key={v}&hash={w}",
                  "export URL=https://x.io/?token={v};q={w}", "cfg: password={v};q={w}",
                  "  db: password={v}&q={w}", "cfg: api_key={v},q:{w}", "cfg: token={v}|q={w}"]:
            out = clean(t.format(v=v, w=w))
            self.assertNotIn(v, out, t)
            self.assertNotIn(w, out, (t, out))

    def test_later_passes_still_see_the_text(self):
        w = val()
        out = clean("env: AUTH_TOKEN=--token %s" % w)
        self.assertNotIn(w, out, out)
        out = clean('x: DB_PASSWORD=apiKey:"%s"' % w)
        self.assertNotIn(w, out, out)


class FixRoundAcceptedOverScrubbing(unittest.TestCase):
    """The author accepted these on 2026-12-06 (the same rule as at top level)."""

    def test_pinned(self):
        pins = {
            "mongodb://h1:27017/db?authSource=admin": "mongodb://h1:27017/db?authSource=[secret]",
            "https://a.io/?auth=none": "https://a.io/?auth=[secret]",
            "?token_type_hint=access_token": "?token_type_hint=[secret]",
            "config: TOKEN_EXPIRY=3600": "config: TOKEN_EXPIRY=[secret]",
            "valueFrom: secretKeyRef: key=password": "valueFrom: secretKeyRef: [secret]",
        }
        for text, want in pins.items():
            self.assertEqual(clean(text), want, text)


class FixRoundKnownLimits(unittest.TestCase):
    """Leaks on main and on the branch, left to another lane. Pinned on 2026-12-06."""

    def test_leaks(self):
        v = val()
        for t in ["cfg: DB_PASSWORD = {v}", 'cfg: "DB_PASSWORD"={v}',
                  '{{"a": "{{\\"DB_PASSWORD\\": \\"{v}\\"}}"}}']:
            self.assertIn(v, clean(t.format(v=v), use_entropy=False), t)
        self.assertIn("-p" + v, clean("config: password=mysql -u r -p" + v, use_entropy=False))


class WorstShapeTiming(unittest.TestCase):
    def test_200kb_reviewer_shape(self):
        text = "a:pin:in:x " * (200 * 1000 // 11)
        start = time.perf_counter()
        clean(text)
        self.assertLess(time.perf_counter() - start, 2.0)


class FixRound2(unittest.TestCase):
    def test_entropy_net_main_case(self):
        # The reviewer's case: a nested [secret] split a run that main's entropy pass took whole.
        out = clean("env: DB_PASSWORD=seed:'mz81&kq'")
        main_out = MAIN.scrub("env: DB_PASSWORD=seed:'mz81&kq'", [])[0]
        self.assertNotIn("mz81", out, (out, main_out))
        self.assertNotIn("kq", out.replace("[secret]", ""), out)

    def test_long_nested_value_scrubbed_to_its_end(self):
        for n in (255, 256, 257, 360, 5000):
            tail = "".join(random.Random(n).choice("abcdefghjkmpqsuvwxyz") for _ in range(n))
            for entropy in (True, False):
                out = clean("config: DB_PASSWORD=" + tail, use_entropy=entropy)
                self.assertNotIn(tail[-40:], out, (n, entropy, out[-60:]))
                self.assertNotIn(tail[:40], out, (n, entropy, out[:80]))
                out = clean("https://x.io/?x=1&access_token=%s&page=2" % tail, use_entropy=entropy)
                self.assertNotIn(tail[-40:], out, (n, entropy))
                self.assertIn("&page=2", out)

    def test_known_limit_long_dollar_value(self):
        # A window reading an all-capitals $NAME: kept, as main keeps it (not below main).
        out = clean("cfg: DB_PASSWORD=$" + "A" * 300 + "zz9q", use_entropy=False)
        self.assertIn("zz9q", out)


def _load_main():
    """The frozen copy of main's secrets.py (tests/fixtures), loaded under its own module name so
    that it never shadows say_once.secrets. It needs no git history."""
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "fixtures", "main_secrets_f8e4c37.py")
    with open(path, encoding="utf-8") as fh:
        src = fh.read()
    mod = types.ModuleType("say_once_main_secrets")
    mod.__file__ = path
    exec(compile(src, path, "exec"), mod.__dict__)
    return mod


MAIN = _load_main()
KEYS = ["DB_PASSWORD", "api_key", "token", "AUTH_TOKEN", "client_secret", "password", "config", "env", "cfg",
        "url", "settings", "name", "seed", "pin", "page", "x"]
SEPS_ = ["=", ": ", ":", " = ", "?", "&", ";", "|", ","]
ALNUM = "abcdefghjkmnpqrstuvwxyzABCDEFGHJKLMNPQRSTUVWXYZ0123456789"


def _fuzz_string(rng):
    parts = []
    for _ in range(rng.randint(1, 5)):
        parts.append(rng.choice(KEYS))
        parts.append(rng.choice(SEPS_))
        v = "".join(rng.choice(ALNUM) for _ in range(rng.choice([4, 6, 8, 10, 14, 20, 26, 30])))
        v = rng.choice([v, "'%s'" % v, '"%s"' % v, v + rng.choice("&;|,'") + v[:5], v + "=", "--token " + v,
                        "seed:'" + v[:5] + "&" + v[5:6] + "'"])
        parts.append(v)
        parts.append(rng.choice(["", " ", ";", "&", ",", "|", "?"]))
    return "".join(parts)


class FixRound2Property(unittest.TestCase):
    def check(self, text):
        before, after = MAIN.scrub(text, [])[0], clean(text)
        if before == after:
            return
        # Letters and digits only: main's password-token pass sometimes takes a quote, a bracket or a
        # separator next to a value with it ("'[[secret]"), and a branch that keeps it is fine.
        gone = {i for i in _replaced(text, before) - _replaced(text, after) if text[i].isalnum()}
        self.assertFalse(gone - _key_exempt(text, after), (text, before, after))

    def test_fuzz_default_mode(self):
        rng = random.Random(20261206)
        for _ in range(6000):
            self.check(_fuzz_string(rng))

    def test_shapes_against_main(self):
        v, w = val(), val()
        for t in ["curl https://x.io/?token={v}&sig={w}", "cfg: password={v};q={w}", "cfg: api_key={v},q:{w}",
                  "env: AUTH_TOKEN=--token {w}", 'x: DB_PASSWORD=apiKey:"{w}"', "env: DB_PASSWORD=seed:'mz81&kq'",
                  "settings = page=DB_PASSWORD:seed:'Kd72mn&Pq3x}Rs9'", "config: DB_PASSWORD={v}|mysql -u r -p{w}"]:
            self.check(t.replace("{v}", v).replace("{w}", w))

    def test_repository_strings_against_main(self):
        for t in _corpus():
            self.check(t)


def _corpus():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    import ast
    seen = set()
    for f in glob.glob(os.path.join(root, "tests", "*.py")) + glob.glob(os.path.join(root, "solution", "**", "*.py"), recursive=True):
        try:
            with open(f, encoding="utf-8") as fh:
                tree = ast.parse(fh.read())
        except (OSError, SyntaxError, UnicodeDecodeError):
            continue
        for n in ast.walk(tree):
            if isinstance(n, ast.Constant) and isinstance(n.value, str) and 3 < len(n.value) < 300:
                seen.add(n.value)
    for f in glob.glob(os.path.join(root, "**", "*.md"), recursive=True):
        if ".worktrees" in f:
            continue
        with open(f, encoding="utf-8", errors="ignore") as fh:
            for line in fh.read().splitlines():
                if 3 < len(line) < 300:
                    seen.add(line)
    return sorted(t for t in seen if re.search(r"[:=]", t))


_KEY = re.compile(r"([A-Za-z0-9_.-]+)([:=] ?)")


def _key_exempt(text, after):
    """The critique's rule: a secret-named key that sits directly in front of [secret] in the
    output (main swallowed it with its value) may come back."""
    exempt = set()
    for m in _KEY.finditer(text):
        if secrets.is_secret_name(m.group(1)) and re.search(
                re.escape(m.group(0)) + "[\"']?" + re.escape(SECRET), after):
            exempt.update(range(m.start(), m.end()))
    return exempt


def _replaced(text, out):
    """The indices of `text` that `out` does not keep."""
    # The marker stands for [secret], so that its letters are not matched with the text's letters.
    kept = set()
    text_m, out_m = text.replace(SECRET, "\x00" * len(SECRET)), out.replace(SECRET, "\x01" * len(SECRET))
    for a, _, size in difflib.SequenceMatcher(None, text_m, out_m, autojunk=False).get_matching_blocks():
        kept.update(range(a, a + size))
    return {i for i in range(len(text)) if i not in kept}


class FixRoundProperty(unittest.TestCase):
    def test_nothing_replaced_without_the_rescan_is_given_back(self):
        v, w = val(), val()
        shapes = [t.format(v=v, w=w) for t in [
            "curl https://x.io/?token={v}&sig={w}", "cfg: password={v};q={w}", "cfg: api_key={v},q:{w}",
            "cfg: token={v}|q={w}", "env: AUTH_TOKEN=--token {w}", 'x: DB_PASSWORD=apiKey:"{w}"',
            "config: DB_PASSWORD={v}|mysql -u r -p{w}", "env:DB_PASSWORD={v};tail",
            "https://a.io/?x=1&client_secret={v}&y=2"]]
        original = secrets._sub_assign
        checked = 0
        for text in shapes + _corpus():
            secrets._sub_assign = lambda t, a, nested=False: original(t, a)
            try:
                before = clean(text)
            finally:
                secrets._sub_assign = original
            after = clean(text)
            if before == after:
                continue
            gone = _replaced(text, before) - _replaced(text, after)
            self.assertFalse(gone - _key_exempt(text, after), (text, before, after))
            checked += 1
        self.assertGreater(checked, 5)


if __name__ == "__main__":
    unittest.main()
