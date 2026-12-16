"""S5: know when a rule stops applying. In-process where possible, one temp git repo per case."""

import datetime
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock

import support
from support import UUID, clean_env, gh_token, needs_git

from say_once import expire, gitrun, main, state
from say_once import store as store_mod
from say_once.main import Ctx

UTC = datetime.timezone.utc
T_INIT = "2026-01-01T10:00:00Z"
T_SAID = datetime.datetime(2026, 3, 1, 10, 0, 0, tzinfo=UTC)
T_LATER = "2026-06-01T10:00:00Z"
T_BRANCH = "2026-02-01T10:00:00Z"  # after the first commit, before the rule was said
OTHER_SESSION = "123e4567-e89b-42d3-a456-000000000001"


class ExpireCase(unittest.TestCase):
    """A temp project (bare, or a real git repo with `self.repo()`) and a data dir."""

    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="say-once-expire-")
        self.root = os.path.join(self.tmp, "proj")
        self.data = os.path.join(self.tmp, "data")
        os.makedirs(self.root)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def ctx(self, now=None, session=UUID):
        return Ctx(self.root, self.data, session, now or T_SAID)

    def write(self, rel, text="x\n"):
        path = os.path.join(self.root, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return path

    def git(self, *args, date=T_INIT):
        env = clean_env(GIT_AUTHOR_DATE=date, GIT_COMMITTER_DATE=date)
        r = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@localhost"]
                           + list(args), cwd=self.root, env=env, stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, universal_newlines=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.strip()

    def repo(self, default="main"):
        self.git("-c", "init.defaultBranch=" + default, "init", "-q")
        self.write("web/index.html", "<p>old</p>\n")
        self.write("api/app.py", "app = 1\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "init")
        return self.git("symbolic-ref", "--short", "HEAD")

    def commit_on(self, branch, rel, text, date=T_BRANCH, new=False):
        self.git("checkout", "-q", *(["-b", branch] if new else [branch]))
        self.write(rel, text)
        self.git("add", "--", rel)
        self.git("commit", "-q", "-m", "change " + rel, date=date)
        return self.git("rev-parse", "HEAD")

    def store(self, now=T_SAID):
        return store_mod.Store(self.root, now=now, env_values=[])

    def add(self, text="Leave web/index.html alone", now=T_SAID, **fields):
        fields.setdefault("said_by", "person")
        return self.store(now).add(dict(fields, text=text))

    def get(self, rule_id):
        return self.store().get(rule_id)


# ---------------------------------------------------------------- applies

class AppliesDateAndPath(ExpireCase):
    def test_date_ends_after_the_stated_day_utc(self):
        rule = self.add(until={"date": "2026-12-10"})
        late = datetime.datetime(2026, 12, 10, 23, 59, 59, tzinfo=UTC)
        self.assertTrue(expire.applies(rule, self.ctx(late)))
        self.assertFalse(expire.applies(rule, self.ctx(late + datetime.timedelta(seconds=1))))

    def test_path_appears_and_vanishes(self):
        exists = self.add(until={"path_exists": "dist/ready"})
        absent = self.add(until={"path_absent": "legacy/old.js"})
        self.write("legacy/old.js")
        self.assertTrue(expire.applies(exists, self.ctx()))
        self.assertTrue(expire.applies(absent, self.ctx()))
        self.write("dist/ready")
        os.remove(os.path.join(self.root, "legacy", "old.js"))
        self.assertFalse(expire.applies(exists, self.ctx()))
        self.assertFalse(expire.applies(absent, self.ctx()))

    def test_text_and_no_until_always_apply(self):
        self.assertTrue(expire.applies(self.add(until={"text": "the launch is over"}), self.ctx()))
        self.assertTrue(expire.applies(self.add(), self.ctx()))

    def test_branch_without_git_applies(self):
        rule = self.add(until={"branch": {"name": "redesign", "tip": "a" * 40}})
        self.assertTrue(expire.applies(rule, self.ctx()))

    def test_any_exception_applies(self):
        self.assertTrue(expire.applies({"until": {"date": "not a date"}}, self.ctx()))
        self.assertTrue(expire.applies(None, self.ctx()))


class AppliesBranch(ExpireCase):
    def branch_rule(self, tip):
        return self.add(until={"branch": {"name": "redesign", "tip": tip}})

    @needs_git
    def test_merged_no_ff_ends(self):
        default = self.repo()
        tip = self.commit_on("redesign", "web/index.html", "<p>new</p>\n", new=True)
        rule = self.branch_rule(tip)
        self.assertTrue(expire.applies(rule, self.ctx()))
        self.git("checkout", "-q", default)
        self.git("merge", "-q", "--no-ff", "-m", "merge", "redesign", date=T_LATER)
        self.assertFalse(expire.applies(rule, self.ctx()))
        self.git("branch", "-q", "-d", "redesign")
        met, reason, _ = expire._evaluate(rule, self.ctx())
        self.assertEqual((met, reason), (True, "branch redesign was merged into " + default))

    @needs_git
    def test_not_merged_applies_and_deleted_unmerged_is_gone(self):
        default = self.repo(default="master")
        tip = self.commit_on("redesign", "web/index.html", "<p>new</p>\n", new=True)
        rule = self.branch_rule(tip)
        self.assertTrue(expire.applies(rule, self.ctx()))
        self.git("checkout", "-q", default)
        self.git("branch", "-q", "-D", "redesign")
        met, reason, _ = expire._evaluate(rule, self.ctx())
        self.assertEqual((met, reason), (True, "branch redesign no longer exists"))

    @needs_git
    def test_fresh_branch_is_not_merged_and_is_disarmed_then_armed(self):
        default = self.repo()
        self.git("checkout", "-q", "-b", "redesign")
        rule = self.branch_rule(self.git("rev-parse", "HEAD"))
        self.assertTrue(expire.applies(rule, self.ctx()))
        expire.on_SessionStart({"source": "startup"}, self.ctx())
        self.assertIsNone(self.get(rule["id"])["until"]["branch"]["tip"])
        self.assertEqual(self.get(rule["id"])["status"], "active")
        tip = self.commit_on("redesign", "web/index.html", "<p>new</p>\n", date=T_LATER)
        expire.on_SessionStart({"source": "startup"}, self.ctx())
        self.assertEqual(self.get(rule["id"])["until"]["branch"]["tip"], tip)
        self.git("checkout", "-q", default)
        self.git("branch", "-q", "-D", "redesign")
        self.git("checkout", "-q", "-b", "redesign")  # recreated with no commits of its own
        self.assertTrue(expire.applies(self.get(rule["id"]), self.ctx()))

    @needs_git
    def test_commits_after_the_rule_merged_before_any_check(self):
        default = self.repo()
        self.git("checkout", "-q", "-b", "redesign")
        rule = self.branch_rule(self.git("rev-parse", "HEAD"))
        self.commit_on("redesign", "web/index.html", "<p>new</p>\n", date=T_LATER)
        self.git("checkout", "-q", default)
        self.git("merge", "-q", "--no-ff", "-m", "merge", "redesign", date=T_LATER)
        self.assertFalse(expire.applies(rule, self.ctx()))

    @needs_git
    def test_bad_names_are_not_evaluated(self):
        self.repo()
        for name in ("-redesign", "re[secret]", "a..b"):
            rule = {"until": {"branch": {"name": name, "tip": None}}, "said_at": T_INIT}
            self.assertTrue(expire.applies(rule, self.ctx()))
            self.assertIsNotNone(expire._text_like(rule))

    @needs_git
    def test_git_timeout_or_error_applies(self):
        default = self.repo()
        tip = self.commit_on("redesign", "web/index.html", "<p>new</p>\n", new=True)
        self.git("checkout", "-q", default)
        self.git("merge", "-q", "--no-ff", "-m", "merge", "redesign", date=T_LATER)
        rule = self.branch_rule(tip)
        self.assertFalse(expire.applies(rule, self.ctx()))

        def timeout(*a, **k):
            raise subprocess.TimeoutExpired("git", 3)
        with mock.patch.object(gitrun.subprocess, "run", timeout):
            self.assertTrue(expire.applies(rule, self.ctx()))
        failed = subprocess.CompletedProcess([], 128, b"", b"")
        with mock.patch.object(gitrun.subprocess, "run", return_value=failed):
            self.assertTrue(expire.applies(rule, self.ctx()))

    @needs_git
    def test_no_parent_repo_answers(self):
        """GIT_CEILING_DIRECTORIES: a bare folder inside a repo never uses the parent's git."""
        self.repo()
        inner = os.path.join(self.root, "inner")
        os.makedirs(inner)
        ctx = Ctx(inner, None, UUID, T_SAID)
        self.assertEqual(expire.default_branch(ctx), (None, []))


class BranchWrittenAsText(ExpireCase):
    """Revision 3: a branch condition saved with --until-text is read as a branch condition."""

    def text_rule(self, text="the redesign branch is merged"):
        return self.add(until={"text": text})

    @needs_git
    def test_merged_branch_ends_the_text_rule(self):
        default = self.repo()
        self.commit_on("redesign", "web/index.html", "<p>new</p>\n", new=True)
        rule = self.text_rule()
        self.assertTrue(expire.applies(rule, self.ctx()))
        self.git("checkout", "-q", default)
        self.git("merge", "-q", "--no-ff", "-m", "merge", "redesign", date=T_LATER)
        self.assertFalse(expire.applies(rule, self.ctx()))
        text = ctx_text(expire.on_SessionStart({"source": "startup"}, self.ctx()))
        self.assertIn("rule ended: Leave web/index.html alone (branch redesign was merged into "
                      + default + ").", text)
        stored = self.get(rule["id"])
        self.assertEqual(stored["status"], "expired")
        self.assertEqual(stored["until"], {"text": "the redesign branch is merged"})

    @needs_git
    def test_other_phrasings(self):
        default = self.repo()
        self.commit_on("redesign", "web/index.html", "<p>new</p>\n", new=True)
        self.git("checkout", "-q", default)
        self.git("merge", "-q", "--no-ff", "-m", "merge", "redesign", date=T_LATER)
        for phrase in ("redesign is merged", "Redesign branch lands", "redesign gets merged",
                       "the merge of redesign"):
            self.assertFalse(expire.applies(self.text_rule(phrase), self.ctx()), phrase)

    @needs_git
    def test_unmerged_branch_keeps_the_rule(self):
        self.repo()
        self.commit_on("redesign", "web/index.html", "<p>new</p>\n", new=True)
        rule = self.text_rule()
        self.assertTrue(expire.applies(rule, self.ctx()))
        text = ctx_text(expire.on_SessionStart({"source": "startup"}, self.ctx()))
        self.assertNotIn("rule ended", text)
        self.assertNotIn("holds until", text)
        self.assertEqual(self.get(rule["id"])["status"], "active")

    @needs_git
    def test_no_such_branch_stays_a_text_condition(self):
        self.repo()
        rule = self.text_rule()
        self.assertIsNone(expire._text_branch(rule, self.ctx()))
        text = ctx_text(expire.on_SessionStart({"source": "startup"}, self.ctx()))
        self.assertIn('say-once: rule %s holds until "the redesign branch is merged"'
                      % rule["id"], text)
        self.assertEqual(self.get(rule["id"])["status"], "active")

    @needs_git
    def test_words_that_are_not_the_branch_do_not_match(self):
        default = self.repo()
        self.commit_on("payments", "api/app.py", "app = 2\n", new=True)
        self.git("checkout", "-q", default)
        self.git("merge", "-q", "--no-ff", "-m", "merge", "payments", date=T_LATER)
        rule = self.text_rule("the payments feature is merged")
        self.assertIsNone(expire._text_branch(rule, self.ctx()))
        self.assertTrue(expire.applies(rule, self.ctx()))

    def test_without_git_stays_text(self):
        rule = self.text_rule()
        self.assertIsNone(expire._text_branch(rule, self.ctx()))
        self.assertTrue(expire.applies(rule, self.ctx()))


class ConditionLeftInRuleText(ExpireCase):
    """Revision 4: no `until` saved, the condition only in the rule's own text."""

    TEXT = "Leave web/index.html alone until the redesign branch is merged"

    def merged(self):
        default = self.repo()
        self.commit_on("redesign", "web/index.html", "<p>new</p>\n", new=True)
        self.git("checkout", "-q", default)
        self.git("merge", "-q", "--no-ff", "-m", "merge", "redesign", date=T_LATER)
        return default

    @needs_git
    def test_merged_branch_ends_the_rule(self):
        default = self.merged()
        rule = self.add(self.TEXT + ", because the redesign rewrites it.")
        self.assertFalse(expire.applies(rule, self.ctx()))
        text = ctx_text(expire.on_SessionStart({"source": "startup"}, self.ctx()))
        self.assertIn("(branch redesign was merged into %s)." % default, text)
        stored = self.get(rule["id"])
        self.assertEqual((stored["status"], stored["until"]), ("expired", None))

    @needs_git
    def test_unmerged_branch_keeps_the_rule(self):
        self.repo()
        self.commit_on("redesign", "web/index.html", "<p>new</p>\n", new=True)
        rule = self.add(self.TEXT)
        self.assertTrue(expire.applies(rule, self.ctx()))
        expire.on_SessionStart({"source": "startup"}, self.ctx())
        self.assertEqual(self.get(rule["id"])["status"], "active")

    @needs_git
    def test_text_without_until_is_untouched(self):
        self.merged()
        for text in ("Leave web/index.html alone: the redesign branch is merged weekly",
                     "Ship on 2026-02-01 once the redesign branch is merged"):
            rule = self.add(text)
            self.assertTrue(expire.applies(rule, self.ctx()), text)
        expire.on_SessionStart({"source": "startup"}, self.ctx())
        self.assertEqual([r["status"] for r in self.store().list()], ["active", "active"])

    def post(self, command, stdout):
        payload = {"tool_name": "Bash", "tool_input": {"command": command},
                   "tool_response": {"stdout": stdout, "stderr": "", "interrupted": False}}
        return ctx_text(expire.on_PostToolUse(payload, self.ctx()))

    def test_save_time_nudge(self):
        # Revision 2 of blind-b: an "until" clause is read by the prompt hook, so it gets no save
        # nudge; "once <event>" still does.
        until_rule = self.add(self.TEXT)
        self.assertEqual(self.post("say-once add", "saved %s\n" % until_rule["id"]), "")
        rule = self.add(self.TEXT.replace("until", "once"))
        text = self.post("say-once add --text '...' --by person",
                         "saved %s\nThis rule is global, so it belongs in CLAUDE.md.\n"
                         % rule["id"])
        self.assertEqual(text, "say-once: rule %s says it ends 'the redesign branch is merged' "
                         "but has no end condition saved; re-add it with `--supersedes %s` and "
                         "`--until-branch <name>`, `--until-date YYYY-MM-DD` or "
                         "`--until-text \"<condition>\"`." % (rule["id"], rule["id"]))
        with_until = self.add(self.TEXT, until={"branch": {"name": "redesign", "tip": None}})
        self.assertEqual(self.post("say-once add", "saved %s\n" % with_until["id"]), "")
        plain = self.add("Run the tests with make test")
        self.assertEqual(self.post("say-once add", "saved %s\n" % plain["id"]), "")

    def test_save_nudge_no_store_io_without_a_saved_line(self):
        with mock.patch.object(expire.store_mod, "Store", side_effect=AssertionError("io")):
            self.assertEqual(self.post("say-once list", "saved r20260301-abcdef\n"), "")
            self.assertEqual(self.post("say-once add", "say-once: text must not be empty\n"),
                             "")
            self.assertIsNone(expire.on_PostToolUse({"tool_name": "Read"}, self.ctx()))

    def test_save_nudge_scrubs_and_never_quotes_the_response(self):
        token = gh_token()
        rule = self.add("Freeze the API once the launch is done")
        text = self.post("say-once add", "saved %s\n%s\n" % (rule["id"], token))
        self.assertIn("ends 'the launch is done'", text)
        self.assertNotIn(token, text)


# ---------------------------------------------------------------- SessionStart

def ctx_text(answer):
    return (answer or {}).get("context", "")


class EndingRules(ExpireCase):
    def test_expired_once_with_reason(self):
        rule = self.add(until={"date": "2026-02-01"})
        text = ctx_text(expire.on_SessionStart({"source": "startup"}, self.ctx()))
        self.assertIn("say-once: rule ended: Leave web/index.html alone (date 2026-02-01 "
                      "passed).", text)
        stored = self.get(rule["id"])
        self.assertEqual((stored["status"], stored["status_reason"]),
                         ("expired", "date 2026-02-01 passed"))
        self.assertNotIn("rule ended", ctx_text(
            expire.on_SessionStart({"source": "startup"}, self.ctx())))

    def test_the_ended_rule_leaves_the_block(self):
        rule = self.add(until={"date": "2026-02-01"})
        self.write("CLAUDE.md", "# P\n\n" + self.store().render_block() + "\n")
        self.assertTrue(store_mod.in_block_on_disk(self.root, rule))
        text = ctx_text(expire.on_SessionStart({"source": "startup"}, self.ctx()))
        self.assertIn("(date 2026-02-01 passed).", text)
        self.assertNotIn("still listed", text)
        self.assertFalse(store_mod.in_block_on_disk(self.root, rule))

    def test_line_mentions_the_block(self):
        support.sync_off(self)  # only the opt-out leaves the ended line in CLAUDE.md
        rule = self.add(until={"date": "2026-02-01"})
        self.write("CLAUDE.md", "# P\n\n" + self.store().render_block() + "\n")
        self.assertTrue(store_mod.in_block_on_disk(self.root, rule))
        text = ctx_text(expire.on_SessionStart({"source": "startup"}, self.ctx()))
        self.assertIn("(date 2026-02-01 passed); it is still listed in CLAUDE.md.", text)

    @needs_git
    def test_prompt_after_merge_with_head_moved(self):
        default = self.repo()
        tip = self.commit_on("redesign", "web/index.html", "<p>new</p>\n", new=True)
        rule = self.add(until={"branch": {"name": "redesign", "tip": tip}})
        ctx = self.ctx()
        expire.on_SessionStart({"source": "startup"}, ctx)
        with mock.patch.object(expire, "_end_rules", wraps=expire._end_rules) as ends:
            self.assertIsNone(expire.on_UserPromptSubmit({"prompt": "hello"}, ctx))
            self.assertEqual(ends.call_count, 0)
            self.git("checkout", "-q", default)
            self.git("merge", "-q", "--no-ff", "-m", "merge", "redesign", date=T_LATER)
            text = ctx_text(expire.on_UserPromptSubmit({"prompt": "hello"}, ctx))
            self.assertEqual(ends.call_count, 1)
        self.assertIn("rule ended: Leave web/index.html alone (branch redesign was merged into "
                      + default + ")", text)
        self.assertEqual(self.get(rule["id"])["status"], "expired")

    def test_prompt_without_git_checks_nothing(self):
        self.add(until={"date": "2026-02-01"})
        with mock.patch.object(expire, "_end_rules") as ends:
            expire.on_UserPromptSubmit({"prompt": "hello"}, self.ctx())
        ends.assert_not_called()

    def test_text_asked_once_capped_with_count(self):
        ids = [self.add("rule %d" % i, now=T_SAID + datetime.timedelta(minutes=i),
                        until={"text": "launch %d is over" % i})["id"] for i in range(4)]
        text = ctx_text(expire.on_SessionStart({"source": "startup"}, self.ctx()))
        for rid in ids[:3]:
            self.assertIn('say-once: rule %s holds until "launch' % rid, text)
        self.assertNotIn(ids[3], text)
        self.assertIn("and 1 more rule(s)", text)
        again = ctx_text(expire.on_SessionStart({"source": "resume"}, self.ctx()))
        self.assertIn(ids[3], again)
        self.assertNotIn(ids[0], again)
        compact = ctx_text(expire.on_SessionStart({"source": "compact"}, self.ctx()))
        self.assertIn(ids[0], compact)

    def test_compact_resets_own_keys(self):
        ctx = self.ctx()
        for key in ("asked", "stale_md", "nudged"):
            state.add_item(ctx, key, "x")
        state.set(ctx, "head", "y")
        expire.on_SessionStart({"source": "compact"}, ctx)
        for key in ("asked", "stale_md", "nudged", "head"):
            self.assertIsNone(state.get(ctx, key))

    def test_chat_nudge_once_per_rule(self):
        rule = self.add(until={"text": "the redesign ships"})
        self.add("unrelated", until={"text": "the audit closes"})
        ctx = self.ctx()
        self.assertIsNone(expire.on_UserPromptSubmit({"prompt": "the redesign looks good"}, ctx))
        text = ctx_text(expire.on_UserPromptSubmit({"prompt": "The redesign is merged!"}, ctx))
        self.assertEqual(text, "say-once: if Leave web/index.html alone no longer applies (it "
                         "held until the redesign ships), retire it with `say-once forget %s`."
                         % rule["id"])
        self.assertIsNone(expire.on_UserPromptSubmit({"prompt": "redesign is done"}, ctx))


# ---------------------------------------------------------------- stale anchors

class StaleAnchors(ExpireCase):
    @needs_git
    def test_renamed_file_makes_rule_stale_and_names_new_place(self):
        self.repo()
        rule = self.add("Keep api/app.py thin", anchors=["api/app.py"])
        self.git("mv", "api/app.py", "api/main.py")
        self.git("commit", "-q", "-m", "rename")
        text = ctx_text(expire.on_SessionStart({"source": "startup"}, self.ctx()))
        self.assertIn("say-once: rule %s talks about `api/app.py`, which no longer exists: ask "
                      "the person whether to update or retire it" % rule["id"], text)
        self.assertIn("It may now be `api/main.py`.", text)
        stored = self.get(rule["id"])
        self.assertEqual((stored["status"], stored["status_reason"]),
                         ("stale", "api/app.py no longer exists"))
        self.write("api/app.py")
        text = ctx_text(expire.on_SessionStart({"source": "startup"}, self.ctx()))
        self.assertIn("rule %s is active again" % rule["id"], text)
        self.assertEqual(self.get(rule["id"])["status"], "active")

    @needs_git
    def test_missing_only_on_this_branch_is_not_marked(self):
        default = self.repo()
        rule = self.add("Keep api/app.py thin", anchors=["api/app.py"])
        self.git("checkout", "-q", "-b", "cleanup")
        self.git("rm", "-q", "api/app.py")
        self.git("commit", "-q", "-m", "drop")
        text = ctx_text(expire.on_SessionStart({"source": "startup"}, self.ctx()))
        self.assertIn("talks about `api/app.py`", text)
        self.assertEqual(self.get(rule["id"])["status"], "active")
        self.git("checkout", "-q", default)

    def test_without_git_line_only_and_same_name_hint(self):
        self.write("src/lib/helpers.py")
        rule = self.add("helpers stay pure", anchors=["lib/helpers.py"])
        text = ctx_text(expire.on_SessionStart({"source": "startup"}, self.ctx()))
        self.assertIn("talks about `lib/helpers.py`", text)
        self.assertIn("It may now be `src/lib/helpers.py`.", text)
        self.assertEqual(self.get(rule["id"])["status"], "active")
        self.assertNotIn("helpers.py", ctx_text(
            expire.on_SessionStart({"source": "resume"}, self.ctx())))


# ---------------------------------------------------------------- CLAUDE.md

class ClaudeMdPaths(ExpireCase):
    def setUp(self):
        super().setUp()
        for rel in ("api/main.py", "web/index.html", "src/x.ts", "docs/guide.md"):
            self.write(rel)

    def token(self, raw, quoted=True):
        return expire.path_token(self.ctx(), raw, quoted)

    def test_real_paths_are_tokens(self):
        self.assertEqual(self.token("api/app.py"), "api/app.py")
        self.assertEqual(self.token("api/app.py.", False), "api/app.py")
        self.assertEqual(self.token("api/app.py:12"), "api/app.py")
        self.assertEqual(self.token("(./web/old.html),", False), "web/old.html")
        self.assertEqual(self.token("docs/guide.md#setup"), "docs/guide.md")
        self.assertEqual(self.token("settings.py"), "settings.py")
        self.assertEqual(self.token(os.path.join(self.root, "api", "gone.py")), "api/gone.py")

    def test_false_positive_families(self):
        cases = [
            ("and/or", False), ("CI/CD", False), ("TCP/IP", False), ("read/write", False),
            ("Node.js", False), ("Node.js", True), ("next.js", True), ("@types/node", True),
            (".env", True), ("<placeholder>", True), ("<name>/file.py", True),
            ("{id}/x.py", True), ("1.2/3", False), ("12/04", False),
            ("application/json", False), ("github.com/x/y", False), ("www.example.com/a", False),
            ("https://example.com/api/app.py", True), ("src/*.ts", True), ("api/?.py", True),
            ("~/notes/todo.md", True), ("/etc/hosts", True), ("python:3.9-slim", True),
            ("GET api/users/:id", True), ("make test", True), ("settings.py", False),
            ("api/...", True), ("owner/repo", True), ("C:\\x\\y.py", True),
        ]
        for raw, quoted in cases:
            self.assertIsNone(self.token(raw, quoted), raw)

    @needs_git
    def test_missing_path_flagged_once_others_not(self):
        # blind-b: only a path that existed before is warned about. The paths the CLAUDE.md
        # below names inside the say-once block or a URL are in git history, so the block and
        # token filters are what keep them out.
        self.repo()
        for rel in ("api/users.py", "api/legacy.py", "api/old.py"):
            self.write(rel)
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "files")
        self.git("rm", "-q", "api/app.py", "api/users.py", "api/legacy.py", "api/old.py")
        self.git("commit", "-q", "-m", "drop")
        self.write("CLAUDE.md", "\n".join([
            "# P",
            "The API lives in `api/app.py`; web in `web/index.html`.",  # line 2: app.py missing
            "Use and/or CI/CD with Node.js, see https://example.com/api/old.py.",
            "Globs: `src/*.ts`, `@types/node`, `.env`, `<placeholder>`, version 1.2/3.",
            "```sh",
            "python tools/gen.py --out build/",  # tools/ does not exist: skipped
            "```",
            "Moved: api/users.py.",  # line 8
            "<!-- say-once:start -->",
            "- leave `api/legacy.py` alone",
            "<!-- say-once:end -->",
        ]) + "\n")
        text = ctx_text(expire.on_SessionStart({"source": "startup"}, self.ctx()))
        lines = [ln for ln in text.splitlines() if "CLAUDE.md line" in ln]
        self.assertEqual(lines, [
            "say-once: CLAUDE.md line 2 names `api/app.py`, which no longer exists. Propose an "
            "edit to the person.",
            "say-once: CLAUDE.md line 8 names `api/users.py`, which no longer exists. Propose an "
            "edit to the person.",
        ])
        self.assertNotIn("CLAUDE.md line", ctx_text(
            expire.on_SessionStart({"source": "resume"}, self.ctx())))
        self.assertIn("CLAUDE.md line 2", ctx_text(
            expire.on_SessionStart({"source": "startup"}, self.ctx(session=OTHER_SESSION))))

    def test_cap_with_count(self):
        self.add("anchors", anchors=["api/gone%d.py" % i for i in range(7)])
        self.write("CLAUDE.md", "".join("- `api/gone%d.py`\n" % i for i in range(7)))
        text = ctx_text(expire.on_SessionStart({"source": "startup"}, self.ctx()))
        self.assertEqual(text.count("CLAUDE.md line"), 5)
        self.assertIn("and 2 more path(s) in CLAUDE.md", text)

    @needs_git
    def test_git_rename_names_the_new_place_and_ignored_is_skipped(self):
        shutil.rmtree(self.root)
        os.makedirs(self.root)
        self.repo()
        self.write(".gitignore", "out/\n")
        self.write("CLAUDE.md", "Handlers: `api/app.py`. Output: `out/report.json`.\n")
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "md")
        self.git("mv", "api/app.py", "api/main.py")
        text = ctx_text(expire.on_SessionStart({"source": "startup"}, self.ctx()))
        self.assertIn("say-once: CLAUDE.md line 1 names `api/app.py`, which no longer exists; "
                      "it may now be `api/main.py`. Propose an edit to the person.", text)
        self.assertNotIn("out/report.json", text)

    def test_never_edits_claude_md(self):
        body = "See `api/app.py`.\n"
        self.write("CLAUDE.md", body)
        expire.on_SessionStart({"source": "startup"}, self.ctx())
        with open(os.path.join(self.root, "CLAUDE.md")) as f:
            self.assertEqual(f.read(), body)


# ---------------------------------------------------------------- attacks and module order

class Attacks(ExpireCase):
    def state_text(self):
        out = []
        for dirpath, _, names in support.walk_state(self.data):
            for name in names:
                with open(os.path.join(dirpath, name)) as f:
                    out.append(f.read())
        return "\n".join(out)

    @needs_git
    def test_secret_next_to_missing_path(self):
        token = gh_token()
        self.repo()
        self.write("api/%s.py" % token)  # existed once, so it reaches the warning path
        self.git("add", "-A")
        self.git("commit", "-q", "-m", "token file")
        self.git("rm", "-q", "api/app.py", "api/%s.py" % token)
        self.git("commit", "-q", "-m", "drop both")
        self.write("CLAUDE.md", "Old handler `api/app.py` used token=%s and `api/%s.py`.\n"
                   % (token, token))
        text = ctx_text(expire.on_SessionStart({"source": "startup"}, self.ctx()))
        self.assertIn("`api/app.py`", text)
        self.assertIn("`api/[secret].py`", text)  # the path was warned about, scrubbed
        self.assertNotIn(token, text)
        self.assertTrue(os.path.isdir(self.data))
        self.assertNotIn(token, self.state_text())
        self.assertNotIn("api/app.py", self.state_text())

    def dispatch(self, event, payload):
        env = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE")}
        env.update(CLAUDE_PROJECT_DIR=self.root, CLAUDE_PLUGIN_DATA=self.data)
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.dict(os.environ, env, clear=True), \
                mock.patch.object(sys, "stdout", out), mock.patch.object(sys, "stderr", err):
            main.run_hook(event, io.StringIO(json.dumps(dict(payload, session_id=UUID))))
        return out.getvalue(), err.getvalue()

    def test_planted_rule_secret_not_echoed_when_ended(self):
        token = gh_token()
        rule = self.add("placeholder", until={"date": "2020-01-01"})
        path = os.path.join(self.root, ".say-once", "rules", rule["id"] + ".json")
        with open(path) as f:
            rec = json.load(f)
        rec["text"] = "deploy with %s" % token
        with open(path, "w") as f:
            json.dump(rec, f)
        out, err = self.dispatch("SessionStart", {"source": "startup"})
        self.assertIn("rule ended: deploy with [secret]", out)
        self.assertNotIn(token, out + err)
        self.assertNotIn(token, self.state_text())

    def test_real_expire_runs_before_remember_recalls(self):
        """Revision 5 item 9, with the real module: the ended rule is not recalled."""
        self.assertEqual(main.MODULES[:3], ("guard", "expire", "remember"))
        if not support.NO_GIT:
            os.makedirs(os.path.join(self.root, ".git"))
        self.add("freeze the API until the launch", until={"date": "2020-01-01"})
        self.add("use make test")
        out, err = self.dispatch("SessionStart", {"source": "startup"})
        context = json.loads(out)["hookSpecificOutput"]["additionalContext"]
        self.assertEqual(err, "")
        self.assertIn("rule ended: freeze the API until the launch", context)
        with open(os.path.join(self.root, "CLAUDE.md"), encoding="utf-8") as f:
            recall = f.read()  # the shipped recall is the block say-once writes
        self.assertIn("use make test", recall)
        self.assertNotIn("freeze the API", recall)

    def test_real_expire_runs_before_remember_recalls_with_the_opt_out(self):
        support.sync_off(self)  # with the opt-out the recall lists the rules in the context
        if not support.NO_GIT:
            os.makedirs(os.path.join(self.root, ".git"))
        self.add("freeze the API until the launch", until={"date": "2020-01-01"})
        self.add("use make test")
        out, err = self.dispatch("SessionStart", {"source": "startup"})
        context = json.loads(out)["hookSpecificOutput"]["additionalContext"]
        self.assertEqual(err, "")
        self.assertIn("rule ended: freeze the API until the launch", context)
        recall = context[context.index("Agreed rules"):]
        self.assertIn("use make test", recall)
        self.assertNotIn("freeze the API", recall)


if __name__ == "__main__":
    unittest.main()
