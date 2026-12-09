"""S8 slice "guard-unquote": the secret check reads a quoted word the way the shell does.

Every fake secret is built at run time (support.gh_token), so this file holds no secret shape.
Part 1: `guard.unquote` follows the shell's quoting rules. Part 2: four escapes the word splitter
and the command-name match did not see (an escaped space or quote, a backslash inside a command
name, a backslash inside the instruction file name).
"""

import json
import os
import unittest

import support
from support import ProjectCase, gh_token

from say_once import backstop, guard

NL = "\n"
BACKSLASH_PATH = unittest.skipIf(
    os.name == "nt", "the command holds a backslash path, which Windows reads as a separator")


class UnquoteRules(unittest.TestCase):
    def test_single_quotes_keep_a_backslash(self):
        self.assertEqual(guard.unquote("'a\\b'"), "a\\b")

    def test_double_quotes_keep_a_backslash_before_an_ordinary_character(self):
        self.assertEqual(guard.unquote('"a\\b"'), "a\\b")

    def test_unquoted_backslash_escapes_the_next_character(self):
        self.assertEqual(guard.unquote("a\\b"), "ab")

    def test_double_quotes_escape_five_characters(self):
        self.assertEqual(guard.unquote('"a\\"b"'), 'a"b')
        self.assertEqual(guard.unquote('"a\\\\b"'), "a\\b")
        self.assertEqual(guard.unquote('"a\\$b"'), "a$b")
        self.assertEqual(guard.unquote('"a\\`b"'), "a`b")

    def test_backslash_newline_is_removed(self):
        self.assertEqual(guard.unquote('"a\\' + NL + 'b"'), "ab")
        self.assertEqual(guard.unquote("a\\" + NL + "b"), "ab")

    def test_quotes_join_into_one_word(self):
        self.assertEqual(guard.unquote("'it'\"'\"'s'"), "it's")
        self.assertEqual(guard.unquote("a'b c'd"), "ab cd")
        self.assertEqual(guard.unquote('"it\'s.txt"'), "it's.txt")

    def test_an_unclosed_quote_falls_back_to_stripping(self):
        self.assertEqual(guard.unquote("'a\\b"), "ab")
        self.assertEqual(guard.unquote('"a\\b'), "ab")
        self.assertEqual(guard.unquote("a'b"), "ab")

    def test_a_trailing_lone_backslash_falls_back_to_stripping(self):
        self.assertEqual(guard.unquote("secret.txt\\"), "secret.txt")
        self.assertEqual(guard.unquote("'a\\b'c\\"), "ab" + "c")

    def test_plain_words_are_unchanged(self):
        for word in ("", "plain.txt", "/dev/null", "C:/x/y"):
            self.assertEqual(guard.unquote(word), word)


class StricterOnly(ProjectCase):
    """What was seen before is still seen."""

    def test_escaped_command_name_still_counts(self):
        self.assertEqual(guard.unquote("\\cp"), "cp")
        self.assertEqual(guard.unquote("r\\m"), "rm")
        self.assertEqual(guard.unquote("'\\cp'"), "\\cp")  # _command_words strips the lead
        self.assertEqual(guard._command_words([guard.unquote("'\\cp'")]), ["cp"])

    def ro(self, command):
        return backstop.command_is_read_only(command, _ctx(self.proj))

    def test_quoted_dev_null_stays_read_only(self):
        # The prefilter in backstop refuses a quoted target today (a doubt, so not read-only);
        # what is pinned here is that unquote still names it /dev/null and nothing got looser.
        self.assertEqual(guard.unquote("'/dev/null'"), "/dev/null")
        self.assertEqual(guard.unquote('"/dev/null"'), "/dev/null")
        self.assertTrue(self.ro("cat x > /dev/null"))

    def test_backslash_dev_null_in_double_quotes_is_not_read_only(self):
        self.assertFalse(self.ro('cat x > "\\/dev/null"'))


def _ctx(root):
    class C(object):
        pass
    c = C()
    c.root = root
    return c


class HookRefusesTheCopy(ProjectCase):
    """A file whose name holds a backslash or a quote, with a fake secret, copied into CLAUDE.md."""

    def refused(self, command):
        r = self.hook("PreToolUse", {"tool_name": "Bash", "tool_input": {"command": command}})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertTrue(r.stdout.strip(), "allowed: " + command)
        out = json.loads(r.stdout)["hookSpecificOutput"]
        self.assertEqual(out["permissionDecision"], "deny", command)
        self.assertNowhere(gh_token(), r)

    def make(self, name):
        self.write(name, "key " + gh_token() + NL)

    @BACKSLASH_PATH
    def test_single_quoted_backslash_name(self):
        self.make("a\\b.txt")
        self.refused("cp 'a\\b.txt' CLAUDE.md")

    @BACKSLASH_PATH
    def test_double_quoted_backslash_name(self):
        self.make("a\\b.txt")
        self.refused('cp "a\\b.txt" CLAUDE.md')

    @BACKSLASH_PATH
    def test_escaped_backslash_name(self):
        self.make("a\\b.txt")
        self.refused("cp a\\\\b.txt CLAUDE.md")

    def test_quote_inside_double_quotes(self):
        self.make("it's.txt")
        self.refused('cp "it\'s.txt" CLAUDE.md')

    @BACKSLASH_PATH
    def test_redirects_and_tee(self):
        self.make("a\\b.txt")
        self.refused("cat 'a\\b.txt' > CLAUDE.md")
        self.refused("cat 'a\\b.txt' >> CLAUDE.md")
        self.refused("cat 'a\\b.txt' | tee CLAUDE.md")

    @BACKSLASH_PATH
    def test_escaped_command_name_still_refused(self):
        self.make("a\\b.txt")
        self.refused("\\cp 'a\\b.txt' CLAUDE.md")

    def test_unclosed_and_trailing_backslash_still_checked(self):
        self.write("secret.txt", "key " + gh_token() + NL)
        self.refused("cat secret.txt\\>CLAUDE.md")


class HookRefusesTheEscapes(ProjectCase):
    """Part 2: an escape the word splitter or the name match did not see. Each copies a file that
    holds a fake secret into CLAUDE.md, and each is allowed before the fix."""

    refused = HookRefusesTheCopy.refused
    make = HookRefusesTheCopy.make

    @BACKSLASH_PATH
    def test_escaped_space(self):
        self.make("a b.txt")
        self.refused("cp a\\ b.txt CLAUDE.md")

    @BACKSLASH_PATH
    def test_escaped_quote(self):
        self.make("it's.txt")
        self.refused("cp it\\'s.txt CLAUDE.md")

    @BACKSLASH_PATH
    def test_backslash_in_the_command_name(self):
        self.make("ab.txt")
        self.refused("c\\p ab.txt CLAUDE.md")

    @BACKSLASH_PATH
    def test_backslash_in_the_instruction_file_name(self):
        self.make("ab.txt")
        self.refused("cp ab.txt CLAUDE.m\\d")

    def test_quoted_forms_of_the_same(self):
        self.make("a b.txt")
        self.refused("cp 'a b.txt' CLAUDE.md")
        self.refused('cp "a b.txt" CL"AUDE".md')

    def test_a_quoted_command_name_that_is_the_instruction_file_still_checks_the_copy(self):
        self.make("secret.txt")
        self.refused('CL"AUDE".md;cp secret.txt CLAUDE.md')
        self.refused("C''L''A''U''D''E.md; cp secret.txt CLAUDE.md")

    @BACKSLASH_PATH
    def test_a_clean_copy_is_still_allowed(self):
        self.write("a b.txt", "nothing secret here\n")
        r = self.hook("PreToolUse", {"tool_name": "Bash",
                                     "tool_input": {"command": "cp a\\ b.txt CLAUDE.md"}})
        self.assertEqual(r.returncode, 0)
        self.assertEqual(r.stdout.strip(), "")


class TokensUnit(unittest.TestCase):
    def test_default_splitting_is_unchanged(self):
        words = [w[0] for w in guard.Parsed("cp a\\ b.txt CLAUDE.md").words]
        self.assertEqual(words, ["cp", "a\\", "b.txt", "CLAUDE.md"])

    def test_escape_pass_joins_an_escaped_space_and_quote(self):
        words = [w[0] for w in guard.Parsed("cp a\\ b it\\'s CLAUDE.md", escapes=True).words]
        self.assertEqual(words, ["cp", "a\\ b", "it\\'s", "CLAUDE.md"])

    def test_escape_pass_still_splits_at_an_escaped_operator(self):
        words = [w[0] for w in guard.Parsed("cat s.txt\\>CLAUDE.md", escapes=True).words]
        self.assertEqual(words, ["cat", "s.txt\\", "CLAUDE.md"])


if __name__ == "__main__":
    unittest.main()
