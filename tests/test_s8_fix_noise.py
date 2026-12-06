"""S8 fix lane: a read with `2>/dev/null` is not a write, and the line-guard refusal is true."""

import os
import unittest

from support import NO_GIT, HAS_GIT

from say_once import scope
from test_scope import ScopeCase
from test_written_rules import PUBLISH, Base

SENTENCE = ("This call may drop or change that line. Use Edit: an Edit that keeps the line "
            "goes through.")


class DevNull(unittest.TestCase):
    def kinds(self, cmd):
        return [(k, r) for k, r, _ in scope.bash_touches(cmd, "/p", "/p")]

    def test_reads_stay_reads(self):
        self.assertEqual(self.kinds("grep -rn x src 2>/dev/null"), [("read", [])])
        self.assertEqual(self.kinds("grep -rn x src &>/dev/null"), [("read", [])])
        self.assertEqual(self.kinds("ls src >/dev/null 2>&1"), [("read", [])])

    def test_real_writes_stay_writes(self):
        for cmd in ("grep x f > out 2>/dev/null", "cat f 2>/dev/null > src/a.js",
                    "echo k 2>&1 > src/a.js", "npm test > src/out.txt",
                    "grep x src > ./dev/null", "sed -i s/a/b/ src/a.js 2>/dev/null",
                    "find src -delete 2>/dev/null", "git checkout -- src 2>/dev/null",
                    "grep x src 2>/dev/null; echo k > src/a.js",
                    "say-once list 2>/dev/null > src/out"):
            self.assertIn("write", [k for k, _ in self.kinds(cmd)], cmd)

    def test_only_the_exact_device(self):
        self.assertEqual(self.kinds("grep x src > /dev/null/../../p/src/a.js")[0][0], "write")


class Hook(ScopeCase):
    def test_read_with_dev_null_gets_context_no_deny(self):
        self.write("src/a.js", "x\n")
        self.rule(paths=["src/**"])
        out = self.pre("Bash", command="grep -rn x src 2>/dev/null")
        self.assertNotIn("permissionDecision", out)
        self.assertIn("validate_payload", out.get("additionalContext", ""))

    def test_write_after_dev_null_is_refused_once(self):
        self.rule(paths=["src/**"])
        cmd = "cat f 2>/dev/null > src/a.js"
        self.assertEqual(self.pre("Bash", command=cmd)["permissionDecision"], "deny")
        self.assertEqual(self.pre("Bash", command=cmd), {})

    def test_attacks_refused(self):
        for cmd in ("grep x f > out 2>/dev/null > src/a.js", "echo k 2>&1 > src/a.js",
                    "npm test > src/out.txt"):
            self.rule(paths=["src/**"])
            out = self.pre("Bash", command=cmd)
            self.assertEqual(out.get("permissionDecision"), "deny", cmd)
            self.tearDown()
            self.setUp()


class Refusal(Base):
    def blocked(self):
        self.claude("# Rules\n\n" + PUBLISH)
        self.block()
        return self.wid()

    def deny(self, command):
        out = self.pre(command)
        self.assertEqual(out.get("permissionDecision"), "deny", command)
        return out["permissionDecisionReason"]

    def test_wording_pinned(self):
        wid = self.blocked()
        reason = self.deny("printf 'x\\n' >> CLAUDE.md")
        self.assertIn(SENTENCE, reason)
        self.assertIn("/say-once:unblock " + wid, reason)
        self.assertIn(wid, reason)
        self.assertNotIn("can change that line", reason)

    def test_edit_message_same(self):
        self.blocked()
        out = self.tool_pre("Edit", file_path=os.path.join(self.proj, "CLAUDE.md"),
                            old_string="Never run `npm publish` by hand.", new_string="x")
        self.assertIn(SENTENCE, out["permissionDecisionReason"])

    def test_appends_and_truncation_still_refused(self):
        self.blocked()
        for cmd in ("> CLAUDE.md", "tee CLAUDE.md </dev/null", "printf x >> CLAUDE.md",
                    "cat >> CLAUDE.md <<'EOF'\nnew rule\nEOF",
                    "sed -i 's/publish/x/' CLAUDE.md; printf 'a\\n' >> CLAUDE.md"):
            self.deny(cmd)

    @unittest.skipIf(NO_GIT or not HAS_GIT, "needs git")
    def test_no_final_newline_append_refused(self):
        self.claude("# Rules\n\n- Never run `npm publish` by hand.")
        self.block()
        self.deny("printf ' (CI only)' >> CLAUDE.md")

    def test_symlink_append_refused(self):
        self.blocked()
        os.symlink("CLAUDE.md", os.path.join(self.proj, "link.md"))
        self.deny("printf 'x\\n' >> link.md")


if __name__ == "__main__":
    unittest.main()
