# The command-line parser every say-once command uses. A comment, not a docstring: secrets.own_text
# reads the loaded modules' strings, so this file holds exactly the strings main.py held.

import argparse
import re
import sys

# A tuple of words, joined when printed: secrets.own_text collects string constants, not the
# words of a tuple, so this hint adds nothing to what the scrubber treats as the plugin's own text.
_ADD_BY_HINT = ("--by", "is", "person", "or", "claude;", "the", "name", "of", "who", "decided", "it",
                "goes", "in", "--said-by")


class Parser(argparse.ArgumentParser):
    """An ArgumentParser that never echoes a rejected value: it names the option only."""

    def error(self, message):
        m = re.match(r"argument ([^:]+):", message)
        if m:
            what = "a bad value for %s" % m.group(1).split("/")[0]
        elif message.startswith("unrecognized arguments"):
            what = "an unknown option or extra argument"
        elif message.startswith("the following arguments are required"):
            # Only option names follow; argparse never puts a value here.
            names = [w.strip(",") for w in message.split(":", 1)[1].split()]
            what = "missing " + ", ".join(n for n in names if re.match(r"^-{0,2}[A-Za-z_-]+$", n))
        else:
            what = "invalid arguments"
        if self.prog == "say-once add" and m and m.group(1).split("/")[0] == "--by":
            what += "; " + " ".join(_ADD_BY_HINT)
        sys.stderr.write("%s: %s (see %s --help)\n" % (self.prog, what, self.prog))
        raise SystemExit(2)
