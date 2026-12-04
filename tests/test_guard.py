"""The guard in-process: what it refuses and what it lets through."""

import os
import shutil
import tempfile
import unittest

import support
from support import UUID

from say_once import guard
from say_once.main import Ctx


class GuardCase(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="say-once-guard-")
        self.ctx = Ctx(self.root, None, UUID, None)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def pre(self, tool, tool_input):
        ans = guard.on_PreToolUse({"tool_name": tool, "tool_input": tool_input}, self.ctx)
        return (ans or {}).get("deny")

    def bash(self, command):
        return self.pre("Bash", {"command": command})


class Store(GuardCase):
    def test_attack10_store_is_read_only(self):
        store = os.path.join(self.root, ".say-once", "rules", "x.json")
        for tool, ti in (("Edit", {"file_path": store, "old_string": "a", "new_string": "b"}),
                         ("Write", {"file_path": ".say-once/rules/x.json", "content": "{}"}),
                         ("MultiEdit", {"file_path": store, "edits": []}),
                         ("NotebookEdit", {"notebook_path": ".say-once/x.ipynb"})):
            with self.subTest(tool=tool):
                self.assertEqual(self.pre(tool, ti), guard.STORE_REFUSAL)
        for cmd in ("echo '{}' > .say-once/rules/x.json", "cat x >> ./.say-once/rules/y.json",
                    "echo x | tee .say-once/rules/x.json", "echo x | tee -a .say-once/a",
                    "sed -i 's/a/b/' .say-once/rules/x.json",
                    "sed -i.bak -e 's/a/b/' .say-once/rules/x.json"):
            with self.subTest(cmd=cmd):
                self.assertEqual(self.bash(cmd), guard.STORE_REFUSAL)

    def test_reads_are_allowed(self):
        for cmd in ("cat .say-once/rules/x.json", "ls .say-once", "say-once list",
                    "sed -n 1p .say-once/rules/x.json", "grep -r make .say-once > /tmp/out"):
            with self.subTest(cmd=cmd):
                self.assertIsNone(self.bash(cmd))
        self.assertIsNone(self.pre("Write", {"file_path": "CLAUDE.md",
                                             "content": "# Rules\n- use make\n"}))


class SecretsIntoInstructions(GuardCase):
    def test_attack10_secret_into_claude_md(self):
        for name, value, needle in support.tokens():
            cases = [
                ("Write", {"file_path": os.path.join(self.root, "CLAUDE.md"),
                           "content": "key " + value}),
                ("Edit", {"file_path": "CLAUDE.md", "old_string": "a", "new_string": value}),
                ("MultiEdit", {"file_path": "CLAUDE.local.md",
                               "edits": [{"old_string": "a", "new_string": "ok"},
                                         {"old_string": "b", "new_string": value}]}),
                ("Write", {"file_path": ".claude/rules/api.md", "content": value}),
                ("Bash", {"command": "cat >> CLAUDE.md <<'EOF'\nkey " + value + "\nEOF"}),
            ]
            for tool, ti in cases:
                with self.subTest(shape=name, tool=tool):
                    reason = self.pre(tool, ti)
                    self.assertIn("secret", reason or "")
                    self.assertNotIn(needle, reason)

    def test_env_value_into_claude_md(self):
        with open(os.path.join(self.root, ".env"), "w") as f:
            f.write("API_TOKEN=guard-env-val-33\n")
        reason = self.pre("Edit", {"file_path": "CLAUDE.md", "old_string": "a",
                                   "new_string": "token guard-env-val-33"})
        self.assertIn(".env value", reason or "")
        self.assertNotIn("guard-env-val-33", reason)

    def test_env_rule_in_claude_md_edits(self):
        """Item 8: harmless .env values do not block CLAUDE.md edits; others still do."""
        with open(os.path.join(self.root, ".env"), "w") as f:
            f.write("NODE_ENV=production\nPORT=3000\nADMIN_CODE=letmein2024\nSESSION_NAME=x\n")
        ok = "- Never deploy to production on Fridays; the app listens on 3000."
        self.assertIsNone(self.pre("Edit", {"file_path": "CLAUDE.md", "old_string": "a",
                                            "new_string": ok}))
        reason = self.pre("Edit", {"file_path": "CLAUDE.md", "old_string": "a",
                                   "new_string": "admin code letmein2024"})
        self.assertIn(".env value", reason or "")
        self.assertNotIn("letmein2024", reason)

    def test_flags_do_not_block_edits(self):
        """Revision 5 item 8: the owner's harmless values never refuse a CLAUDE.md edit."""
        with open(os.path.join(self.root, ".env"), "w") as f:
            f.write("SESSION_SECURE=true\nAUTH_ENABLED=1\n")
        for text in ("Keep strict mode true in tsconfig", "construe it", "Step 1: run make",
                     "Use Node 18.1 for builds"):
            with self.subTest(text=text):
                self.assertIsNone(self.pre("Edit", {"file_path": "CLAUDE.md", "old_string": "a",
                                                    "new_string": text}))

    def test_glued_names_refused(self):
        """Revision 6 item 1: a glued-name .env value is refused in a CLAUDE.md edit."""
        env, values = support.glued_env()
        with open(os.path.join(self.root, ".env"), "w") as f:
            f.write(env)
        for key, value in values.items():
            with self.subTest(key=key):
                reason = self.pre("Edit", {"file_path": "CLAUDE.md", "old_string": "a",
                                           "new_string": "use " + value})
                self.assertIn(".env value", reason or "")
                self.assertNotIn(value, reason)
        for text in ("monkey: banana", "the tokenizer is fast"):
            self.assertIsNone(self.pre("Edit", {"file_path": "CLAUDE.md", "old_string": "a",
                                                "new_string": text}))

    def test_state_sentences_allowed(self):
        """Revision 6 item 2."""
        for text in support.STATE_SENTENCES:
            with self.subTest(text=text):
                self.assertIsNone(self.pre("Edit", {"file_path": "CLAUDE.md", "old_string": "a",
                                                    "new_string": text}))

    def test_other_files_untouched(self):
        self.assertIsNone(self.pre("Write", {"file_path": "src/a.py",
                                             "content": support.gh_token()}))


class Phrasings(GuardCase):
    def test_phrasings_into_claude_md(self):
        for name, text, needle in support.phrasing_cases() + support.verb_cases():
            with self.subTest(case=name):
                for tool, ti in (
                        ("Write", {"file_path": "CLAUDE.md", "content": text}),
                        ("Edit", {"file_path": ".claude/rules/a.md", "old_string": "x",
                                  "new_string": text})):
                    reason = self.pre(tool, ti)
                    self.assertIn("secret", reason or "")
                    self.assertNotIn(needle, reason)


class BashIntoInstructions(GuardCase):
    """Review findings 4 and 7: the Bash guard is as strong as the Write/Edit guard."""

    KEY = "aB3dE5gH7jK9mN1pQ2rS4tU6vW8xY0z"  # 31 mixed-case characters, no shape of its own

    def test_entropy_in_heredoc(self):
        reason = self.bash("cat >> CLAUDE.md <<'EOF'\nstaging key " + self.KEY + "\nEOF")
        self.assertIn("secret", reason or "")
        self.assertNotIn(self.KEY, reason)

    def test_phrasings_in_heredoc(self):
        for name, text, needle in support.phrasing_cases():
            with self.subTest(case=name):
                reason = self.bash("cat >> CLAUDE.md <<'EOF'\n" + text + "\nEOF")
                self.assertIn("secret", reason or "")
                self.assertNotIn(needle, reason)

    def test_secret_sources_refused(self):
        for cmd in ("cat .env >> CLAUDE.md", "cat apps/api/.env.local >> CLAUDE.local.md",
                    "cp .env CLAUDE.md", "cp .envrc .claude/rules/env.md",
                    "printf '%s' \"$API_TOKEN\" >> CLAUDE.md",
                    "echo ${DB_PASSWORD} >> .claude/rules/db.md",
                    "echo \"token: $TOKEN\" | tee -a CLAUDE.md"):
            with self.subTest(cmd=cmd):
                self.assertIsNotNone(self.bash(cmd))

    def test_secret_source_forms_refused(self):
        """Revision 5 item 4: coarse rule, one test per form."""
        for cmd in ("cat .env* >> CLAUDE.md", "cat ?env >> CLAUDE.md", "cat .e''nv >> CLAUDE.md",
                    'cat ".env" > CLAUDE.local.md', "cat [.]env >> CLAUDE.md",
                    "printenv API_TOKEN >> CLAUDE.md", "env | grep TOKEN >> CLAUDE.md",
                    "cat `echo .e``nv` >> CLAUDE.md", "echo $(cat x) >> CLAUDE.md",
                    "echo `whoami` | tee -a .claude/rules/a.md",
                    "sed -i \"s/x/$Y/\" CLAUDE.md",
                    "python3 -c \"import os; open('CLAUDE.md','a').write(os.environ['T'])\"",
                    "python3 -c \"open('CLAUDE.md','a').write(open('.env').read())\"",
                    "node -e \"require('fs').appendFileSync('CLAUDE.md', process.env.T)\"",
                    "cat >> CLAUDE.md <<'EOF'\nThe token is in .env as API_TOKEN.\nEOF"):
            with self.subTest(cmd=cmd):
                self.assertIsNotNone(self.bash(cmd))

    def test_ordinary_commands_allowed(self):
        sha = "0123456789abcdef0123456789abcdef01234567"
        for cmd in ("git diff " + sha + " -- CLAUDE.md", "git log --oneline -- CLAUDE.md",
                    "grep -n make CLAUDE.md", "cat CLAUDE.md",
                    "echo '- use make test' >> CLAUDE.md",
                    "git show 123e4567-e89b-42d3-a456-426614174000 CLAUDE.md",
                    "grep \"$PATTERN\" CLAUDE.md", "cat .env.example",
                    "cat .env | wc -l", "echo $HOME"):
            with self.subTest(cmd=cmd):
                self.assertIsNone(self.bash(cmd))


class BashIntoStore(GuardCase):
    def test_store_writers_refused(self):
        for cmd in ("cp /tmp/x.json .say-once/rules/x.json", "mv a.json ./.say-once/rules/",
                    "ln -s /tmp/x .say-once/rules/x.json", "rm -rf .say-once",
                    "rm .say-once/rules/r20261204-abcdef.json",
                    "dd if=/tmp/x of=.say-once/rules/x.json",
                    "install -m 644 x.json .say-once/rules/", "rsync -a x/ .say-once/",
                    "cd .say-once/rules && echo x > a.json", "cd ./.say-once",
                    "python3 -c \"open('.say-once/rules/a.json','w').write('x')\"",
                    "node -e \"require('fs').writeFileSync('.say-once/x','y')\"",
                    "perl -e 'open F, \">.say-once/x\"'", "sudo cp x .say-once/rules/"):
            with self.subTest(cmd=cmd):
                self.assertEqual(self.bash(cmd), guard.STORE_REFUSAL)

    def test_more_store_writer_forms(self):
        """Revision 5 item 7: one test per form."""
        for cmd in ("sudo -u x rm -rf .say-once", "sudo -n rm .say-once/rules/a.json",
                    "\\rm -rf .say-once", "command rm -rf .say-once",
                    "bash -c 'rm -rf .say-once'", "sh -c \"echo x > .say-once/rules/a.json\"",
                    "find .say-once -delete", "find . -path './.say-once/*' -exec rm {} +",
                    "truncate -s 0 .say-once/rules/a.json", "unlink .say-once/rules/a.json",
                    "touch .say-once/rules/a.json", "git checkout -- .say-once",
                    "git restore .say-once/rules", "git clean -fdx .say-once",
                    "D=.say-once; rm -rf $D", "D=.say-once && mv x ${D}/rules/"):
            with self.subTest(cmd=cmd):
                self.assertEqual(self.bash(cmd), guard.STORE_REFUSAL)

    def test_store_readers_allowed(self):
        for cmd in ("cat .say-once/rules/x.json", "ls .say-once", "git add .say-once",
                    "say-once add --text 'see .say-once/' --quote q --by person",
                    "python3 -m json.tool < x.json", "cp a b", "rm -rf build",
                    "find .say-once -name '*.json'", "git log -- .say-once", "git diff .say-once",
                    "rm -rf $TMPDIR/x", "bash -c 'ls'"):
            with self.subTest(cmd=cmd):
                self.assertIsNone(self.bash(cmd))


if __name__ == "__main__":
    unittest.main()
