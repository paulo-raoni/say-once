"""Gap 5: a `;` (or `|`, `&&`) inside quotes does not cut a Bash command in two.

Before the fix, `say-once add --text "Use pnpm; not npm" ...` was cut inside the quotes, so the
save was not recognised: Stop blocked with "nothing was saved" after a successful save, and the
contradiction check after the save was skipped.
"""

import datetime
import json
import unittest

from support import UUID, ProjectCase

from say_once import enforce, remember, tidy
from say_once import store as store_mod
from say_once.main import Ctx

T0 = datetime.datetime(2026, 12, 10, 10, 0, 0, tzinfo=datetime.timezone.utc)
# The form Claude runs: the plugin path in double quotes, then the rule with a `;` in it.
SAVE = ('"${CLAUDE_PLUGIN_ROOT}/bin/say-once" add --text "Use pnpm; never npm" '
        '--quote "use pnpm; not npm" --by person')


class Splitter(unittest.TestCase):
    def test_quoted_separator_does_not_cut(self):
        self.assertTrue(remember.is_save_command(SAVE))
        self.assertTrue(remember.is_save_command(
            "\"/p/bin/say-once\" add --text 'a | b && c' --quote q --by person"))

    def test_unquoted_separators_still_cut(self):
        self.assertEqual(len(remember._split_segments('echo "a;b" ; ls && pwd | cat')), 4)

    def test_lifts_inside_a_quoted_shell_are_still_found(self):
        self.assertIn(("unblock", "r20261204-abcdef"), enforce.lift_targets(
            'bash -c "true; say-once unblock r20261204-abcdef"'))

    def test_unbalanced_quote_falls_back_to_cutting_everywhere(self):
        self.assertIn(("unblock", "r20261204-abcdef"), enforce.lift_targets(
            "echo 'x; say-once unblock r20261204-abcdef"))


class ThroughTheHooks(ProjectCase):
    def test_stop_does_not_block_after_a_save_with_a_semicolon(self):
        self.hook("UserPromptSubmit", {"prompt": "From now on use pnpm; never npm."})
        self.hook("PostToolUse", {"tool_name": "Bash", "tool_input": {"command": SAVE},
                                  "tool_response": {"stdout": "saved r20261210-abcdef\n"}})
        r = self.hook("Stop", {"stop_hook_active": False})
        self.assertNotIn("nothing was saved", r.stdout)
        if r.stdout.strip():
            self.assertNotEqual(json.loads(r.stdout).get("decision"), "block")

    def test_contradiction_check_runs(self):
        ctx = Ctx(self.proj, self.data, UUID, T0)
        store = store_mod.Store(self.proj, now=T0)
        store.add({"text": "Use npm for installs", "source": {"session_id": UUID, "quote": "q"}})
        store = store_mod.Store(self.proj, now=T0 + datetime.timedelta(minutes=1))
        new = store.add({"text": "Use pnpm; never npm",
                         "source": {"session_id": UUID, "quote": "q"}})["id"]
        ans = tidy.on_PostToolUse({"tool_name": "Bash", "tool_input": {"command": SAVE},
                                   "tool_response": {"stdout": "saved %s\n" % new}}, ctx)
        self.assertIn("may replace", (ans or {}).get("context", ""))


if __name__ == "__main__":
    unittest.main()
