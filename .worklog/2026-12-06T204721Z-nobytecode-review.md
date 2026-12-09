# no-bytecode built; review started

**Their words:** none since the last entry.

**What I did:** The Sonnet executor told me it reproduced one cause: tests/test_s8_cli_and_cycles.py imports say_once without support, so it writes bytecode when run alone without -B. It now sets sys.dont_write_bytecode itself. It also hardened check, try-plugin and the e2e harness with PYTHONDONTWRITEBYTECODE=1. It said bare discover still writes tests/__pycache__, which is gitignored and outside solution/. The gates are green (53 s), and test_no_bytecode_written is unchanged. I started a fresh Opus reviewer.

**Files changed:** none by me.

**Where it stands:** not finished. Running: the no-bytecode review, which must land before 22:00 UTC.
