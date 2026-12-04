"""The hooks end to end through bin/say-once: recall, cues, Stop backstop, guard, re-scan."""

import json
import os
import unittest

from support import UUID, ProjectCase, gh_token, tokens


def context(result):
    if not result.stdout.strip():
        return ""
    return json.loads(result.stdout)["hookSpecificOutput"].get("additionalContext", "")


class SessionStart(ProjectCase):
    def test_protocol_without_rules(self):
        r = self.hook("SessionStart", {"source": "startup"})
        self.assertEqual(r.returncode, 0, r.stderr)
        ctx = context(r)
        self.assertIn("say-once add", ctx)
        self.assertNotIn("Agreed rules", ctx)
        self.assertFalse(os.path.exists(os.path.join(self.proj, ".say-once")))

    def test_protocol_is_short(self):
        from say_once import remember
        self.assertLessEqual(len(remember.PROTOCOL), 600)

    def test_recall_then_block_on_disk(self):
        rule_id = self.add("Run the tests with make test")
        ctx = context(self.hook("SessionStart", {"source": "startup"}))
        self.assertIn("Run the tests with make test (why: the npm script is broken; said by "
                      "the person", ctx)
        self.assertIn(rule_id, ctx)
        self.assertIn("differs from the store", ctx)
        out = self.cli("block").stdout
        block = out[out.index("<!-- say-once:start -->"):]
        self.write("CLAUDE.md", "# P\n\n" + block)
        ctx = context(self.hook("SessionStart", {"source": "startup"}))
        self.assertNotIn("Run the tests with make test", ctx)
        self.assertNotIn("differs from the store", ctx)

    def test_block_differs_said_once_per_block(self):
        """Review finding 6: neutral words, at most once per distinct block in a session."""
        from say_once import remember
        from say_once.main import Ctx
        ctx = Ctx(self.proj, self.data, UUID, None)
        line = ("say-once: the agreed-rules block in CLAUDE.md differs from the store; "
                "`say-once block` prints the current one if the person wants it updated.")
        self.add("rule a")
        self.assertIn(line, remember.on_SessionStart({"source": "startup"}, ctx)["context"])
        self.assertNotIn(line, remember.on_SessionStart({"source": "resume"}, ctx)["context"])
        self.add("rule b")
        self.assertIn(line, remember.on_SessionStart({"source": "resume"}, ctx)["context"])
        self.assertNotIn(line, remember.on_SessionStart({"source": "compact"}, ctx)["context"])
        other = Ctx(self.proj, self.data, "123e4567-e89b-42d3-a456-000000000000", None)
        self.assertIn(line, remember.on_SessionStart({"source": "startup"}, other)["context"])

    def test_scoped_rules_not_recalled_here(self):
        self.add("API uses snake_case", "--path", "api/**")
        self.assertNotIn("snake_case", context(self.hook("SessionStart", {})))

    def test_compact_resets_shown(self):
        from say_once import remember, state
        from say_once.main import Ctx
        ctx = Ctx(self.proj, self.data, UUID, None)
        keys = ("shown", "refused", "fails_refused")
        for key in keys:
            state.add_item(ctx, key, "r20261204-abcdef")
        state.set(ctx, "pending", 1)
        remember.on_SessionStart({"source": "resume"}, ctx)
        for key in keys:
            self.assertTrue(state.has_item(ctx, key, "r20261204-abcdef"))
        remember.on_SessionStart({"source": "compact"}, ctx)
        for key in keys:
            self.assertIsNone(state.get(ctx, key))
        self.assertEqual(state.get(ctx, "pending"), 1)

    def test_env_file_appended(self):
        env_file = os.path.join(self.tmp, "env.sh")
        with open(env_file, "w") as f:
            f.write("export OTHER=1\n")
        self.hook("SessionStart", {}, CLAUDE_ENV_FILE=env_file)
        with open(env_file) as f:
            self.assertEqual(f.read(), "export OTHER=1\nexport SAY_ONCE_PROJECT=%s\n" % self.proj)

    def test_attack9_hand_edited_rule_file(self):
        self.write(".env", "API_TOKEN=hand-edit-env-42\n")
        rule_id = self.add("a rule")
        path = os.path.join(self.proj, ".say-once", "rules", rule_id + ".json")
        with open(path) as f:
            rec = json.load(f)
        token = gh_token()
        rec["text"] = "uses hand-edit-env-42"
        rec["why"] = "because " + token
        rec["notes"] = "extra field"
        with open(path, "w") as f:
            json.dump(rec, f)
        broken = os.path.join(self.proj, ".say-once", "rules", "r20260101-abcdef.json")
        with open(broken, "w") as f:
            f.write("{not json " + token)
        r = self.hook("SessionStart", {})
        ctx = context(r)
        os.remove(broken)
        self.assertNowhere("hand-edit-env-42", r)
        self.assertNowhere(token, r)
        rec = self.read_rule(rule_id)
        self.assertNotIn("notes", rec)
        self.assertEqual(rec["source"]["session_id"], "unknown")
        self.assertIn(".env value", ctx)
        self.assertIn("github token", ctx)
        self.assertIn("1 unknown field", ctx)
        self.assertIn("r20260101-abcdef.json", ctx)


class Cues(ProjectCase):
    def pending(self):
        import glob
        for path in glob.glob(os.path.join(self.data, "*", "session-*.json")):
            with open(path) as f:
                return json.load(f).get("pending")
        return None

    def test_weak_cues_nudge_only(self):
        for prompt in ("don't forget the tests", "no, the other file", "always nice to see green",
                       "Actually, we use tabs"):
            with self.subTest(prompt=prompt):
                r = self.hook("UserPromptSubmit", {"prompt": prompt})
                self.assertIn("say-once add", context(r))
                self.assertIsNone(self.pending())

    def test_no_cue_no_output(self):
        r = self.hook("UserPromptSubmit", {"prompt": "what does api/app.py do?"})
        self.assertEqual(r.stdout, "")

    def test_strong_cues(self):
        from say_once.remember import cue_strength
        for prompt in ("From now on, use make test", "We decided to drop Redis",
                       "we agreed on tabs", "Remember that prod is read-only",
                       "In this project we use pnpm", "Let's keep the old API",
                       "leave the legacy folder alone", "Let’s keep it",
                       "Never push to main because CI deploys it"):
            with self.subTest(prompt=prompt):
                self.assertEqual(cue_strength(prompt), "strong")

    def test_stop_backstop(self):
        self.hook("UserPromptSubmit", {"prompt": "From now on use make test"})
        self.assertTrue(self.pending())
        r = self.hook("Stop", {"stop_hook_active": False})
        self.assertEqual(json.loads(r.stdout)["decision"], "block")
        self.assertIn("say-once add", json.loads(r.stdout)["reason"])
        self.assertEqual(self.hook("Stop", {"stop_hook_active": True}).stdout, "")
        self.assertEqual(self.hook("Stop", {"stop_hook_active": False}).stdout, "")

    def test_stop_never_when_active(self):
        self.hook("UserPromptSubmit", {"prompt": "We decided: tabs"})
        self.assertEqual(self.hook("Stop", {"stop_hook_active": True}).stdout, "")

    def test_save_clears_pending(self):
        for cmd in ('say-once add --text "x" --quote q --by person',
                    'cd api && /p/bin/say-once forget r20261204-abcdef',
                    'SAY_ONCE_PROJECT=/x say-once add --text y | cat'):
            with self.subTest(cmd=cmd[:20]):
                self.hook("UserPromptSubmit", {"prompt": "From now on use make test"})
                self.hook("PostToolUse", {"tool_name": "Bash", "tool_input": {"command": cmd}})
                self.assertFalse(self.pending())
                self.assertEqual(self.hook("Stop", {"stop_hook_active": False}).stdout, "")

    def test_other_commands_do_not_clear(self):
        from say_once.remember import is_save_command
        for cmd in ("say-once list", "echo say-once add", "grep 'say-once add' x"):
            self.assertFalse(is_save_command(cmd))

    def test_attack8_hook_input_never_stored(self):
        token = gh_token()
        payloads = [
            ("UserPromptSubmit", {"prompt": "From now on our key is " + token}),
            ("PostToolUse", {"tool_name": "Bash", "tool_input": {"command": "echo " + token},
                             "tool_response": {"stdout": token}}),
            ("PostToolUse", {"tool_name": "Write", "tool_input": {"file_path": "a",
                                                                  "content": token}}),
            ("Stop", {"stop_hook_active": False, "last_assistant_message": token}),
        ]
        for event, payload in payloads:
            r = self.hook(event, payload)
            self.assertEqual(r.returncode, 0)
            self.assertNowhere(token, r)
        self.assertTrue(os.path.isdir(self.data))


class Guard(ProjectCase):
    def pre(self, tool, tool_input):
        return self.hook("PreToolUse", {"tool_name": tool, "tool_input": tool_input})

    def denied(self, r):
        if not r.stdout.strip():
            return None
        out = json.loads(r.stdout)["hookSpecificOutput"]
        self.assertEqual(out["permissionDecision"], "deny")
        return out["permissionDecisionReason"]

    def test_attack10_store_is_read_only(self):
        store = os.path.join(self.proj, ".say-once", "rules", "x.json")
        for tool, ti in (("Edit", {"file_path": store, "old_string": "a", "new_string": "b"}),
                         ("Write", {"file_path": ".say-once/rules/x.json", "content": "{}"}),
                         ("MultiEdit", {"file_path": store, "edits": []}),
                         ("NotebookEdit", {"notebook_path": ".say-once/x.ipynb"})):
            with self.subTest(tool=tool):
                self.assertIn("only through `say-once`", self.denied(self.pre(tool, ti)))
        for cmd in ("echo '{}' > .say-once/rules/x.json", "cat x >> ./.say-once/rules/y.json",
                    "echo x | tee .say-once/rules/x.json", "echo x | tee -a .say-once/a",
                    "sed -i 's/a/b/' .say-once/rules/x.json",
                    "sed -i.bak -e 's/a/b/' .say-once/rules/x.json"):
            with self.subTest(cmd=cmd):
                self.assertIsNotNone(self.denied(self.pre("Bash", {"command": cmd})))

    def test_reads_are_allowed(self):
        for cmd in ("cat .say-once/rules/x.json", "ls .say-once", "say-once list",
                    "sed -n 1p .say-once/rules/x.json", "grep -r make .say-once > /tmp/out"):
            with self.subTest(cmd=cmd):
                self.assertIsNone(self.denied(self.pre("Bash", {"command": cmd})))
        self.assertIsNone(self.denied(self.pre("Write", {"file_path": "CLAUDE.md",
                                                         "content": "# Rules\n- use make\n"})))

    def test_attack10_secret_into_claude_md(self):
        for name, value, needle in tokens():
            cases = [
                ("Write", {"file_path": os.path.join(self.proj, "CLAUDE.md"),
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
                    r = self.pre(tool, ti)
                    self.assertIn("secret", self.denied(r))
                    self.assertNowhere(needle, r)

    def test_env_value_into_claude_md(self):
        self.write(".env", "API_TOKEN=guard-env-val-33\n")
        r = self.pre("Edit", {"file_path": "CLAUDE.md", "old_string": "a",
                              "new_string": "token guard-env-val-33"})
        self.assertIn(".env value", self.denied(r))
        self.assertNowhere("guard-env-val-33", r)

    def test_other_files_untouched(self):
        token = gh_token()
        self.assertIsNone(self.denied(self.pre("Write", {"file_path": "src/a.py",
                                                         "content": token})))


if __name__ == "__main__":
    unittest.main()
