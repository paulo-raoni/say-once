"""S7 lane hardening-2: one class per item. Each test failed before its fix."""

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
        self.root = tempfile.mkdtemp(prefix="say-once-h2-")
        self.ctx = Ctx(self.root, None, UUID, None)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def bash(self, command):
        ans = guard.on_PreToolUse({"tool_name": "Bash", "tool_input": {"command": command}},
                                  self.ctx)
        return (ans or {}).get("deny")


class Item1BracketClasses(GuardCase):
    def test_classes_are_refused_where_env_is(self):
        self.assertTrue(self.bash("cat .env >> CLAUDE.md"))
        for form in (".[ef]nv", ".[!x]nv", ".[^x]nv", ".[[:alpha:]]nv", ".[]e]nv", ".[a-z]nv"):
            with self.subTest(form=form):
                self.assertTrue(self.bash("cat %s >> CLAUDE.md" % form))

    def test_controls_allowed(self):
        for cmd in ("cat docs/[a-z]*.md >> CLAUDE.md",
                    "cat .*v >> CLAUDE.md", "cat .*[v] >> CLAUDE.md",
                    "echo '- [ ] todo, see [x]' >> CLAUDE.md"):
            with self.subTest(cmd=cmd):
                self.assertIsNone(self.bash(cmd))


class Item2StoreThroughFind(GuardCase):
    def test_denied(self):
        for cmd in ("find .say-once -{delete,true}",
                    "find .say-once -exec rm {} \\;",
                    "find .say-once '-exec' rm {} \\;",
                    'find .say-once "-delete"',
                    "find .say-once -ex\\\nec rm {} \\;",
                    "find .say-once -de\\\nlete",
                    "find .say-once \\\n-exec rm {} \\;",
                    "find `echo .say-once` -exec rm {} \\;",
                    "find $(echo .say-once) -exec rm {} \\;",
                    "find $(echo .say-once) -delete",
                    "rm -rf `echo .say-once`",
                    "rm -rf $(echo .say-once)",
                    "find .say-once -{{{{{delete,true},true},true},true},true}",
                    "find .say-once -{%s,delete}" % ",".join(["true"] * 70),
                    "find .say-once $'-delete'",
                    'find .say-once $"-delete"',
                    "find .say-$'once' -delete",
                    "find .say-o{{{{{nce,x},y},z},w},v} -delete",
                    "find .say-o{x,%s,nce} -delete" % ",".join(["y"] * 70),
                    "find .say$'-once' -delete", 'find .say$"-once" -delete',
                    "find .sa$'y-once' -delete", "find .$'say-once' -delete",
                    "find .say{{{{{-,x},y},z},w},v}once -delete",
                    "find .s{{{{{a,x},y},z},w},v}y-once -delete",
                    "find .{{{{{say,x},y},z},w},v}-once -delete",
                    "find .say{x,%s,-}once -delete" % ",".join(["y"] * 70),
                    "find .s{x,%s,a}y-once -delete" % ",".join(["y"] * 70),
                    # The class, not only the store: any find with a write action and a word
                    # that cannot be resolved is refused, whatever its path.
                    "find . -name $'*.py' -delete", 'find . -name $"*.log" -delete',
                    "find /tmp/x -name '*.o' -exec rm {} + -name $'a'",
                    "find . -{{{{{delete,true},true},true},true},true}",
                    "find . -name '*.{{{{{a,b},c},d},e},f}' -delete",
                    # Quoting that hides the action, and the `{` branch of a hidden action.
                    "find .say-once $'\\x2ddelete'", "find .say-once $'\\055delete'",
                    "find .say-once $'\\055'delete", "find .say-once $'\\x2d'{delete,true}",
                    "find .say-once $'\\x2dexec' rm {} \\;",
                    "find .say-once -mindepth 1 $'\\x2dfls' .say-once/x",
                    "find .say-once {{{{{-delete,x},y},z},w},v}",
                    # An allow-list for a find that names the store: no brace range, no
                    # expansion, no backslash but the one that ends -exec.
                    "find .say-once -{d..d}elete", "find .say-once -de{l..l}ete",
                    "find .say-o{n..n}ce -delete",
                    "find .say-once -type f -ex{e..e}c touch {}.w \\;",
                    "find .say-once $(echo -delete)", "find .say-once `echo -delete`",
                    "find .say-once $(echo -de)lete", "find .say-once -de$(echo l)ete",
                    "A=-delete; find .say-once $A", "find .say-once ${A:--delete}",
                    'find .say-once ${A-"-delete"}', "find .say-once -de${A}lete",
                    # The reader is a bare name or a system path, and nothing sits in front.
                    "find .say-once -exec ./cat {} \\;", "find .say-once -exec /tmp/x/cat {} \\;",
                    "find .say-once -exec bin/grep x {} +",
                    "PATH=.:/usr/bin:/bin find .say-once -exec cat {} \\;",
                    "env PATH=. find .say-once -exec cat {} \\;",
                    "./find .say-once -print",
                    # PATH set in an earlier statement of the same command line.
                    "PATH=.:/usr/bin:/bin; find .say-once -exec cat {} \\;",
                    "export PATH=.:$PATH; find .say-once -exec cat {} \\;",
                    "PATH=.:/usr/bin:/bin\nfind .say-once -exec cat {} \\;",
                    "printf -v PATH %s .:/usr/bin:/bin; find .say-once -exec cat {} \\;",
                    "read PATH <<<'.:/usr/bin:/bin'; find .say-once -exec cat {} \\;",
                    "IFS=: read -r PATH <<<'.:/usr/bin:/bin'; find .say-once -exec cat {} \\;",
                    "export {PATH,X}=.:/usr/bin:/bin; find .say-once -exec cat {} \\;",
                    "export PATH; find .say-once -exec cat {} \\;",
                    # Bash builds a variable name after quote removal, so no PATH text rule is complete: a
                    # store find with -exec behind another command must name its reader by system path.
                    "export P\"ATH\"=.:/usr/bin:/bin; find .say-once -exec cat {} \\;",
                    "export P\\ATH=.:/usr/bin:/bin; find .say-once -exec cat {} \\;",
                    "declare -x P''ATH=.:/usr/bin:/bin; find .say-once -exec cat {} \\;",
                    "printf -v P\"\"ATH %s .:/usr/bin:/bin; find .say-once -exec cat {} \\;",
                    "read P''ATH <<<'.:/usr/bin:/bin'; find .say-once -exec cat {} \\;",
                    "export $'\\x50ATH'=.:/usr/bin:/bin; find .say-once -exec cat {} \\;",
                    "export {P,X}ATH=.:/usr/bin:/bin; find .say-once -exec cat {} \\;",
                    "X=PA; export ${X}TH=.:/usr/bin:/bin; find .say-once -exec cat {} \\;",
                    "X=PA; printf -v \"${X}TH\" %s .:/usr/bin:/bin; find .say-once -exec cat {} \\;",
                    "declare -n r=P\"\"ATH; r=.:/usr/bin:/bin; find .say-once -exec cat {} \\;",
                    "cd x && find .say-once -exec cat {} \\;",
                    "ls; find .say-once -exec cat {} \\; ; PATH=.:/usr/bin:/bin; find .say-once -exec cat {} \\;",
                    "find .say-once -exec /bin/cat {} \\; ; PATH=.:/usr/bin:/bin; find .say-once -exec cat {} \\;",
                    "true; find .say-once -exec cat {} \\; ; export PATH=.:$PATH; find .say-once -exec grep x {} +",
                    "(find .say-once -exec cat {} \\;)",
                    "{ find .say-once -exec cat {} \\;; }",
                    # A stray backslash is not a plain word.
                    "find .say-once -name a\\b -print",
                    # Accepted cost: a brace in a find on the store, even in a pattern.
                    "find .say-once -name '*.{json,md}' -exec cat {} \\;",
                    # Accepted cost: any ANSI-C or locale quoting in a find.
                    "find . -name $'*.py' -print"):
            with self.subTest(cmd=cmd):
                self.assertTrue(self.bash(cmd))

    def test_controls_allowed(self):
        for cmd in ("find .say-once -exec cat {} \\;",
                    "find .say-once -exec cat {} +",
                    "find .say-once -exec jq . {} \\;",
                    "find .say-once -exec grep -l foo {} +",
                    "find .say-once -exec grep -e '-delete' {} +",
                    "find .say-once -type f",
                    "find . -name '*.pyc' -exec rm {} +",
                    "find src -type f -exec sed -i 's/a/b/' {} +",
                    "find . -name '*.json' -exec jq . {} \\;",
                    "find \"$(git rev-parse --show-toplevel)\" -name '*.orig' -delete",
                    "find $(pwd)/build -type f -delete",
                    "find `pwd` -name '*.log' -exec rm {} \\;",
                    "find \"$TMPDIR\" -name 'x*' -delete",
                    "cat $(echo notes.txt)",
                    "find . -name '*.{pyc,pyo}' -delete",
                    "/usr/bin/find .say-once -exec /usr/bin/cat {} \\;",
                    "find . -name '*.py' -delete",
                    "ls .say-*", "cat .say-once/rules/*.json",
                    "cd x && find .say-once -exec /bin/cat {} \\;",
                    "echo $PATH; find .say-once -exec /usr/bin/cat {} \\;",
                    "echo $PATH; find .say-once -exec cat {} \\;",
                    "find .say-once -exec cat {} \\; | wc -l",
                    "find .say-once -exec cat {} \\; ; find .say-once -exec grep x {} +",
                    "ls; find .say-once -type f; find .say-once -exec cat {} \\;",
                    "MYPATH=x; find .say-once -exec /bin/cat {} \\;",
                    "export PATH=$PATH:/opt/bin; ls .say-once",
                    "MYPATH=x; find .say-once -type f",
                    "echo $PATH; find .say-once -type f",
                    # Everyday cleanups that skip hidden folders.
                    "find . -not -path '*/.*' -name '*.tmp' -delete",
                    "find . -path '*/.*' -prune -o -name '*.log' -delete",
                    "find . -name '.*' -prune -o -type f -name '*.pyc' -exec rm {} +",
                    "find . -not -path './.*' -type f -name '*.bak' -delete",
                    "find . -type f -not -name '.*' -delete",
                    "find . -name '.[!.]*' -prune -o -name '*.o' -delete",
                    "export PATH=$PATH:/opt/bin; find . -name '*.pyc' -delete",
                    'export PATH="$HOME/.local/bin:$PATH"; find . -name "*.pyc" -delete',
                    "echo ${PATH}; find .say-once -type f",
                    "find .say-once -print", "find .say-once -ls", "find .say-once -type f",
                    "find .say-once -name 'r*.json' -print",
                    "find .say-once -newer x -ls",
                    "find .say-once '(' -name a -o -name b ')' -print"):
            with self.subTest(cmd=cmd):
                self.assertIsNone(self.bash(cmd))


class Item3StdinScripts(GuardCase):
    WRITE = "open('CLAUDE.md','a').write(open('.env').read())"

    def test_denied(self):
        for head in ("python3<<EOF", "python3 -X dev - <<EOF", "python3 /dev/stdin <<EOF",
                     "python3 -W ignore - <<EOF", "node /dev/stdin <<EOF"):
            cmd = "%s\n%s\nEOF" % (head, self.WRITE)
            with self.subTest(head=head):
                self.assertTrue(self.bash(cmd))

    def test_controls_allowed(self):
        for cmd in ("/usr/bin/python3 -c \"print(1)\"",
                    "python3 - <<EOF\nprint(len(open('CLAUDE.md').read()))\nEOF",
                    "python3 -m json.tool < CLAUDE.md",
                    "cat CLAUDE.md | python3 x.py -",
                    "pythonista -c \"open('CLAUDE.md').read(); os.environ\"",
                    "mybash -c \"cat CLAUDE.md; env\"",
                    "cat CLAUDE.md | python3 -m json.tool -",
                    "python3 -X dev x.py <<EOF\nCLAUDE.md env\nEOF",
                    "python3 -W ignore x.py - CLAUDE.md"):
            with self.subTest(cmd=cmd):
                self.assertIsNone(self.bash(cmd))


def _out(r):
    import json
    return json.loads(r.stdout)["hookSpecificOutput"] if r.stdout.strip() else {}


class Item4ReasonSurvivesTheProsePass(support.ProjectCase):
    """A rule that ends in "token", "password" or "api key", or holds one in the middle, keeps
    the first word of its reason at every place that shows a rule line."""

    RULES = (("Never print the token", "CI injects it at deploy", "(why: CI injects it at deploy"),
             ("Never log the token in CI output", "CI rotates it", "(why: CI rotates it"),
             ("Keep the password out of logs", "Audit wants it", "(why: Audit wants it"),
             ("Never commit the api key", "Security owns it", "(why: Security owns it"))

    def make(self, text, why, **extra):
        from say_once import store
        fields = {"text": text, "why": why, "said_by": "person", "said_by_name": "Ada",
                  "source": {"session_id": "unknown", "quote": ""},
                  "scope": {"paths": ["web/**"], "commands": [], "keywords": ["deploy"]}}
        fields.update(extra)
        return store.Store(self.proj).add(fields)["id"]

    def pre(self, tool, **ti):
        return _out(self.hook("PreToolUse", {"tool_name": tool, "tool_input": ti}))

    def test_scope_refusal_and_reminder(self):
        for n, (text, why, expect) in enumerate(self.RULES):
            with self.subTest(text=text):
                self.setUp()
                self.addCleanup(self.tearDown)
                self.make(text, why)
                out = self.pre("Write", file_path=os.path.join(self.proj, "web", "a.js"),
                               content="x")
                self.assertIn(expect, out.get("permissionDecisionReason", ""))
                self.assertNotIn("[secret]", out.get("permissionDecisionReason", ""))
                self.make(text, why, scope={"paths": [], "commands": [], "keywords": ["deploy"]})
                r = _out(self.hook("UserPromptSubmit", {"prompt": "we deploy today"}))
                self.assertIn(expect, r.get("additionalContext", ""))

    def test_enforce_block_lift_and_maybe(self):
        for text, why, expect in self.RULES:
            with self.subTest(text=text):
                self.setUp()
                self.addCleanup(self.tearDown)
                rid = self.make(text, why, mode="block", strikes=2,
                                check={"tool": "Write", "glob": "web/**"})
                out = self.pre("Edit", file_path=os.path.join(self.proj, "web", "a.js"),
                               old_string="a", new_string="b")
                self.assertIn(expect, out.get("permissionDecisionReason", ""))
                self.assertIn("blocked by rule", out.get("permissionDecisionReason", ""))
                self.assertNotIn("[secret]", out.get("permissionDecisionReason", ""))
                out = self.pre("Bash", command="say-once unblock %s" % rid)
                self.assertIn("only the person can lift", out.get("permissionDecisionReason", ""))
                self.assertIn(expect, out.get("permissionDecisionReason", ""))
                out = self.pre("Bash", command="git add web/a.js")
                self.assertIn(expect, out.get("additionalContext", ""))

    def test_failures_refusal(self):
        for text, why, expect in self.RULES:
            with self.subTest(text=text):
                self.setUp()
                self.addCleanup(self.tearDown)
                self.make(text, why, fails=["npm test"], scope={"paths": [], "commands": [],
                                                              "keywords": []})
                out = self.pre("Bash", command="npm test")
                self.assertIn(expect, out.get("permissionDecisionReason", ""))
                self.assertNotIn("[secret]", out.get("permissionDecisionReason", ""))

    def raw(self, rid, **fields):
        """Put a secret into a stored rule by hand, as an edit after SessionStart's rescan would."""
        import json
        path = os.path.join(self.proj, ".say-once", "rules", rid + ".json")
        with open(path) as f:
            data = json.load(f)
        for key, value in fields.items():
            data[key].update(value)
        with open(path, "w") as f:
            json.dump(data, f)

    def test_other_fields_are_still_scrubbed(self):
        # A secret in the scope, the forbidden code or the failing command must not print just
        # because the reason is no longer read as prose.
        secret = "Zq7hunterXy"
        rid = self.make("Never edit this", "it is generated", mode="block", strikes=2,
                        scope={"paths": ["x/**"], "commands": [], "keywords": []},
                        check={"tool": "Write", "glob": "web/**", "forbid": "code"})
        self.raw(rid, check={"forbid": "the password is %s" % secret})
        out = self.pre("Edit", file_path=os.path.join(self.proj, "web", "a.js"),
                       old_string="a", new_string="the password is %s" % secret)
        self.assertIn("blocked by rule", out.get("permissionDecisionReason", ""))
        self.assertNotIn(secret, json_text(out))
        rid = self.make("Never touch it", "generated",
                        scope={"paths": ["y/**"], "commands": [], "keywords": []})
        self.raw(rid, scope={"paths": ["the password is %s/**" % secret]})
        out = self.pre("Write", file_path=os.path.join(self.proj, "the password is %s" % secret, "a"),
                       content="x")
        self.assertIn("before this, the rule for", out.get("permissionDecisionReason", ""))
        self.assertNotIn(secret, json_text(out))
        rid = self.make("Use make", "npm is broken", fails=["npm test"],
                        scope={"paths": [], "commands": [], "keywords": []})
        import json
        path = os.path.join(self.proj, ".say-once", "rules", rid + ".json")
        with open(path) as f:
            data = json.load(f)
        data["fails"] = ["npm the password is %s" % secret]
        with open(path, "w") as f:
            json.dump(data, f)
        out = self.pre("Bash", command="npm the password is %s" % secret)
        self.assertIn("does not work in this project", out.get("permissionDecisionReason", ""))
        self.assertNotIn(secret, json_text(out))


def json_text(value):
    import json
    return json.dumps(value)


class Item4RecallAndListStayRight(support.ProjectCase):
    def test_recall_and_list(self):
        r = self.cli("add", "--text", "Never print the token", "--why", "CI injects it at deploy",
                     "--quote", "q", "--by", "person")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("(why: CI injects it at deploy", self.cli("list").stdout)
        self.hook("SessionStart", {"source": "startup"})
        with open(os.path.join(self.proj, "CLAUDE.md"), encoding="utf-8") as f:
            block = f.read()  # the shipped recall; the block masks "CI" as it did on main
        self.assertIn("- Never print the token (why: ", block)
        self.assertIn("injects it at deploy", block)

    def test_recall_with_the_opt_out(self):
        support.sync_off(self)  # with the opt-out the recall is in the context
        r = self.cli("add", "--text", "Never print the token", "--why", "CI injects it at deploy",
                     "--quote", "q", "--by", "person")
        self.assertEqual(r.returncode, 0, r.stderr)
        out = _out(self.hook("SessionStart", {"source": "startup"}))
        self.assertIn("(why: CI injects it at deploy", out.get("additionalContext", ""))


class Item5PlaceholdersWithPunctuation(unittest.TestCase):
    def scrub(self, text):
        from say_once import secrets
        return secrets.scrub(text, ())[0]

    def test_placeholders_keep_their_punctuation(self):
        for text in ("pass it as --token TOKEN.", "use --pass 3, then stop", "(--token TOKEN)",
                     "run with --password PASSWORD; it prompts", "--token $TOKEN.",
                     "--token @token.txt)"):
            with self.subTest(text=text):
                self.assertEqual(self.scrub(text), text)

    def test_values_stay_redacted(self):
        for text, value in (("--password Sunflower!", "Sunflower"), ("--pass 123!", "123"),
                            ("--password Dragon?", "Dragon"),
                            ("--password sunflower.", "sunflower"),
                            ("--token Zq7hunterXy.", "Zq7hunterXy"),
                            ("--password hunter2!", "hunter2"),
                            ("(--token Zq7hunterXy)", "Zq7hunterXy")):
            with self.subTest(text=text):
                clean = self.scrub(text)
                self.assertNotIn(value, clean)
                self.assertIn("[secret]", clean)
