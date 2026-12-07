"""S8 lane "keyword help": `say-once add --help` says what a keyword scope does."""

import contextlib
import io
import unittest

from support import ProjectCase

from say_once import main, secrets


def _help():
    out = io.StringIO()
    with contextlib.redirect_stdout(out), contextlib.suppress(SystemExit):
        main.run_cli(["add", "--help"])
    return " ".join(out.getvalue().split())


class KeywordHelp(ProjectCase):
    def test_add_help_states_both_sentences(self):
        text = _help()
        self.assertIn("A --keyword brings the rule back only when that exact word is in the "
                      "person's message, so a convention gets no keyword.", text)
        self.assertIn("A project-wide convention is saved without scope, even when it names a "
                      "command:", text)
        self.assertIn("data conventions (time zones such as UTC, units, money in cents, naming).",
                      text)

    def test_help_text_is_not_plugin_own_text(self):
        self.assertNotIn("brings the rule back", " ".join(secrets.own_text()))


if __name__ == "__main__":
    unittest.main()
