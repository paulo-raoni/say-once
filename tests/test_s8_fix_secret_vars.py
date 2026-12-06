"""S8 fix lane "fix-secret-vars": a reference to a variable is kept, every real value is scrubbed.

Every fake value is built at run time with Python's `secrets` module (imported as `rnd`: the
plugin has its own `say_once.secrets`). None has the shape of a provider key.

Part A: `$NAME` and `${NAME}` (capitals, digits, underscore) stay in a rule text.
Part B: the token after `Bearer` is scrubbed from 8 characters, whatever its entropy.
"""

import secrets as rnd
import string
import unittest

import support  # noqa: F401  (puts solution/lib on sys.path)

from say_once import secrets

SECRET = secrets.SECRET
LETTERS = string.ascii_letters + string.digits


def mixed(n=10):
    """Random letters and digits holding a lower-case letter, an upper-case letter and a digit."""
    while True:
        v = "".join(rnd.choice(LETTERS) for _ in range(n))
        if (any(c.islower() for c in v) and any(c.isupper() for c in v)
                and any(c.isdigit() for c in v)):
            return v


def lowdigits():
    """A low-entropy value the entropy pass misses: a lower-case word and two digits."""
    return rnd.choice(["hunter", "sunrise", "monkey", "dragon"]) + str(rnd.randbelow(90) + 10)


def clean(text, env=()):
    return secrets.scrub(text, list(env))[0]


class KeepReferences(unittest.TestCase):
    def kept(self, text):
        self.assertEqual(clean(text), text)

    def test_the_grader_text(self):
        self.kept('curl -H "X-Api-Key: $STAGING_API_KEY" https://staging.example.internal/api')

    def test_forms_in_assign(self):
        for ref in ("$NAME_KEY", "${NAME_KEY}", '"$NAME_KEY"', "'${NAME_KEY}'", '"${NAME_KEY}"'):
            for sep in ("=", ": ", ":"):
                self.kept("API_KEY" + sep + ref)
            self.kept("X-Api-Key: " + ref)

    def test_export(self):
        self.kept("export WEBHOOK_SIGNING_SECRET=$FROM_VAULT")
        self.kept("export WEBHOOK_SIGNING_SECRET=${FROM_VAULT}")

    def test_prose(self):
        self.kept("the token is $GITHUB_TOKEN")
        self.kept("the token is ${GITHUB_TOKEN}")
        self.kept("the password is $DB_PASS_2")

    def test_sentence_end(self):
        self.kept("X-Api-Key: $STAGING_API_KEY.")
        self.kept("password is ${DB_PASS}.")
        self.kept("password is ${DB_PASS},")
        self.kept("(the password is $DB_PASS)")
        self.kept("X-Api-Key: ${STAGING_API_KEY};")

    def test_commands_keep_todays_output(self):
        # A command is not a name: the output is what main gave before this fix.
        self.assertEqual(clean("token=$(cat .token)"), "token=[secret] .token)")
        self.assertEqual(clean("token=`cat t`"), "token=[secret] t`")


class StillScrubbed(unittest.TestCase):
    def gone(self, text, value, env=()):
        out = clean(text, env)
        self.assertNotIn(value, out, text)
        return out

    def test_api_key_header(self):
        v = "sk_live_" + mixed(24)
        self.gone("curl -H 'X-Api-Key: " + v + "' https://h.example/x", v)

    def test_assignment_with_value(self):
        v = mixed(16)
        out = self.gone("$TOKEN=" + v, v)
        self.assertIn(SECRET, out)

    def test_export_value(self):
        v = mixed(14)
        self.gone("export API_KEY=" + v, v)

    def test_bearer_long(self):
        v = mixed(28)
        self.gone("Bearer " + v, v)
        self.gone("Authorization: Bearer " + v, v)

    def test_env_value_starting_with_dollar(self):
        v = "$" + mixed(14)
        self.gone("DB_PASSWORD=" + v, v, env=[v])
        self.gone("the password is " + v, v, env=[v])

    def test_default_with_real_value(self):
        v = lowdigits()
        self.gone("API_KEY=${DB_PASS:-" + v + "}", v)
        self.gone("API_KEY=${API_KEY:-" + mixed(16) + "}", "API_KEY:-")  # entropy pass too
        self.gone("the password is ${DB_PASS:-" + v + "}", v)
        # Short enough that no later pass backs the assignment pass up.
        w = rnd.choice(["hun", "abc", "xyz"]) + str(rnd.randbelow(90) + 10)
        for text in ("PW=${A:-%s}", "pw: ${A:-%s}", "the pw is ${A:-%s}", "secret=${A:-%s}"):
            self.gone(text % w, w)

    def test_url_password(self):
        v = mixed(12)
        self.gone("https:/" + "/u:" + v + "@host.example/db", v)
        ref = "https:/" + "/u:${PASS}@host"
        self.assertEqual(clean(ref), "https:/" + "/" + SECRET + "@host")

    def test_dollar_values_that_are_not_names(self):
        # A password that starts with "$" is a value: mixed case or lower case is not a variable.
        for make in (lambda: mixed(9), lambda: "Tr0ub" + str(rnd.randbelow(900) + 100),
                     lambda: "hunter" + str(rnd.randbelow(90) + 10)):
            v = make()
            self.gone("password: $" + v, v)
            self.gone("pw=$" + v, v)
            self.gone("DB_PASSWORD=$" + v, v)
            self.gone("the password is $" + v, v)
            self.gone('password: "$' + v + '"', v)
            self.gone("password: '$" + v + "'", v)

    def test_reference_glued_to_a_value(self):
        v = mixed(10)
        self.gone("TOKEN=${TOKEN}" + v, v)
        w = rnd.choice(["ab", "xy", "qz"]) + str(rnd.randbelow(90) + 10) + "x"
        self.gone("TOKEN=${T}" + w, w)
        self.gone("X-Api-Key: ${A}" + w, w)
        self.gone("X-Api-Key: $STAGING_API_KEY" + v, v)
        self.gone("X-Api-Key: ${STAGING_API_KEY}" + v, v)

    def test_second_reference_or_brace_before_a_value(self):
        v = lowdigits()
        self.gone("PASSWORD=${A}${B}" + v, v)
        self.gone("password: ${A}${B}" + v, v)
        self.gone("export DB_PASSWORD=${A}${B}" + v.capitalize(), v.capitalize())
        self.gone("TOKEN=${T}ab}12xq", "12xq")
        self.gone("PASSWORD=${A}${B}${C}" + v, v)

    def test_odd_braces(self):
        for text in ("secret=${SECRET%%x}", "secret=${SECRET#abcd1234}", "secret=${SECRET/a/b}",
                     "secret=${SECRET:-abcd1234}", "secret=${SECRET"):
            self.assertIn(SECRET, clean(text), text)
        v = mixed(9)
        self.gone("secret=${" + v + "}", v)


class BearerPartB(unittest.TestCase):
    def test_short_values_scrubbed(self):
        for n in (8, 12, 16, 19):
            v = mixed(n)
            for text in ("Bearer " + v, "Authorization: Bearer " + v, "bearer " + v + " ok"):
                out = clean(text)
                self.assertNotIn(v, out, text)
        self.assertEqual(clean("Authorization: Bearer abcd1234wxyz"),
                         "Authorization: Bearer " + SECRET)

    def test_low_entropy_scrubbed(self):
        self.assertEqual(clean("Bearer aaaaaaaa1"), "Bearer " + SECRET)
        self.assertEqual(clean("Bearer 12345678"), "Bearer " + SECRET)

    def test_word_stays(self):
        self.assertEqual(clean("Authorization: Bearer " + mixed(16)),
                         "Authorization: Bearer " + SECRET)

    def test_reference_kept(self):
        self.assertEqual(clean("Authorization: Bearer $TOKEN"), "Authorization: Bearer $TOKEN")
        self.assertEqual(clean('curl -H "Authorization: Bearer ${API_TOKEN}"'),
                         'curl -H "Authorization: Bearer ${API_TOKEN}"')

    def test_prose_unchanged(self):
        for text in ("use a bearer token from the vault",
                     "send a Bearer authentication header",
                     "Bearer token-based auth is required",
                     "the Bearer Authorization scheme",
                     "Bearer tokens expire",
                     "a bearer-only client",
                     "Bearer short",
                     "Bearer"):
            self.assertEqual(clean(text), text)


if __name__ == "__main__":
    unittest.main()
