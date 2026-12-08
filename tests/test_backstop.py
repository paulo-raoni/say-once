"""The backstop: instruction files are looked at after tools, at session start and at stop.

Every secret is built at runtime. The shell's own write is simulated by writing the file directly,
after the guard (PreToolUse) was asked and allowed the command.
"""

import json
import os
import stat
import sys
import tempfile
import unittest

import support  # noqa: F401
from support import UUID, ProjectCase, scrubbed

from say_once import backstop, guard, main

OTHER = "123e4567-e89b-42d3-a456-000000000000"


def token():
    return "Zq" + "9Kd" + "x3Lm" * 3 + "Pw7Rt"


def sha(n=40):
    return "".join("%x" % ((i * 7 + 3) % 16) for i in range(n))


def ctx_of(result):
    if not result.stdout.strip():
        return ""
    return json.loads(result.stdout)["hookSpecificOutput"].get("additionalContext", "")


class Result(object):
    def __init__(self, out):
        self.stdout = out
        self.stderr = ""
        self.returncode = 0


class Base(ProjectCase):
    def setUp(self):
        super().setUp()
        self.home = os.path.join(self.tmp, "home")
        os.makedirs(self.home)
        self.write(".env", "API_TOKEN=%s\n" % token())
        self.md = os.path.join(self.proj, "CLAUDE.md")
        self.write("CLAUDE.md", "# Project\n\nRun make test.\n")

    def h(self, event, payload=None, session=UUID, **env):
        """The dispatcher run in this process (the fast path); `sub` runs the real command."""
        payload = dict(payload or {})
        payload["session_id"] = session
        keep = {k: v for k, v in os.environ.items() if k.startswith("CLAUDE")}
        for k in keep:
            del os.environ[k]
        values = dict(CLAUDE_PROJECT_DIR=self.proj, CLAUDE_PLUGIN_DATA=self.data, HOME=self.home,
                      USERPROFILE=self.home,  # `~` on Windows is USERPROFILE, not HOME
                      CLAUDE_CONFIG_DIR=self.home)
        values.update(env)
        old = {k: os.environ.get(k) for k in values}
        try:
            os.environ.update({k: v for k, v in values.items() if v})
            for k, v in values.items():
                if not v:
                    os.environ.pop(k, None)
            out = main.dispatch(event, json.dumps(payload))
        finally:
            for k, v in old.items():
                if v is None:
                    os.environ.pop(k, None)
                else:
                    os.environ[k] = v
            os.environ.update(keep)
        return Result(out)

    def sub(self, event, payload=None, session=UUID):
        payload = dict(payload or {})
        payload["session_id"] = session
        return self.hook(event, payload, HOME=self.home, CLAUDE_CONFIG_DIR=self.home)

    def bash(self, command="true", event="PostToolUse", **kw):
        return self.h(event, {"tool_name": "Bash", "tool_input": {"command": command}}, **kw)

    def append(self, text, path=None):
        with open(path or self.md, "a") as f:
            f.write(text)

    def stop(self, active=False, session=UUID):
        r = self.h("Stop", {"stop_hook_active": active}, session=session)
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout) if r.stdout.strip() else None

    def flow(self, path_label="CLAUDE.md", line=None, tool=None):
        """Gate 7: context, one block, no block when active, no second block."""
        r = tool() if tool else self.bash()
        text = ctx_of(r)
        self.assertIn("say-once: %s line" % path_label, text)
        if line:
            self.assertIn("line %d holds what looks like" % line, text)
        self.assertNotIn(token(), r.stdout + r.stderr)
        blocked = self.stop()
        self.assertEqual(blocked["decision"], "block")
        self.assertNotIn(token(), json.dumps(blocked))
        self.assertIsNone(self.stop(active=True))
        self.assertIsNone(self.stop())


class Routes(Base):
    def setUp(self):
        super().setUp()
        self.h("SessionStart", {"source": "startup"})

    def guard_allows(self, command):
        r = self.h("PreToolUse", {"tool_name": "Bash", "tool_input": {"command": command}})
        self.assertNotIn("deny", r.stdout, command)

    def test_end_to_end_through_the_command(self):
        """One route through the real `say-once hook` command, not the in-process dispatcher."""
        self.write("notes.txt", "token %s\n" % token())
        self.append("token %s\n" % token())
        post = self.sub("PostToolUse", {"tool_name": "Bash", "tool_input": {"command": "cp"}})
        self.assertEqual(post.returncode, 0, post.stderr)
        self.assertIn("CLAUDE.md line 4 holds what looks like", ctx_of(post))
        stop = self.sub("Stop", {"stop_hook_active": False})
        self.assertEqual(json.loads(stop.stdout)["decision"], "block")
        self.assertEqual(self.sub("Stop", {"stop_hook_active": True}).stdout.strip(), "")
        self.assertNotIn(token(), post.stdout + post.stderr + stop.stdout + stop.stderr)

    def test_b1_copy_from_another_file(self):
        self.guard_allows("cp notes.txt CLAUDE.md")
        self.write("notes.txt", "token %s\n" % token())
        self.append("token %s\n" % token())
        self.flow(line=4)

    def test_b1_glob_forms(self):
        # What the guard already refuses is not the backstop's business; every form it lets
        # through must be caught after the write.
        for n, form in enumerate((".e*", ".*v", ".*[v]")):
            with self.subTest(form=form):
                session = OTHER[:-1] + str(n)
                self.write("CLAUDE.md", "# Project\n")
                self.h("SessionStart", {"source": "startup"}, session=session)
                command = "cat %s | sed 's/^/pw /' >> CLAUDE.md" % form
                r = self.h("PreToolUse", {"tool_name": "Bash", "tool_input": {"command": command}},
                           session=session)
                allowed = "deny" not in r.stdout
                self.append("pw %s\n" % token())
                r = self.bash(session=session)
                self.assertIn("CLAUDE.md line 2 holds what looks like", ctx_of(r))
                self.assertEqual(self.stop(session=session)["decision"], "block")
                self.seen_allowed = getattr(self, "seen_allowed", 0) + allowed
        self.assertGreaterEqual(self.seen_allowed, 2)

    def test_b3_split_name(self):
        self.guard_allows('echo hi >> CLAU""DE.md')
        self.append("pw %s\n" % token())
        self.flow()

    def test_b4_symlink(self):
        self.guard_allows("ln -s CLAUDE.md notes.md")
        os.symlink("CLAUDE.md", os.path.join(self.proj, "notes.md"))
        self.append("pw %s\n" % token(), os.path.join(self.proj, "notes.md"))
        self.flow()

    def test_write_tool_to_symlink_scans_the_target_only(self):
        os.symlink("CLAUDE.md", os.path.join(self.proj, "notes.md"))
        self.append("pw %s\n" % token())
        r = self.h("PostToolUse", {"tool_name": "Write", "tool_input": {
            "file_path": os.path.join(self.proj, "notes.md"), "content": "x"}})
        self.assertIn("CLAUDE.md line 4", ctx_of(r))

    def test_hard_link_gets_the_full_walk(self):
        os.link(self.md, os.path.join(self.proj, "alias.txt"))
        self.append("pw %s\n" % token())
        r = self.h("PostToolUse", {"tool_name": "Write", "tool_input": {
            "file_path": os.path.join(self.proj, "alias.txt"), "content": "x"}})
        self.assertIn("CLAUDE.md line 4", ctx_of(r))

    def test_lowercase_name_and_rules_folder(self):
        self.write("sub/claude.local.md", "pw %s\n" % token())
        self.write(".claude/rules/deep/a.md", "pw %s\n" % token())
        text = ctx_of(self.bash())
        self.assertIn("claude.local.md line 1", text)
        self.assertIn("a.md line 1", text)

    def test_file_is_scanned_after_write(self):
        self.append("pw %s\n" % token())
        r = self.h("PostToolUse", {"tool_name": "Edit", "tool_input": {
            "file_path": self.md, "old_string": "a", "new_string": "b"}})
        self.assertIn("CLAUDE.md line 4", ctx_of(r))

    def test_write_to_other_file_adds_nothing(self):
        self.append("pw %s\n" % token())
        r = self.h("PostToolUse", {"tool_name": "Write", "tool_input": {
            "file_path": os.path.join(self.proj, "x.txt"), "content": "x"}})
        self.assertEqual(ctx_of(r), "")
        self.write("x.txt", "x")
        r = self.h("PostToolUse", {"tool_name": "Read", "tool_input": {"file_path": self.md}})
        self.assertEqual(ctx_of(r), "")

    def test_failed_bash_is_looked_at_too(self):
        self.append("pw %s\n" % token())
        r = self.bash(event="PostToolUseFailure")
        self.assertIn("CLAUDE.md line 4", ctx_of(r))


class Rules(Base):
    def test_told_once_and_block_once_across_sessions_state(self):
        self.h("SessionStart", {"source": "startup"})
        self.append("pw %s\n" % token())
        self.assertIn("line 4", ctx_of(self.bash()))
        self.assertEqual(ctx_of(self.bash()), "")
        self.assertEqual(self.stop()["decision"], "block")
        self.assertIsNone(self.stop())

    def test_old_hit_is_reported_once_and_never_blocks(self):
        self.append("pw %s\n" % token())
        text = ctx_of(self.h("SessionStart", {"source": "startup"}))
        self.assertIn("already there before this session", text)
        self.assertIn("CLAUDE.md line 4", text)
        self.assertNotIn(token(), text)
        self.assertEqual(ctx_of(self.bash()), "")
        self.assertIsNone(self.stop())
        again = ctx_of(self.h("SessionStart", {"source": "resume"}))
        self.assertNotIn("CLAUDE.md line", again)
        other = ctx_of(self.h("SessionStart", {"source": "startup"}, session=OTHER))
        self.assertNotIn("CLAUDE.md line", other)

    def test_compact_does_not_swallow_a_new_hit_into_the_baseline(self):
        self.h("SessionStart", {"source": "startup"})
        self.append("pw %s\n" % token())
        self.h("SessionStart", {"source": "compact"})
        self.assertEqual(self.stop()["decision"], "block")

    def test_background_write_between_sessions(self):
        self.h("SessionStart", {"source": "startup"})
        self.append("pw %s\n" % token())
        text = ctx_of(self.h("SessionStart", {"source": "startup"}, session=OTHER))
        self.assertIn("CLAUDE.md line 4 holds what looks like", text)
        self.assertIsNone(self.stop(session=OTHER))

    def test_weak_hit_never_blocks(self):
        self.h("SessionStart", {"source": "startup"})
        self.append("password = Plum" + "Tree42x\n")
        self.assertIn("line 4 holds what looks like", ctx_of(self.bash()))
        self.assertIsNone(self.stop())

    def test_no_data_folder_gives_context_and_never_blocks(self):
        self.append("pw %s\n" % token())
        def run(event, payload):
            return self.h(event, payload, CLAUDE_PLUGIN_DATA="")
        r = run("PostToolUse", {"tool_name": "Bash", "tool_input": {"command": "x"}})
        self.assertIn("CLAUDE.md line 4", ctx_of(r))
        self.assertEqual(run("Stop", {}).stdout.strip(), "")

    def test_nothing_stored_but_hashes_and_key_is_private(self):
        self.h("SessionStart", {"source": "startup"})
        self.append("pw %s\n" % token())
        self.bash()
        self.stop()
        for dirpath, _, names in os.walk(self.data):
            for name in names:
                with open(os.path.join(dirpath, name), "rb") as f:
                    self.assertNotIn(token().encode(), f.read())
        for dirpath, _, names in os.walk(self.data):
            if "backstop.key" in names:
                mode = stat.S_IMODE(os.stat(os.path.join(dirpath, "backstop.key")).st_mode)
                if sys.platform != "win32":  # docs/limits.md, Native Windows: access lists, not mode 0600
                    self.assertEqual(mode, 0o600)
                return
        self.fail("no key file")

    def test_outside_project_hit_is_new_only_and_never_edited(self):
        cfg = os.path.join(self.home, "CLAUDE.md")
        with open(cfg, "w") as f:
            f.write("pw %s\n" % token())
        first = ctx_of(self.h("SessionStart", {"source": "startup"}))
        self.assertNotIn("CLAUDE.md line", first)
        with open(cfg, "a") as f:
            f.write("pw2 %s\n" % token())
        second = ctx_of(self.h("SessionStart", {"source": "startup"}, session=OTHER))
        self.assertIn("CLAUDE.md line 2 holds what looks like", second)
        with open(cfg) as f:
            self.assertIn(token(), f.read())

    def test_outside_hit_survives_a_tree_scan_and_is_not_new_later(self):
        with open(os.path.join(self.home, "CLAUDE.md"), "w") as f:
            f.write("pw %s\n" % token())
        self.h("SessionStart", {"source": "startup"})
        self.bash()
        self.stop()
        later = ctx_of(self.h("SessionStart", {"source": "startup"}, session=OTHER))
        self.assertNotIn("CLAUDE.md line", later)

    def test_above_the_project_after_bash_context_then_one_block(self):
        self.h("SessionStart", {"source": "startup"})
        above = os.path.join(os.path.realpath(self.tmp), "CLAUDE.md")
        with open(above, "w") as f:
            f.write("# Above\npw %s\n" % token())
        r = self.bash("cp notes.txt ../CLAUDE.md")
        text = ctx_of(r)
        self.assertIn(scrubbed(above, 120) + " line 2 holds what looks like a .env value", text)
        self.assertIn("Do not edit it yourself; tell the person which file and line, and that it "
                      "is loaded into every session.", text)
        self.assertNotIn(token(), r.stdout)
        self.assertEqual(self.stop()["decision"], "block")
        self.assertIsNone(self.stop(active=True))
        self.assertIsNone(self.stop())
        with open(above) as f:
            self.assertIn(token(), f.read())

    def test_stop_hook_active_alone_never_blocks(self):
        self.h("SessionStart", {"source": "startup"})
        self.append("pw %s\n" % token())
        self.assertIsNone(self.stop(active=True))
        self.assertEqual(self.stop()["decision"], "block")

    def test_value_added_to_env_after_it_was_written(self):
        self.h("SessionStart", {"source": "startup"})
        self.append("the staging box uses PlumTree42x\n")
        self.assertEqual(ctx_of(self.bash()), "")
        self.append("STAGING_PASSWORD=PlumTree42x\n", os.path.join(self.proj, ".env"))
        text = ctx_of(self.bash())
        self.assertIn("CLAUDE.md line 4 holds what looks like a .env value", text)
        self.assertNotIn("PlumTree42x", text)
        self.assertEqual(self.stop()["decision"], "block")

    def test_wording_inside_the_project(self):
        self.h("SessionStart", {"source": "startup"})
        self.append("pw %s\n" % token())
        text = ctx_of(self.bash())
        self.assertIn("say-once: CLAUDE.md line 4 holds what looks like a .env value. Anything in "
                      "this file is loaded into every session and may be committed. Finish the "
                      "step you just took by replacing it with where the secret lives (e.g. 'in "
                      ".env as API_TOKEN'). If you leave it, tell the person now which line "
                      "holds it.", text)

    def test_placeholders_are_not_hits(self):
        self.h("SessionStart", {"source": "startup"})
        self.append("key sk-" + "x" * 24 + "\nAPI_KEY=your-api-key-here\nAPI_KEY=<token>\n"
                    "password: changeme\nthe token is in .env as API_TOKEN\n")
        self.assertEqual(ctx_of(self.bash()), "")
        self.assertIsNone(self.stop())

    def test_cap_note_once(self):
        self.h("SessionStart", {"source": "startup"})
        for i in range(55):
            self.write("d%d/CLAUDE.md" % i, "x\n")
        self.assertIn("stopped at its limit", ctx_of(self.bash()))
        self.assertNotIn("stopped at its limit", ctx_of(self.bash()))

    def test_skipped_folders(self):
        self.h("SessionStart", {"source": "startup"})
        for d in ("node_modules/p", ".git/x", ".worktrees/w", ".venv"):
            self.write(d + "/CLAUDE.md", "pw %s\n" % token())
        self.assertEqual(ctx_of(self.bash()), "")
        self.write(".github/CLAUDE.md", "pw %s\n" % token())
        self.assertIn(".github/CLAUDE.md line 1", ctx_of(self.bash()))

    def test_message_scrubs_the_path(self):
        self.h("SessionStart", {"source": "startup"})
        self.write("sub%s/CLAUDE.md" % "", "")
        os.makedirs(os.path.join(self.proj, token()))
        self.write(token() + "/CLAUDE.md", "pw %s\n" % token())
        r = self.bash()
        self.assertIn("line 1", ctx_of(r))
        self.assertNotIn(token(), r.stdout)


class Noise(Base):
    def hits(self, text):
        with open(self.md, "w") as f:
            f.write(text)
        return backstop.judge_file(text, [])

    def test_this_repos_own_claude_md(self):
        with open(os.path.join(support.REPO, "CLAUDE.md")) as f:
            self.assertEqual(self.hits(f.read()), [])

    def test_hashes_uuids_and_placeholders(self):
        text = ("Fixed in commit %s and %s.\nSee id %s.\nUse sk-%s as a placeholder.\n"
                "Token: <your-token>\n" % (sha(40), sha(7), UUID, "x" * 30))
        self.assertEqual(self.hits(text), [])

    def test_a_40_kib_realistic_file(self):
        para = ("## Build\n\nRun `make test` before every push. The CI runs on Python 3.9 and "
                "3.12; see docs/ci.md. Commit %s fixed the flaky test (issue #482, release "
                "v2.14.1). Set `LOG_LEVEL=debug` or pass `--timeout=30`. The token lives in "
                ".env as API_TOKEN and the password in the vault.\n\n")
        text = "".join(para % sha(40) for _ in range(140))
        self.assertGreater(len(text), 40 * 1024)
        self.assertEqual(self.hits(text), [])

    def test_a_real_secret_in_that_file_is_found(self):
        text = "# Notes\n\nline\nuse " + "gh" + "p_" + "A1b2" * 9 + " now\n"
        found = self.hits(text)
        self.assertEqual([(n, s) for n, s, _, _ in found], [(4, True)])


class Judge(unittest.TestCase):
    def test_judge_text_places_spans(self):
        value = token()
        kinds, spans = guard.judge_text("a b " + value + " c", [value])
        self.assertEqual(kinds, [".env value"])
        self.assertEqual(spans, [(4, 4 + len(value))])

    def test_judge_text_ids_do_not_count(self):
        self.assertEqual(guard.judge_text("commit " + sha(40) + " " + UUID, []), ([], []))

    def test_modules_order(self):
        from say_once import main
        self.assertEqual(main.MODULES[-3:], ("tidy", "store", "backstop"))


if __name__ == "__main__":
    unittest.main()
