"""The CLI from Claude's Bash: add, list, forget, block, and the attacks through its arguments."""

import json
import os
import subprocess
import unittest

import support
from support import ProjectCase, clean_env, gh_token, sync_off, tokens


class AddAttacks(ProjectCase):
    def test_attack1_each_token_shape_in_text(self):
        for name, value, needle in tokens():
            with self.subTest(shape=name):
                r = self.cli("add", "--text", "deploy with key " + value, "--quote", "q",
                             "--by", "person")
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertIn("[secret]", r.stdout)
                self.assertNowhere(needle, r)

    def test_attack2_secret_in_every_argument(self):
        token = gh_token()
        cases = {
            "--why": ["--why", "because " + token],
            "--quote": ["--quote", "said " + token],
            "--keyword": ["--keyword", token],
            "--command": ["--command", "deploy " + token],
            "--fails": ["--fails", "push " + token],
            "--anchor": ["--anchor", "src/" + token + "/x.py"],
            "--until-text": ["--until-text", "until " + token],
            "--path": ["--path", "src/" + token + "/**"],
        }
        for flag, args in cases.items():
            with self.subTest(flag=flag):
                base = {"--text": "a rule", "--quote": "q", "--by": "person"}
                argv = ["add"]
                for k, v in base.items():
                    if k != flag:
                        argv += [k, v]
                r = self.cli(*(argv + args))
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertNowhere(token, r)
        rule_id = self.add("forget me")
        r = self.cli("forget", rule_id, "--why", "leaked " + token)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNowhere(token, r)
        self.assertEqual(self.read_rule(rule_id)["status"], "retired")

    def test_attack3_env_values(self):
        self.write(".env", 'DB_PASSWORD="quoted-pass-81"\nexport API_TOKEN=exported-tok-72\n')
        self.write("apps/api/.env", "NESTED_SECRET=nested-secret-54\n")
        for value in ("quoted-pass-81", "exported-tok-72", "nested-secret-54"):
            with self.subTest(value=value):
                r = self.cli("add", "--text", "the value " + value + " is used", "--quote",
                             "it is " + value, "--by", "person")
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertNowhere(value, r)

    def test_attack4_short_values(self):
        self.write(".env", "DB_PASS=abcd\nPORT=3000\n")
        r = self.cli("add", "--text", "listen on 3000, pass abcd", "--quote", "q", "--by",
                     "person")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNowhere("abcd", r)
        self.assertIn("3000", self.stored_text())

    def test_attack5_quote_cut_splits_secret(self):
        token = gh_token()
        self.write(".env", "API_TOKEN=split-env-value-123456\n")
        for secret in (token, "split-env-value-123456"):
            with self.subTest(secret=secret[:4]):
                quote = "a" * 190 + " " + secret + " the end"
                r = self.cli("add", "--text", "a rule", "--quote", quote, "--by", "person")
                self.assertEqual(r.returncode, 0, r.stderr)
                rule_id = r.stdout.split()[1]
                self.assertLessEqual(len(self.read_rule(rule_id)["source"]["quote"]), 200)
                self.assertNowhere(secret[:8], r)

    def test_attack6_leading_assignments_in_command(self):
        url_pw = "S3cr3t" + "Pw"
        for cmd, needle in (
                ("DATABASE_URL=postgres://admin:" + url_pw + "@db.local/app make test", url_pw),
                ("export TOKEN=tok-value-77; make test", "tok-value-77")):
            with self.subTest(needle=needle):
                r = self.cli("add", "--text", "run tests this way", "--quote", "q", "--by",
                             "person", "--command", cmd)
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertNowhere(needle, r)
                self.assertIn("make test", self.stored_text())

    def test_attack7_prose(self):
        r = self.cli("add", "--text", "the staging password is Winter2026x", "--quote",
                     "the staging password is Winter2026x", "--by", "person")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNowhere("Winter2026x", r)

    def test_attack12_argparse_never_echoes(self):
        token = gh_token()
        for argv in (["add", "--text", "x", "--quote", "q", "--by", token],
                     ["add", "--text", "x", "--quote", "q", "--by", "person", "--zzz", token],
                     ["add", "--text", "x", "--quote", "q", "--by", "person", "--zzz=" + token],
                     ["add", "--text", "x", "--quote", "q", "--by", "person", token],
                     ["list", token], ["forget", token], [token]):
            with self.subTest(argv=argv[:2]):
                r = self.cli(*argv)
                self.assertNotEqual(r.returncode, 0)
                self.assertNowhere(token, r)
        r = self.cli("add", "--text", "x", "--quote", "q", "--by", token)
        self.assertIn("--by", r.stderr)


class AddBehaviour(ProjectCase):
    git = True

    def test_rule_file_format(self):
        named = not support.NO_GIT and support.HAS_GIT
        if named:
            subprocess.run(["git", "-C", self.proj, "config", "user.name", "Ada Lovelace"],
                           check=True, env=clean_env())
        rule_id = self.add()
        path = self.rule_files()[0]
        with open(path) as f:
            raw = f.read()
        rule = json.loads(raw)
        self.assertTrue(raw.endswith("}\n"))
        self.assertEqual(raw, json.dumps(rule, indent=2, sort_keys=True, ensure_ascii=False) + "\n")
        self.assertRegex(rule_id, r"^r\d{8}-[0-9a-f]{6}$")
        self.assertEqual(rule["said_by_name"], "Ada Lovelace" if named else "")
        self.assertEqual(rule["why"], "the npm script is broken")
        self.assertEqual(rule["status"], "active")
        self.assertRegex(rule["said_at"], r"Z$")

    def test_global_rule_is_written_into_claude_md(self):
        r = self.cli("add", "--text", "Use make test", "--quote", "q", "--by", "person")
        self.assertIn("say-once wrote this block", r.stdout)
        with open(os.path.join(self.proj, "CLAUDE.md")) as f:
            text = f.read()
        self.assertIn("<!-- say-once:start -->", text)
        self.assertIn("- Use make test (why: not given; the person,", text)

    def test_global_rule_prints_block(self):
        sync_off(self)  # the opt-out SAY_ONCE_CLAUDE_MD=off: Claude applies the printed block
        r = self.cli("add", "--text", "Use make test", "--quote", "q", "--by", "person")
        self.assertIn("CLAUDE.md does not exist: create it with Write", r.stdout)
        self.assertIn("<!-- say-once:start -->", r.stdout)
        self.assertIn("- Use make test (why: not given; the person,", r.stdout)
        self.write("CLAUDE.md", "# Project\n")
        r = self.cli("block")
        self.assertIn("Append this block", r.stdout)
        self.assertFalse(os.path.exists(os.path.join(self.proj, "CLAUDE.md.bak")))
        with open(os.path.join(self.proj, "CLAUDE.md")) as f:
            self.assertEqual(f.read(), "# Project\n")  # the CLI never writes CLAUDE.md

    def test_scoped_rule_has_no_block(self):
        r = self.cli("add", "--text", "API uses snake_case", "--quote", "q", "--by", "person",
                     "--path", "api/**")
        self.assertIn("scoped", r.stdout)
        self.assertNotIn("say-once:start", r.stdout)

    def test_overlaps_listed_and_supersede(self):
        old = self.add("Run the tests with npm test")
        r = self.cli("add", "--text", "Run the tests with make test", "--quote", "q", "--by",
                     "person")
        self.assertIn(old, r.stdout)
        self.assertIn("overlapping", r.stdout)
        r = self.cli("add", "--text", "Use make test only", "--quote", "q", "--by", "person",
                     "--supersedes", old)
        self.assertEqual(r.returncode, 0, r.stderr)
        new = r.stdout.split()[1]
        self.assertEqual(self.read_rule(old)["status"], "superseded")
        self.assertEqual(self.read_rule(old)["superseded_by"], new)
        self.assertEqual(self.read_rule(new)["supersedes"], [old])
        self.assertNotEqual(self.cli("add", "--text", "x", "--quote", "q", "--by", "person",
                                     "--supersedes", "nope").returncode, 0)

    def test_keyword_overlap(self):
        a = self.add("Prices are in cents", "--keyword", "Price")
        r = self.cli("add", "--text", "Round prices down", "--quote", "q", "--by", "person",
                     "--keyword", "price")
        self.assertIn(a, r.stdout)

    def test_until_date(self):
        r = self.cli("add", "--text", "freeze", "--quote", "q", "--by", "person",
                     "--until-date", "tomorrow")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("run `date` and pass a date", r.stderr)
        self.assertEqual(self.rule_files(), [])
        rule_id = self.add("freeze", "--until-date", "2027-01-15")
        self.assertEqual(self.read_rule(rule_id)["until"], {"date": "2027-01-15"})

    @support.needs_git
    def test_until_branch_records_tip(self):
        env = clean_env(GIT_AUTHOR_NAME="t", GIT_AUTHOR_EMAIL="t@localhost",
                        GIT_COMMITTER_NAME="t", GIT_COMMITTER_EMAIL="t@localhost")
        subprocess.run(["git", "-C", self.proj, "commit", "-q", "--allow-empty", "-m", "x"],
                       check=True, env=env)
        subprocess.run(["git", "-C", self.proj, "branch", "feat/x"], check=True, env=env)
        tip = subprocess.run(["git", "-C", self.proj, "rev-parse", "feat/x"],
                             stdout=subprocess.PIPE, universal_newlines=True).stdout.strip()
        rule_id = self.add("no refactors", "--until-branch", "feat/x")
        self.assertEqual(self.read_rule(rule_id)["until"],
                         {"branch": {"name": "feat/x", "tip": tip}})
        rule_id = self.add("no refactors 2", "--until-branch", "missing")
        self.assertEqual(self.read_rule(rule_id)["until"]["branch"]["tip"], None)

    def test_until_paths(self):
        a = self.add("keep v1", "--until-path-exists", "api/v2")
        b = self.add("keep shim", "--until-path-absent", "web/legacy.js")
        self.assertEqual(self.read_rule(a)["until"], {"path_exists": "api/v2"})
        self.assertEqual(self.read_rule(b)["until"], {"path_absent": "web/legacy.js"})

    def test_text_too_long_refused(self):
        r = self.cli("add", "--text", "x" * 301, "--quote", "q", "--by", "person")
        self.assertNotEqual(r.returncode, 0)
        self.assertIn("over 300", r.stderr)


class ListForgetBlock(ProjectCase):
    def test_nothing_created_before_first_rule(self):
        self.assertIn("No active rules", self.cli("list").stdout)
        self.cli("block")
        self.assertFalse(os.path.exists(os.path.join(self.proj, ".say-once")))

    def test_list_and_forget(self):
        a = self.add("rule a")
        b = self.add("rule b", "--path", "api/**")
        out = self.cli("list").stdout
        self.assertIn(a, out)
        self.assertIn("rule b", out)
        self.assertIn("api/**", out)
        r = self.cli("forget", a, "--why", "no longer true")
        self.assertIn("retired " + a, r.stdout)
        self.assertIn("say-once:start", r.stdout)  # it was in the block
        self.assertNotIn(a, self.cli("list").stdout)
        self.assertIn(a, self.cli("list", "--all").stdout)
        self.assertEqual(self.read_rule(a)["status_reason"], "no longer true")
        r = self.cli("forget", b)
        self.assertNotIn("say-once:start", r.stdout)  # scoped: never in the block
        self.assertNotEqual(self.cli("forget", "r20990101-abcdef").returncode, 0)

    def test_block_line_budget(self):
        from say_once import store
        st = store.Store(self.proj, env_values=[])
        ids = [st.add({"text": "rule number %02d" % i, "said_by": "person"})["id"]
               for i in range(27)]
        out = self.cli("block").stdout
        lines = [ln for ln in out.splitlines() if ln.startswith("- ")]
        self.assertEqual(len(lines), 25)
        self.assertIn("Not in CLAUDE.md, injected at start", out)
        self.assertEqual(len(set(ids)), 27)

    def test_block_matches_on_disk(self):
        self.add("rule a")
        block = self.cli("block").stdout
        start = block.index("<!-- say-once:start -->")
        end = block.index("<!-- say-once:end -->") + len("<!-- say-once:end -->")
        self.write("CLAUDE.md", "# P\n\n" + block[start:end] + "\n")
        self.assertIn("already holds", self.cli("block").stdout)

    def test_root_walks_up(self):
        rule_id = self.add("rule a")
        sub = os.path.join(self.proj, "api", "deep")
        os.makedirs(sub)
        r = subprocess.run(support.wrapper_argv("list"), cwd=sub, stdout=subprocess.PIPE,
                           universal_newlines=True, env=clean_env())
        self.assertIn(rule_id, r.stdout)

    def test_help(self):
        r = self.cli("--help")
        self.assertEqual(r.returncode, 0)
        for sub in ("add", "list", "forget", "block"):
            self.assertIn(sub, r.stdout)


if __name__ == "__main__":
    unittest.main()
