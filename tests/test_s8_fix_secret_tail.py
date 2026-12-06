"""S8 fix lane "fix-secret-tail": a value cut by a shell separator keeps no tail.

Every fake value is built at run time with Python's `secrets` module (imported as `rnd`: the
plugin has its own `say_once.secrets`). None has the shape of a provider key.

Part A: a secret value glued to a separator and a tail is scrubbed whole (assign, export, YAML
style, long flag, short mysql flag, a reference glued to text).
Part B: the shell structure of a saved rule stays exactly as it was.
Part C: the over-scrubbing the author accepted, pinned as it stands on 2026-12-06.
Part D: the known limits (leaks the rule accepts), pinned so a change is noticed.
"""

import secrets as rnd
import unittest

import support  # noqa: F401  (puts solution/lib on sys.path)

from say_once import secrets

SECRET = secrets.SECRET
SEPS = ["|", "&", ";", ",", "<", ">", "`", "}", "\\"]


def lowdigits():
    """A low-entropy value the entropy pass misses: a lower-case word and two digits."""
    return rnd.choice(["hunter", "sunrise", "monkey", "dragon"]) + str(rnd.randbelow(90) + 10)


def clean(text):
    return secrets.scrub(text, [])[0]


class TailScrubbedWhole(unittest.TestCase):
    """These fail on main: the head is scrubbed and the tail stays."""

    def check(self, template, sep):
        head, tail = lowdigits(), lowdigits()
        out = clean(template.format(head=head, sep=sep, tail=tail))
        self.assertNotIn(tail, out, (template, sep, out))
        self.assertNotIn(head, out, (template, sep, out))
        return out

    def test_assign(self):
        for sep in SEPS:
            self.check("PASSWORD={head}{sep}{tail}", sep)

    def test_export(self):
        for sep in SEPS:
            self.check("export API_TOKEN={head}{sep}{tail}", sep)

    def test_yaml_style(self):
        for sep in SEPS:
            self.check("api_key: {head}{sep}{tail}", sep)

    def test_long_flag_with_equals(self):
        for sep in SEPS:
            self.check("--password={head}{sep}{tail}", sep)

    def test_long_flag_with_space(self):
        for sep in ["|", ";", "&"]:
            self.check("--password {head}{sep}{tail}", sep)
        self.check("--auth-token {head}{sep}{tail}", ";")

    def test_mysql_p(self):
        for sep in ["|", ";", "&"]:
            self.check("mysql -p{head}{sep}{tail}", sep)

    def test_reference_glued_to_text(self):
        for sep in SEPS:
            self.check("PASSWORD=${{A}}${{B}}{head}{sep}{tail}", sep)
        out = self.check("PASSWORD=${{DB_PASS}}{head}|{tail}", "|")
        self.assertEqual(out, "PASSWORD=" + SECRET)

    def test_short_head_counts_with_the_tail(self):
        tail = lowdigits()
        out = clean("DB_PASS=abc|" + tail)
        self.assertNotIn(tail, out)

    def test_exact_output(self):
        head, tail = lowdigits(), lowdigits()
        self.assertEqual(clean("PASSWORD=%s|%s" % (head, tail)), "PASSWORD=" + SECRET)
        self.assertEqual(clean("PASSWORD=%s|%s,%s" % (head, tail, head)), "PASSWORD=" + SECRET)

    def test_values_are_generated(self):
        self.assertNotEqual(lowdigits() + lowdigits() + lowdigits(), lowdigits() * 3)


class LaterSecretStaysScrubbed(unittest.TestCase):
    """A secret that main finds after a glued tail is still found (fix round, finding 1)."""

    SEPS = [";", "&&", "|", "||", "&", ",", "`"]

    def test_mysql_after_assign_tail(self):
        for tool in ["mysql", "mysqldump", "mariadb"]:
            for sep in self.SEPS:
                pw, first = lowdigits(), lowdigits()
                out = clean("DB_PASSWORD=%s%s%s -u root -p%s app" % (first, sep, tool, pw))
                self.assertNotIn(pw, out, (tool, sep, out))
                self.assertNotIn(first, out, (tool, sep, out))

    def test_mysql_after_flag_tail(self):
        for tool in ["mysql", "mysqldump", "mariadb"]:
            for sep in self.SEPS:
                if sep == ",":  # the flag value itself takes a comma, on main too
                    continue
                pw, first = lowdigits(), lowdigits()
                out = clean("--token %s%s%s -u root -p%s app" % (first, sep, tool, pw))
                self.assertNotIn(pw, out, (tool, sep, out))

    def test_prose_after_assign_tail(self):
        for sep in self.SEPS:
            for words in ["password is", "token was"]:
                pw, first = lowdigits(), lowdigits()
                out = clean("DB_PASSWORD=%s%s%s %s" % (first, sep, words, pw))
                self.assertNotIn(pw, out, (sep, words, out))


class PunctuationHeads(unittest.TestCase):
    """Fix round, finding 2: only a head of structural marks takes no tail."""

    def test_other_heads_take_the_tail(self):
        for text, secret in [("DB_PASSWORD=#&kd93JslQ", "kd93JslQ"),
                             ("SECRET_KEY=%;Zx81kQpw", "Zx81kQpw"),
                             ("export GITHUB_TOKEN=#&Zx81kQpw7", "Zx81kQpw7")]:
            out = clean(text)
            self.assertNotIn(secret, out, text)

    def test_structural_heads_keep_the_text(self):
        for text in ['{"v":1, "sessions":[[<stamp>, <sid hash 12 hex>], ...]}',
                     "DB_PASSWORD=$<mixed case>"]:
            self.assertEqual(clean(text), text)


class KeepGreen(unittest.TestCase):
    """Quoted and prose forms were already whole on main; they must stay so."""

    def test_quoted_and_prose(self):
        head, tail = lowdigits(), lowdigits()
        for sep in SEPS:
            v = head + sep + tail
            texts = ['"password": "%s"' % v, "password='%s'" % v]
            if sep != "\\":  # the prose pass stops at a backslash on main too: reported, not here
                texts.append("the password is %s" % v)
            for text in texts:
                out = clean(text)
                self.assertNotIn(tail, out, text)
                self.assertNotIn(head, out, text)


class KeepStructure(unittest.TestCase):
    """Real shell structure of a saved rule: kept exactly as main keeps it."""

    CASES = [
        "X=1 | grep y", "A=b && make", "FOO=bar; ls", "DB_PASSWORD=secret123 && npm start",
        "NODE_ENV=production npm start", "--flag=value,other",
        "`DB_PASSWORD=hunter22`, then run",
        '["PASSWORD=abc1234","DEBUG=1"]', "PASSWORD=abc1234,DEBUG=1",
        '"PASSWORD=abc1234\\nDEBUG=1"',
        "https://x.io/cb?state=xyz&key=abcd1234&page=2",
        "{password: abc1234},{x:1}", "{ token: ${TOKEN}}",  # main scrubs the last one: see want
        "Always run `API_TOKEN=$API_TOKEN make deploy`",
        "Use SESSION_SECRET=${SESSION_SECRET}; do not hardcode.",
    ]

    def test_cases_keep_what_is_not_a_tail(self):
        want = {
            "PASSWORD=abc1234,DEBUG=1": "PASSWORD=" + SECRET + ",DEBUG=1",
            '["PASSWORD=abc1234","DEBUG=1"]': '["PASSWORD=' + SECRET + '","DEBUG=1"]',
            '"PASSWORD=abc1234\\nDEBUG=1"': '"PASSWORD=' + SECRET + '\\nDEBUG=1"',
            "https://x.io/cb?state=xyz&key=abcd1234&page=2":
                "https://x.io/cb?state=xyz&key=" + SECRET + "&page=2",
            "{password: abc1234},{x:1}": "{password: " + SECRET + "},{x:1}",
            "{ token: ${TOKEN}}": "{ token: " + SECRET,  # as on main, not changed by this lane
            "`DB_PASSWORD=hunter22`, then run": "`DB_PASSWORD=" + SECRET + "`, then run",
            "DB_PASSWORD=secret123 && npm start": "DB_PASSWORD=" + SECRET + " && npm start",
        }
        for text in self.CASES:
            self.assertEqual(clean(text), want.get(text, text), text)

    def test_second_assignment_is_still_scanned(self):
        tok = lowdigits()
        self.assertEqual(clean("X=1;TOKEN=" + tok), "X=1;TOKEN=" + SECRET)
        self.assertEqual(clean("X=1|PASSWORD=%s|y" % tok), "X=1|PASSWORD=" + SECRET)


class AcceptedOverScrubbing(unittest.TestCase):
    """Accepted by the author on 2026-12-06: a separator glued on both sides of a secret value
    makes the next word part of the value, so a glued shell operator takes its next word."""

    def test_glued_semicolon_takes_the_next_word(self):
        self.assertEqual(clean("TOKEN=abc123;make test"), "TOKEN=" + SECRET + " test")

    def test_glued_double_ampersand_takes_the_next_word(self):
        self.assertEqual(clean("DB_PASSWORD=secret123&&npm start"),
                         "DB_PASSWORD=" + SECRET + " start")

    def test_comma_list_after_a_secret_name(self):
        self.assertEqual(clean("Set AUTH_PROVIDER=github,google"), "Set AUTH_PROVIDER=" + SECRET)

    def test_backquoted_value_with_a_pipe(self):
        self.assertEqual(clean("`KEY_FILE=keys/dev.pem|tee`"), "`KEY_FILE=" + SECRET + "`")


class MoreAcceptedOverScrubbing(unittest.TestCase):
    """Same family, accepted 2026-12-06."""

    def test_more_shapes(self):
        self.assertEqual(clean("For tests use PASSWORD=test1234;never in prod"),
                         "For tests use PASSWORD=" + SECRET + " in prod")
        self.assertEqual(clean("./rotate --key=current,next"), "./rotate --key=" + SECRET)
        self.assertEqual(clean("password: required|optional per environment"),
                         "password: " + SECRET + " per environment")


class KnownLimits(unittest.TestCase):
    """Leaks the rule accepts, pinned as they stand on 2026-12-06 so a change is noticed."""

    def test_new_assignment_stop(self):
        self.assertEqual(clean("PASSWORD=Tr0ub4&x=9"), "PASSWORD=" + SECRET + "&x=9")

    def test_punctuation_after_separator(self):
        self.assertEqual(clean("PASSWORD=Tr0ub4|!x9"), "PASSWORD=" + SECRET + "|!x9")

    def test_quoted_head_keeps_its_tail(self):
        self.assertEqual(clean('DB_PASSWORD="Zk81mq"|Tt7r'), 'DB_PASSWORD="' + SECRET + '"|Tt7r')

    def test_quote_is_not_a_separator(self):
        self.assertEqual(clean('PASSWORD=Tr0ub4"dor9x'), "PASSWORD=" + SECRET + '"dor9x')


if __name__ == "__main__":
    unittest.main()
