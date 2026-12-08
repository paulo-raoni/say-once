"""The parallel runner, tested on small fixture modules in a temp folder (never the real suite)."""
import contextlib
import importlib.util
import io
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

RUNNER = os.path.join(os.path.dirname(os.path.abspath(__file__)), "run_parallel.py")

PASSING = "import unittest\nclass T(unittest.TestCase):\n    def test_a(self): pass\n    def test_b(self): pass\n"
FAILING = "import unittest\nclass T(unittest.TestCase):\n    def test_a(self): self.fail('boom')\n"
IMPORT_ERROR = "import no_such_module_anywhere\n"
NO_TESTS = "import unittest\nclass T(unittest.TestCase):\n    pass\n"
SELF_KILL = "import os\nos._exit(9)\n"
# A clean OK summary, then the process exits 3 at shutdown: only the exit-code check can catch it.
OK_THEN_EXIT = ("import atexit, os, unittest\natexit.register(lambda: os._exit(3))\n"
                "class T(unittest.TestCase):\n    def test_a(self): pass\n")


def stamped(tag, secs):
    """A module that appends its start and end times to stamps-<tag>.txt beside it, and takes `secs` seconds."""
    return ("import os, time, unittest\n"
            "F = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'stamps-" + tag + ".txt')\n"
            "def put(what):\n"
            "    with open(F, 'a') as f: f.write('%s " + tag + " %r\\n' % (what, time.time()))\n"
            "class T(unittest.TestCase):\n"
            "    def test_a(self):\n"
            "        put('start'); time.sleep(" + repr(secs) + "); put('end')\n")


class RunnerCase(unittest.TestCase):
    def setUp(self):
        self.dir = tempfile.mkdtemp(prefix="runner-fixture-")
        self.addCleanup(shutil.rmtree, self.dir, True)

    def add(self, name, body):
        with open(os.path.join(self.dir, name), "w") as f:
            f.write(body)

    def run_runner(self, *extra):
        p = subprocess.run([sys.executable, "-B", RUNNER, "--folder", self.dir] + list(extra),
                           stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                           universal_newlines=True, timeout=120)
        return p.returncode, p.stdout


class Passing(RunnerCase):
    def test_a_passing_set_exits_zero_with_the_counts(self):
        self.add("test_one.py", PASSING)
        self.add("test_two.py", PASSING)
        rc, out = self.run_runner("-j", "2")
        self.assertEqual(rc, 0, out)
        self.assertIn("2 modules, 4 tests, 0 failures, 0 errors, 0 skipped", out)

    def test_j1_runs_the_same_set(self):
        self.add("test_one.py", PASSING)
        self.add("test_two.py", PASSING)
        rc, out = self.run_runner("-j", "1")
        self.assertEqual(rc, 0, out)
        self.assertIn("4 tests", out)

    def test_verbose_is_passed_through(self):
        self.add("test_one.py", PASSING)
        rc, out = self.run_runner("-v")
        self.assertEqual(rc, 0, out)
        self.assertIn("test_a (test_one.T", out)


class Timed(RunnerCase):
    def stamps(self):
        got = {}
        # One file per module: on Windows two processes appending to one file can interleave.
        for name in sorted(os.listdir(self.dir)):
            if name.startswith("stamps-"):
                with open(os.path.join(self.dir, name)) as f:
                    for line in f:
                        what, tag, t = line.split()
                        got[(what, tag)] = float(t)
        return got

    def test_a_timed_module_starts_only_after_all_others_have_ended(self):
        for i in range(3):
            self.add("test_plain%d.py" % i, stamped("plain%d" % i, 0.6))
        self.add("test_slowclock.py", stamped("timed", 0.1))
        rc, out = self.run_runner("-j", "4", "--timed", "test_slowclock.py")
        self.assertEqual(rc, 0, out)
        got = self.stamps()
        last_plain_end = max(got[("end", "plain%d" % i)] for i in range(3))
        self.assertGreaterEqual(got[("start", "timed")], last_plain_end)

    def test_timed_modules_do_not_overlap_each_other(self):
        self.add("test_t1.py", stamped("t1", 0.3))
        self.add("test_t2.py", stamped("t2", 0.3))
        rc, out = self.run_runner("-j", "4", "--timed", "test_t1.py,test_t2.py")
        self.assertEqual(rc, 0, out)
        got = self.stamps()
        first, second = sorted(("t1", "t2"), key=lambda t: got[("start", t)])
        self.assertGreaterEqual(got[("start", second)], got[("end", first)])


class Failing(RunnerCase):
    def test_a_module_that_exits_zero_with_no_summary(self):
        out = self.check_fails("test_bad.py", "import os\nos._exit(0)\n")
        self.assertIn("no unittest summary", out)

    def check_fails(self, name, body):
        self.add("test_good.py", PASSING)
        self.add(name, body)
        rc, out = self.run_runner()
        self.assertNotEqual(rc, 0, out)
        self.assertIn("FAILED MODULE " + name, out)
        self.assertNotIn("FAILED MODULE test_good.py", out)
        return out

    def test_a_failing_test(self):
        self.check_fails("test_bad.py", FAILING)

    def test_an_import_error(self):
        self.check_fails("test_bad.py", IMPORT_ERROR)

    def test_a_module_with_zero_tests(self):
        out = self.check_fails("test_bad.py", NO_TESTS)
        self.assertIn("zero tests", out)

    def test_a_module_that_kills_its_own_process(self):
        self.check_fails("test_bad.py", SELF_KILL)

    def test_a_module_that_prints_ok_then_exits_non_zero(self):
        out = self.check_fails("test_bad.py", OK_THEN_EXIT)
        self.assertIn("exit code 3", out)

    def test_a_timeout_is_a_failure(self):
        self.add("test_slow.py", "import time, unittest\nclass T(unittest.TestCase):\n"
                                 "    def test_a(self): time.sleep(60)\n")
        rc, out = self.run_runner("--timeout", "2")
        self.assertNotEqual(rc, 0, out)
        self.assertIn("timed out", out)

    def test_failing_modules_print_first(self):
        self.add("test_a_good.py", PASSING)
        self.add("test_z_bad.py", FAILING)
        rc, out = self.run_runner()
        self.assertLess(out.index("===== FAIL: test_z_bad.py"), out.index("===== ok: test_a_good.py"))


def load_runner():
    spec = importlib.util.spec_from_file_location("run_parallel_under_test", RUNNER)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class Dropped(RunnerCase):
    """A module that is found but whose worker dies must never give a green exit (in-process, patched)."""

    def run_patched(self, exc):
        self.add("test_one.py", PASSING)
        self.add("test_two.py", PASSING)
        mod = load_runner()
        real = mod.run_module

        def flaky(folder, name, flags, timeout):
            if name == "test_one.py":
                raise exc
            return real(folder, name, flags, timeout)
        mod.run_module = flaky
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            rc = mod.main(["--folder", self.dir, "-j", "1"])
        return rc, buf.getvalue()

    def test_an_exception_in_one_module_is_a_failed_result_and_the_rest_still_run(self):
        rc, out = self.run_patched(OSError("too many open files"))
        self.assertEqual(rc, 1, out)
        self.assertIn("FAILED MODULE test_one.py", out)
        self.assertIn("too many open files", out)
        self.assertIn("===== ok: test_two.py", out)

    def test_a_module_found_but_never_reported_fails_the_run(self):
        # SystemExit is not an Exception: it kills the worker thread, so only the count check can catch it.
        rc, out = self.run_patched(SystemExit(0))
        self.assertEqual(rc, 1, out)
        self.assertIn("FAILED MODULE test_one.py: found but never reported", out)


class Usage(RunnerCase):
    def test_no_module_found(self):
        rc, out = self.run_runner()
        self.assertEqual(rc, 1, out)
        self.assertIn("no test*.py module", out)

    def test_other_arguments_are_rejected(self):
        self.add("test_one.py", PASSING)
        rc, out = self.run_runner("-k", "x")
        self.assertEqual(rc, 2, out)
        self.assertIn("unsupported", out)


if __name__ == "__main__":
    unittest.main()
