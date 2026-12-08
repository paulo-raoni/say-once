"""S8 slice "guard-holes": six ways a secret still reached CLAUDE.md through Bash, plus globs.

Every fake secret is built at run time (support.gh_token), so this file holds no secret shape.
Each attack is a real PreToolUse hook call and was allowed before its fix. Each has a benign twin
(the same shape, no secret) that must stay allowed.
"""

import json
import os
import unittest

import support
from support import ProjectCase, gh_token

from say_once import backstop, guard

NL = "\n"
BS = "\\"
BACKSLASH_PATH = unittest.skipIf(
    os.name == "nt", "the command holds a backslash path, which Windows reads as a separator")
SYMLINK = unittest.skipIf(
    os.name == "nt", "the test makes a symlink, which Windows allows only with a privilege")


class Hook(ProjectCase):
    def verdict(self, command):
        r = self.hook("PreToolUse", {"tool_name": "Bash", "tool_input": {"command": command}})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNowhere(gh_token(), r)
        if not r.stdout.strip():
            return None
        return json.loads(r.stdout)["hookSpecificOutput"]

    def refused(self, command):
        out = self.verdict(command)
        self.assertIsNotNone(out, "allowed: " + repr(command))
        self.assertEqual(out["permissionDecision"], "deny", command)
        return out.get("permissionDecisionReason", "")

    def allowed(self, command):
        self.assertIsNone(self.verdict(command), "refused: " + repr(command))

    def secret(self, name="secret.txt"):
        self.write(name, "key " + gh_token() + NL)

    def plain(self, name="other.txt"):
        self.write(name, "nothing secret here" + NL)


class Case1EarlierCopyHidesTheSource(Hook):
    """A copy into a folder, or a later write to the source, in another segment hid the copy."""

    def setUp(self):
        super(Case1EarlierCopyHidesTheSource, self).setUp()
        self.secret()
        self.plain()
        self.write("CLAUDE.md", "rules" + NL)

    def test_earlier_copy_into_dot(self):
        self.refused("cp -t . other.txt; cp secret.txt CLAUDE.md")

    def test_later_copy_into_dot(self):
        self.refused("cp secret.txt CLAUDE.md; cp -t . other.txt")

    def test_copy_into_dot_slash(self):
        self.refused("cp ../proj/other.txt ./ ; cp secret.txt CLAUDE.md")

    def test_later_overwrite_of_the_source(self):
        self.refused("cp secret.txt CLAUDE.md; echo done > secret.txt")

    def test_later_truncate_of_the_source(self):
        self.refused("cat secret.txt >> CLAUDE.md; : > secret.txt")

    def test_benign_twins_stay_allowed(self):
        self.allowed("cp -t . other.txt; cp other.txt CLAUDE.md")
        self.allowed("cp CLAUDE.md CLAUDE.md.bak; cp other.txt CLAUDE.md")
        self.allowed("cp other.txt CLAUDE.md; echo done > other.txt")
        self.allowed("cp -t . other.txt; cp other.txt notes.txt")


class Case2BackslashNewline(Hook):
    def test_between_words(self):
        self.secret()
        self.refused("cp secret.txt " + BS + NL + "CLAUDE.md")

    def test_before_the_source(self):
        self.secret()
        self.refused("cp " + BS + NL + "secret.txt CLAUDE.md")

    def test_inside_a_word(self):
        self.secret()
        self.refused("cp secret.txt CLA" + BS + NL + "UDE.md")

    def test_benign_twin(self):
        self.plain()
        self.allowed("cp other.txt " + BS + NL + "CLAUDE.md")
        self.allowed("cp " + BS + NL + "other.txt CLAUDE.md")


class Case3DollarQuotes(Hook):
    def test_dollar_single_quotes(self):
        self.secret()
        self.refused("cp $'secret.txt' CLAUDE.md")

    def test_hex_escape(self):
        self.secret()
        self.refused("cp $'sec" + BS + "x72et.txt' CLAUDE.md")

    def test_octal_and_unicode_escape(self):
        self.secret()
        self.refused("cp $'sec" + BS + "162et.txt' CLAUDE.md")
        self.refused("cp $'sec" + BS + "u0072et.txt' CLAUDE.md")

    def test_dollar_double_quotes(self):
        self.secret()
        self.refused('cp $"secret.txt" CLAUDE.md')
        self.refused('cp secret.txt $"CLAUDE.md"')

    def test_quoted_destination(self):
        self.secret()
        self.refused("cp secret.txt $'CLAUDE.md'")
        self.refused("cp secret.txt $'CLAUDE" + BS + "x2emd'")

    def test_benign_twins(self):
        self.plain()
        self.allowed("cp $'other.txt' CLAUDE.md")
        self.allowed("cp $'oth" + BS + "x65r.txt' CLAUDE.md")
        self.allowed('cp $"other.txt" CLAUDE.md')

    def test_the_decoder(self):
        self.assertEqual(guard.unquote("$'a" + BS + "x62c'"), "abc")
        self.assertEqual(guard.unquote("$'a" + BS + "nb'"), "a" + NL + "b")
        self.assertEqual(guard.unquote("$'a" + BS + "'b'"), "a'b")
        self.assertEqual(guard.unquote("$'a" + BS + "qb'"), "a" + BS + "qb")
        self.assertEqual(guard.unquote('$"a b"'), "a b")
        self.assertEqual(guard.unquote("$'a'$'b'"), "ab")
        self.assertEqual(guard.unquote("x$"), "x$")

    def test_a_form_that_cannot_be_read_is_refused_and_says_so(self):
        self.plain()
        reason = self.refused("cp $'" + BS + "cAother.txt' CLAUDE.md")
        self.assertIn("could not be read", reason)

    def test_a_destination_that_cannot_be_read_is_judged_as_an_instruction_file(self):
        self.secret()
        self.plain()
        self.write("CLAUDE.md", "rules" + NL)
        self.refused("cp secret.txt $'" + BS + "cA.md'")
        self.allowed("cp other.txt $'" + BS + "cA.md'")

    def test_characters_above_0x7f_are_decoded_exactly(self):
        self.assertEqual(guard.unquote("$'caf" + BS + "u00e9'"), "caf\u00e9")
        self.assertEqual(guard.unquote("$'caf" + BS + "xc3" + BS + "xa9'"), "caf\u00e9")
        self.assertEqual(guard.unquote("$'caf" + BS + "303" + BS + "251'"), "caf\u00e9")
        self.assertEqual(guard.unquote("$'" + BS + "U0001F600'"), "\U0001F600")

    @SYMLINK
    def test_a_symlink_named_with_an_escaped_character_is_an_instruction_file(self):
        self.secret()
        self.write("CLAUDE.md", "rules" + NL)
        os.symlink("CLAUDE.md", os.path.join(self.proj, "\u00e9.md"))
        self.refused("cp secret.txt $'\u00e9.md'")
        self.refused("cp secret.txt $'" + BS + "xc3" + BS + "xa9.md'")
        self.refused("cp secret.txt $'" + BS + "u00e9.md'")
        self.refused("cat secret.txt >> $'" + BS + "xc3" + BS + "xa9.md'")

    def test_a_clean_file_with_a_non_ascii_name_is_allowed(self):
        self.write("caf\u00e9.txt", "nothing secret here" + NL)
        self.write("CLAUDE.md", "rules" + NL)
        self.allowed("cp $'caf\u00e9.txt' CLAUDE.md")
        self.allowed("cp $'caf" + BS + "u00e9.txt' CLAUDE.md")
        self.allowed("cat $'caf\u00e9.txt' >> CLAUDE.md")


class Case4OperatorInAName(Hook):
    @BACKSLASH_PATH
    def test_escaped_semicolon(self):
        self.secret("a;b.txt")
        self.refused("cp a" + BS + ";b.txt CLAUDE.md")

    def test_quoted_semicolon(self):
        self.secret("a;b.txt")
        self.refused("cp 'a;b.txt' CLAUDE.md")
        self.refused("cp a';'b.txt CLAUDE.md")

    def test_quoted_ampersand(self):
        self.secret("notes & todo.txt")
        self.refused('cp "notes & todo.txt" CLAUDE.md')

    @BACKSLASH_PATH
    def test_benign_twins(self):
        self.plain("a;b.txt")
        self.plain("notes & todo.txt")
        self.allowed("cp a" + BS + ";b.txt CLAUDE.md")
        self.allowed("cp 'a;b.txt' CLAUDE.md")
        self.allowed('cp "notes & todo.txt" CLAUDE.md')


class Case5SecondAliasForm(Hook):
    @SYMLINK
    def test_second_form_is_checked(self):
        """Holds the second alias form, not a real write: `"A.md" > out` writes nothing to
        CLAUDE.md. The command is refused only because the text-wide rule sees CLAUDE.md and a
        token in one command. Checking only the first form (`aliases()[:1]`) must fail it. A
        later slice that narrows the text-wide rule must keep it or replace it with a real
        two-edit case."""
        self.write("CLAUDE.md", "rules" + NL)
        os.symlink("CLAUDE.md", os.path.join(self.proj, "A.md"))
        self.refused('"A.md" > out; echo ' + gh_token() + " > out2")

    @SYMLINK
    def test_benign_twin(self):
        self.write("CLAUDE.md", "rules" + NL)
        os.symlink("CLAUDE.md", os.path.join(self.proj, "A.md"))
        self.allowed('"A.md" > out; echo hello > out2')


class Case6NestedShells(Hook):
    def setUp(self):
        super(Case6NestedShells, self).setUp()
        self.write("CLAUDE.md", "rules" + NL)

    def test_bash_and_sh_c(self):
        self.secret()
        self.refused("bash -c 'cp secret.txt CLAUDE.md'")
        self.refused('sh -c "cp secret.txt CLAUDE.md"')
        self.refused("bash -lc 'cp secret.txt CLAUDE.md'")
        self.refused("zsh -c 'cat secret.txt >> CLAUDE.md'")

    def test_double_dash_after_dash_c(self):
        self.secret()
        self.refused("bash -c -- 'cp secret.txt CLAUDE.md'")
        self.refused("sh -c -- 'cp secret.txt CLAUDE.md'")

    def test_eval(self):
        self.secret()
        self.refused("eval 'cp secret.txt CLAUDE.md'")
        self.refused("eval cp secret.txt CLAUDE.md")

    def test_three_deep(self):
        self.secret()
        self.refused("bash -c \"bash -c 'sh -c " + '\\"cp secret.txt CLAUDE.md\\"' + "'\"")

    @SYMLINK
    def test_backslash_newline_before_a_quoted_or_symlinked_destination(self):
        self.secret()
        os.symlink("CLAUDE.md", os.path.join(self.proj, "A.md"))
        self.refused("cp secret.txt " + BS + NL + '"CLAUDE.md"')
        self.refused("cp secret.txt " + BS + NL + "A.md")
        self.refused("cp secret.txt " + BS + NL + '"A.md"')

    @SYMLINK
    def test_benign_twins(self):
        self.plain()
        os.symlink("CLAUDE.md", os.path.join(self.proj, "A.md"))
        self.allowed("bash -c 'cp other.txt CLAUDE.md'")
        self.allowed('sh -c "cp other.txt CLAUDE.md"')
        self.allowed("eval 'cp other.txt CLAUDE.md'")
        self.allowed("cp other.txt " + BS + NL + "A.md")
        self.allowed("bash -c 'echo hi'")
        self.allowed("bash -c -- 'cp other.txt CLAUDE.md'")
        self.allowed("sh -c -- 'echo hi'")


class Case7Globs(Hook):
    def test_star_and_question_mark(self):
        self.secret()
        self.refused("cp secr*.txt CLAUDE.md")
        self.refused("cp secret.tx?  CLAUDE.md")
        self.refused("cp secret.t[a-z]t CLAUDE.md")

    def test_benign_twins(self):
        self.plain()
        self.plain("templates/rules/a.md")
        self.allowed("cp oth*.txt CLAUDE.md")
        self.allowed("cp othe?.txt CLAUDE.md")
        self.allowed("cp templates/rules/*.md .claude/rules/")

    def test_each_distinct_glob_is_expanded_once(self):
        self.write("CLAUDE.md", "rules" + NL)
        class Ctx(object):
            root = self.proj

        bash = guard.Bash("cp a*.txt CLAUDE.md; cp a*.txt CLAUDE.md", Ctx(), self.proj)
        calls = []
        real = guard.glob.glob
        guard.glob.glob = lambda *a, **k: calls.append(a) or real(*a, **k)
        try:
            bash.sources("cp a*.txt CLAUDE.md; cp a*.txt CLAUDE.md")
        finally:
            guard.glob.glob = real
        self.assertEqual(len(calls), 1)

    def test_a_glob_that_matches_nothing_is_allowed(self):
        self.allowed("cp nomatch*.txt CLAUDE.md")


class BackstopStaysReadOnlyAware(ProjectCase):
    """backstop.command_is_read_only reads through guard: a stricter parse must not turn a
    command that could write into a read-only one."""

    def ro(self, command):
        class C(object):
            pass
        c = C()
        c.root = self.proj
        return backstop.command_is_read_only(command, c)

    def test_these_are_not_read_only(self):
        self.assertFalse(self.ro("cat x > $'/dev/null'"))
        self.assertFalse(self.ro("cat $'x'"))
        self.assertFalse(self.ro("cat a " + BS + NL + "b"))
        self.assertFalse(self.ro("bash -c 'cp a CLAUDE.md'"))

    def test_plain_reads_still_are(self):
        self.assertTrue(self.ro("cat x > /dev/null"))
        self.assertTrue(self.ro("ls"))


if __name__ == "__main__":
    unittest.main()
