"""S7 lane hardening-3. Item 1: a block with a redacted reason matches the store. Item 2: a
command that names the store pipes only into readers. Item 3: what runs inside a substitution is
judged as a command. Each test failed before its fix, except the controls and the two marked as
passing on main."""

import json
import os
import shutil
import tempfile
import time
import unittest

import support
from support import ProjectCase, sync_off

from test_hooks import context

from say_once import guard
from say_once.main import Ctx

API_RULE = ("Never print the API key in logs", "CI injects it into every job")
PASSWORD_RULE = ("Keep the password out of the repo, use vault", "Audit found one last year")
MARK = "<!-- say-once:start -->"


class BlockCase(ProjectCase):
    def add_rule(self, text, why):
        r = self.cli("add", "--text", text, "--why", why, "--quote", "from the person",
                     "--by", "person")
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.split()[1]

    def printed_block(self):
        out = self.cli("block").stdout
        return out[out.index(MARK):]

    def apply_block(self):
        block = self.printed_block()
        self.write("CLAUDE.md", "# P\n\n" + block)
        return block

    def start(self):
        return context(self.hook("SessionStart", {"source": "startup"}))


class Item1RedactedReason(BlockCase):
    def test_api_key_rule_matches_after_apply(self):
        rule_id = self.add_rule(*API_RULE)
        self.assertIn("(why: [secret]", self.printed_block())  # the scenario runs
        self.apply_block()
        self.assertIn("already holds", self.cli("block").stdout)
        ctx = self.start()
        self.assertNotIn("Never print the API key", ctx)
        self.assertNotIn("differs from the store", ctx)
        self.assertNotIn(rule_id, ctx)

    def test_password_rule_matches_after_apply(self):
        self.add_rule(*PASSWORD_RULE)
        self.assertIn("[secret]", self.printed_block())
        self.apply_block()
        self.assertIn("already holds", self.cli("block").stdout)
        ctx = self.start()
        self.assertNotIn("Keep the password out", ctx)
        self.assertNotIn("differs from the store", ctx)

    def test_both_rules_and_a_later_add(self):
        sync_off(self)  # the person applies the printed block (SAY_ONCE_CLAUDE_MD=off)
        self.add_rule(*API_RULE)
        self.add_rule(*PASSWORD_RULE)
        self.apply_block()
        self.assertIn("already holds", self.cli("block").stdout)
        self.add_rule("Run the tests with make test", "the npm script is broken")
        self.assertIn("Replace the say-once block", self.cli("block").stdout)

    def test_forget_a_rule_left_out_of_the_block_prints_the_report(self):
        sync_off(self)  # the person applies the printed block (SAY_ONCE_CLAUDE_MD=off)
        rule_id = self.add_rule(*API_RULE)
        path = os.path.join(self.proj, ".say-once", "rules", rule_id + ".json")
        with open(path) as f:
            rec = json.load(f)
        rec["said_at"] = "2020-01-01T00:00:00Z"
        with open(path, "w") as f:
            json.dump(rec, f)
        self.assertIn("(why: [secret]", self.printed_block())
        self.apply_block()
        for i in range(25):  # written straight to the store: 25 `add` calls cost 2 s
            newer = dict(rec, id="r20261201-%06x" % i, text="Rule number %02d is about layout" % i,
                         why="the person asked", said_at="2026-12-01T10:%02d:00Z" % i)
            with open(os.path.join(os.path.dirname(path), newer["id"] + ".json"), "w") as f:
                json.dump(newer, f)
        self.assertIn("Not in CLAUDE.md", self.cli("block").stdout)
        self.assertIn(rule_id, self.cli("block").stdout)
        out = self.cli("forget", rule_id).stdout
        self.assertIn("retired", out)
        self.assertIn(MARK, out)

    def test_hand_edited_reason_is_written_back(self):
        self.add_rule(*API_RULE)
        path = os.path.join(self.proj, "CLAUDE.md")
        with open(path, encoding="utf-8") as f:
            written = f.read()
        self.assertIn("(why: [secret] injects", written)
        with open(path, "w", encoding="utf-8") as f:
            f.write(written.replace("(why: [secret] injects", "(why: [secret] reads"))
        self.start()
        with open(path, encoding="utf-8") as f:
            self.assertEqual(f.read(), written)

    def test_hand_edited_reason_still_differs(self):
        """Passes on main by design: a hand edit cannot hide behind [secret]."""
        sync_off(self)  # a hand edit is reported, not rewritten, only with the opt-out
        rule_id = self.add_rule(*API_RULE)
        self.apply_block()
        block = self.printed_block()
        self.write("CLAUDE.md", "# P\n\n" + block.replace("(why: [secret] injects",
                                                            "(why: [secret] reads"))
        self.assertIn("Replace the say-once block", self.cli("block").stdout)
        self.assertIn(rule_id, self.start())
        self.write("CLAUDE.md", "# P\n\n" + block.replace("in logs", "in [secret]"))
        self.assertIn("Replace the say-once block", self.cli("block").stdout)


class Item4Note(BlockCase):
    def test_block_with_marks_says_they_are_deliberate(self):
        self.add_rule(*API_RULE)
        out = self.cli("block").stdout
        self.assertIn("marks in this block are deliberate", out)
        self.assertLess(out.index("deliberate"), out.index(MARK))
        self.apply_block()
        self.assertIn("deliberate", self.cli("block").stdout)

    def test_block_without_marks_has_no_note(self):
        self.add_rule("Run the tests with make test", "the npm script is broken")
        self.assertNotIn("deliberate", self.cli("block").stdout)


class Item1ScrubAlone(unittest.TestCase):
    """The line scrubbed alone equals its line inside the printed block (the two task rules)."""

    def test_line_alone_equals_line_in_block(self):
        import tempfile
        from say_once import store
        root = tempfile.mkdtemp(prefix="say-once-h3-")
        try:
            rules = []
            for n, (text, why) in enumerate((API_RULE, PASSWORD_RULE)):
                rules.append({"text": text, "why": why, "said_by": "person",
                              "said_by_name": "", "said_at": "2026-12-0%dT10:00:00Z" % (n + 1),
                              "status": "active", "scope": {"global": True}, "id": "r%d" % n})
            lines = [store.rule_line(r) for r in rules]
            block = store.printed_block(root, rules)
            for line in lines:
                alone = store.printed(line, root)
                self.assertIn("[secret]", alone)
                self.assertNotEqual(alone, line)
                self.assertIn(alone, block.splitlines())
        finally:
            import shutil
            shutil.rmtree(root, ignore_errors=True)


class GuardCase(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="say-once-h3g-")
        self.ctx = Ctx(self.root, None, support.UUID, None)
        self.addCleanup(shutil.rmtree, self.root, True)

    def bash(self, command):
        ans = guard.on_PreToolUse({"tool_name": "Bash", "tool_input": {"command": command}},
                                  self.ctx)
        return (ans or {}).get("deny")

    def assertRefused(self, cmds):
        for cmd in cmds:
            with self.subTest(cmd=cmd):
                self.assertEqual(self.bash(cmd), guard.STORE_REFUSAL)

    def assertAllowed(self, cmds):
        for cmd in cmds:
            with self.subTest(cmd=cmd):
                self.assertIsNone(self.bash(cmd))


class Item2Pipes(GuardCase):
    def test_pipes_and_xargs_into_a_writer_are_refused(self):
        self.assertRefused([
            "find .say-once -type f | xargs rm",
            "ls .say-once/rules | xargs -I{} rm .say-once/rules/{}",
            "find .say-once -print0 | xargs -0 rm",
            "grep -rl x .say-once | xargs sed -i s/a/b/",
            "echo .say-once | xargs rm -rf",
            "ls .say-once/rules |& xargs rm",
            "ls .say-once/rules 2>&1 | xargs rm",
            "find .say-once -type f | while read f; do rm \"$f\"; done",
            "cat .say-once/rules/a.json | sh",
            "find .say-once | xargs /bin/rm",
            "ls .say-once | env xargs rm",
            "ls .say-once | xargs $X",
            "ls .say-once |\n xargs rm",
            "ls .say-once | (xargs rm)",
            "(xargs rm < list; ls .say-once)",
            "xargs rm < list; ls .say-once",
            "xargs -a list rm; ls .say-once",
            "ls '.say'-once | xargs rm",
            "cat .say-once/rules/a.json | tee .say-once/rules/b.json",
            "cat .say-once/rules/a.json | awk 1",
            "ls .say-once | xargs -x rm",
            "ls .say-once | xargs -i rm",
        ])

    def test_findings_five_and_six(self):
        self.assertRefused([
            "ls .say-once/rules | sort -o .say-once/rules/a.json",
            "ls .say-once/rules | sort --output=.say-once/rules/a.json",
            "ls .say-once/rules | sort -T /x",
            "ls .say-once/rules | sort --compress-program=sh",
            "find .say-once -name '*.json' | sort | xargs -n2 uniq",
            "ls .say-once | uniq",
            "find .say-once -name '*.json' | xargs python3 -m json.tool",
            "export LESSOPEN='|rm -f .say-once/rules/a.json; cat %s'; "
            "find .say-once -type f | xargs less",
            "ls .say-once | less",
            "ls .say-once | grep x <(rm -rf .say-once)",
            "ls .say-once | cat <(rm -rf .say-once)",
            "ls .say-once | wc -l >(rm -rf .say-once)",
        ])

    def test_controls_stay_allowed(self):
        self.assertAllowed([
            "find .say-once -type f | wc -l",
            "find .say-once -name '*.json' | xargs grep -l npm",
            "cat .say-once/rules/a.json | jq .",
            "cat .say-once/rules/a.json | python3 -m json.tool",
            "ls .say-once/rules | sort | head -5",
            "ls .say-once/rules | sort -nr -k 2 -t , | head -5",
            "ls .say-once/rules | xargs -n1 basename",
            "grep -E 'a|b' .say-once/rules/a.json",
            "ls .say-once || rm -rf build",
            "find . -name '*.pyc' | xargs rm",
            "say-once list | grep npm",
            "echo r20260101-abcdef | xargs say-once forget",
            "ls .say-once >| out.txt",
            "git log -- .say-once | head",
            "grep -rn npm .say-once/rules | cut -d: -f1 | sort -u",
            "find .say-once -type f | xargs -r cat | jq -s length",
            "du -sh .say-once | cut -f1",
            "grep -c '^$' .say-once/rules/a.json",
            "ls .say-once | xargs",
            "ls .say-once | /usr/bin/wc -l",
        ])

    def test_accepted_costs_are_refused(self):
        self.assertRefused([
            "ls .say-once/rules | sed s/.json//",
            "find .say-once -type f | while read f; do cat \"$f\"; done",
            "git status --short .say-once | awk '{print $2}'",
            "grep -rl foo . --exclude-dir=.say-once | xargs sed -i s/foo/bar/",
            "ls .say-once | xargs --max-args=1 basename",
        ])

    def test_splitter_keeps_its_old_answers(self):
        cmd = "a | b || c |& d >| e; f & g\nh"
        self.assertEqual(guard._quote_aware_segments(cmd),
                         ["a ", " b ", "", " c ", "", " d >", " e", " f ", " g", "h"])
        pairs = guard._quote_aware_segments(cmd, with_pipes=True)
        self.assertEqual([p for _, p in pairs],
                         [False, True, False, False, True, False, False, False])
        self.assertEqual([t.strip() for t, _ in pairs],
                         ["a", "b", "", "c", "d >| e", "f", "g", "h"])


class Revision3(GuardCase):
    def test_everyday_store_reads_with_parens_stay_allowed(self):
        self.assertAllowed([
            "jq -r '.[] | select(.status == \"active\") | .text' .say-once/rules/*.json",
            "grep -E '(npm|yarn)' .say-once/rules/a.json",
            'echo "Rules: $(ls .say-once/rules | wc -l)"',
            "git log --format='%h (%an)' -- .say-once | head",
        ])

    def test_a_commit_message_that_quotes_a_find_is_refused(self):
        """Accepted cost: the message of main's 05c0e4d (quoted here, no git needed) holds `rm -rf $(echo .say-once)` in prose."""
        msg = ("fix(guard): refuse store writes through find in its obfuscated forms\n\n"
               "`find .say-once` with brace expansion, a quoted action, or the path given through a "
               "command substitution was let through. The store name also ends at a backtick or "
               "`)`, which closes `rm -rf $(echo .say-once)` too. Read-only finds such as "
               "`-exec cat {} \\;` stay allowed.")
        self.assertIn(".say-once", msg)
        self.assertRefused(["git commit -m \"$(cat <<'EOF'\n%s\nEOF\n)\"" % msg])

    def test_a_pipeline_after_a_heredoc_or_a_comment_is_judged(self):
        self.assertRefused([
            "cat <<'EOF'\nit's\nEOF\nfind .say-once | xargs rm",
            "# it's a comment\nfind .say-once -type f | xargs rm",
            "# don't worry\nls .say-once |& xargs rm",
            "# it's fine\ncat .say-once/rules/a.json | sh",
            "# it's fine\nxargs rm < list; ls .say-once",
            "ls .say-once | xargs rm  # it's",
        ])

    def test_a_comment_does_not_refuse_a_reader(self):
        self.assertAllowed(["# it's fine\nls .say-once | wc -l",
                            "cat <<'EOF'\nit's\nEOF\nfind .say-once | wc -l"])

    def test_the_scan_costs_nothing_on_other_commands(self):
        body = "".join("    x%d = f(g(h(%d)))  # (a (b\n" % (i, i) for i in range(2000))
        plain = "cat > app.py <<'EOF'\n" + body + "EOF\n"
        named = plain + "ls .say-once | wc -l\n"
        unquoted = named.replace("<<'EOF'", "<<EOF")  # its body is scanned, not skipped
        slack = 2 if os.environ.get("CI") else 1  # shared CI runners are slower
        for cmd, limit in ((plain, 0.5 * slack), (named, 1.0 * slack), (unquoted, 1.0 * slack)):
            start = time.time()
            self.bash(cmd)
            took = time.time() - start
            self.assertLess(took, limit, "guard took %.2f s" % took)

    def test_a_fake_heredoc_marker_or_a_lone_backtick_hides_nothing(self):
        self.assertRefused([
            "sh <<'EOF'\n$(rm -rf .say-once)\nEOF",
            "cat <<'EOF' > run\ncat $(rm -rf .say-once)\nEOF\nsh run",
            "echo \"<<'EOF'\"\necho $(touch .say-once/pwned)",
            "# see <<'EOF' below\necho $(touch .say-once/pwned)",
            "git commit -m \"docs: prefer <<'EOF' heredocs\"\necho $(touch .say-once/pwned)",
            "echo \"<<'EOF'\"\n(rm -rf .say-once)",
            "echo '`' ; echo `touch .say-once/x`",
            "echo '`' ; echo `rm -rf .say-once`",
            "printf '```\\n'; echo `touch .say-once/x`",
            "echo $(rm -rf .say\\\n-once)",
        ])

    def test_an_unclosed_opener_is_judged_once(self):
        self.assertEqual(len(guard._substitutions("( " * 500 + "ls .say-once")), 1)
        self.assertRefused(["ls .say-once; (rm -rf .say-once"])


class Item3Substitutions(GuardCase):
    def test_a_writer_inside_a_substitution_is_refused(self):
        self.assertRefused([
            "cat $(rm -rf .say-once)",
            "echo `rm -rf .say-once`",
            "ls .say-once $(rm -rf .say-once) | wc -l",
            "cat .say-once/rules/a.json > >(sh)",
            "echo $(echo $(rm -rf .say-once))",
            "echo '$(rm -rf .say-once)'",  # accepted cost: quotes are not trusted
            "(rm -rf .say-once)",
            "( rm -rf .say-once )",
            "$( (rm -rf .say-once) )",
            "echo $(echo ')'; rm -rf .say-once)",
            'echo "$(find .say-once -delete)"',
        ])

    def test_a_reading_substitution_stays_allowed(self):
        self.assertAllowed([
            "git commit -m \"$(cat <<'EOF'\nfix(guard): .say-once pipes\nEOF\n)\"",
            "echo $(ls .say-once)",
            "cd $(git rev-parse --show-toplevel)",
        ])

    def test_an_apostrophe_does_not_hide_a_substitution(self):
        self.assertRefused([
            "git commit -m \"$(cat <<'EOF'\nfix: it's done\nEOF\n)\"; cat $(rm -rf .say-once)",
            "git commit -m \"$(cat <<'EOF'\nfix: it's done\nEOF\n)\" && echo `rm -rf .say-once`",
            "cat <<'EOF'\ndon't\nEOF\ncat $(rm -rf .say-once)",
            "cat <<EOF\ndon't\nEOF\ncat $(rm -rf .say-once)",
            "# it's a comment\ncat $(rm -rf .say-once)",
        ])

    def test_conventional_commit_messages_stay_allowed(self):
        for msg in ("fix(guard): judge pipe targets (and xargs)",
                    "docs: it's the README, don't panic",
                    "feat(store): add `printed` for the block (see issue 12)",
                    "chore: bump deps\n\nWhy: the old ones (v1.2) had a bug; it's fixed.",
                    "fix: handle $HOME and .say-once/ paths in the docs"):
            cmd = "git commit -m \"$(cat <<'EOF'\n%s\nEOF\n)\"" % msg
            with self.subTest(msg=msg):
                self.assertIsNone(self.bash(cmd))

    def test_instruction_file_write_inside_a_substitution(self):
        self.assertIsNotNone(self.bash("echo $(echo $(printenv) >> CLAUDE.md)"))


if __name__ == "__main__":
    unittest.main()
