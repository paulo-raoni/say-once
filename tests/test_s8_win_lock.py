"""S8 W1: the session-state lock works on POSIX (flock) and on native Windows (msvcrt.locking).

The two-process tests run the real lock of whatever OS runs them. The Windows code path is also
run anywhere, against a fake msvcrt module handed to the helpers (no reload of say_once.state).
"""

import errno
import os
import subprocess
import sys
import tempfile
import time
import unittest
from unittest import mock

import support  # noqa: F401
from support import LIB

from say_once import state
from say_once.main import Ctx  # noqa: F401  (every module imports on Windows)

HOLDER = r"""
import sys, time
sys.path.insert(0, sys.argv[1])
from say_once import state
with state.locked(sys.argv[2]):
    print("held", flush=True)
    if sys.argv[3] == "hold":
        time.sleep(float(sys.argv[4]))
    else:
        time.sleep(60)
"""

WAITER = r"""
import sys, time
sys.path.insert(0, sys.argv[1])
from say_once import state
t = time.time()
with state.locked(sys.argv[2]):
    print("%.3f" % (time.time() - t), flush=True)
"""


class FakeMsvcrt:
    """Records the calls; the first `busy` tries of LK_NBLCK fail with `err`."""
    LK_UNLCK, LK_LOCK, LK_NBLCK = 0, 1, 2

    def __init__(self, busy=0, err=errno.EACCES):
        self.busy, self.err, self.calls = busy, err, []

    def locking(self, fd, mode, nbytes):
        self.calls.append((mode, nbytes, os.lseek(fd, 0, os.SEEK_CUR)))
        if mode == self.LK_NBLCK and self.busy > 0:
            self.busy -= 1
            raise OSError(self.err, "busy")


def run(code, *args, **kw):
    proc = subprocess.Popen([sys.executable, "-B", "-c", code, LIB] + list(args),
                            stdout=subprocess.PIPE, text=True, **kw)
    return proc


class RealLock(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="so-lock-")
        self.addCleanup(__import__("shutil").rmtree, self.tmp, True)
        self.path = os.path.join(self.tmp, "session-x.json")

    def test_second_process_waits_for_the_first(self):
        holder = run(HOLDER, self.path, "hold", "0.3")
        self.addCleanup(holder.stdout.close)
        self.addCleanup(holder.wait)
        self.assertEqual(holder.stdout.readline().strip(), "held")
        started = time.time()
        waiter = run(WAITER, self.path)
        waited = float(waiter.communicate(timeout=10)[0])
        self.assertGreaterEqual(waited, 0.1)
        self.assertGreaterEqual(time.time() - started, 0.1)

    def test_a_killed_holder_does_not_keep_the_lock(self):
        holder = run(HOLDER, self.path, "forever")
        self.addCleanup(holder.stdout.close)
        self.addCleanup(holder.wait)
        self.assertEqual(holder.stdout.readline().strip(), "held")
        holder.kill()
        holder.wait()
        deadline = time.time() + 5
        waiter = run(WAITER, self.path)
        waited = float(waiter.communicate(timeout=10)[0])
        self.assertLess(time.time(), deadline)
        self.assertLess(waited, 5)

    def test_state_set_and_add_item_still_work(self):
        ctx = mock.Mock(data_dir=self.tmp, session_id="s")
        state.set(ctx, "n", 3)
        state.add_item(ctx, "l", "a")
        state.reset(ctx, "n")
        self.assertIsNone(state.get(ctx, "n"))
        self.assertTrue(state.has_item(ctx, "l", "a"))


class NtPath(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="so-lock-")
        self.addCleanup(__import__("shutil").rmtree, self.tmp, True)
        self.fd = os.open(os.path.join(self.tmp, "f.lock"), os.O_RDWR | os.O_CREAT, 0o600)
        self.addCleanup(os.close, self.fd)

    def test_retries_on_contention_then_takes_the_lock(self):
        for err in (errno.EACCES, 36):
            fake = FakeMsvcrt(busy=3, err=err)
            sleeps = []
            state._lock_nt(self.fd, fake, sleep=sleeps.append)
            self.assertEqual(len(fake.calls), 4)
            self.assertEqual(len(sleeps), 3)
            self.assertTrue(all(c[0] == fake.LK_NBLCK for c in fake.calls))

    def test_any_other_error_is_raised_at_once(self):
        fake = FakeMsvcrt(busy=5, err=errno.EBADF)
        with self.assertRaises(OSError) as cm:
            state._lock_nt(self.fd, fake, sleep=lambda s: self.fail("slept"))
        self.assertEqual(cm.exception.errno, errno.EBADF)
        self.assertEqual(len(fake.calls), 1)

    def test_lock_and_unlock_use_the_same_region_from_offset_zero(self):
        os.lseek(self.fd, 5, os.SEEK_SET)  # a moved position must not move the region
        fake = FakeMsvcrt()
        state._lock_nt(self.fd, fake)
        os.lseek(self.fd, 7, os.SEEK_SET)
        state._unlock_nt(self.fd, fake)
        (m1, n1, p1), (m2, n2, p2) = fake.calls
        self.assertEqual((m1, m2), (fake.LK_NBLCK, fake.LK_UNLCK))
        self.assertEqual((n1, p1), (n2, p2))
        self.assertEqual(p1, 0)

    def test_locked_on_nt_unlocks_after_the_body_not_before(self):
        events = []
        fake = FakeMsvcrt()
        real = fake.locking
        fake.locking = lambda fd, mode, n: (events.append(mode), real(fd, mode, n))[1]
        path = os.path.join(self.tmp, "session-y.json")
        with mock.patch.dict(sys.modules, {"msvcrt": fake}), mock.patch.object(os, "name", "nt"):
            with state.locked(path):
                events.append("body")
        self.assertEqual(events, [fake.LK_NBLCK, "body", fake.LK_UNLCK])

    def test_locked_on_nt_does_not_unlock_a_lock_it_never_got(self):
        fake = FakeMsvcrt(busy=1, err=errno.EBADF)
        path = os.path.join(self.tmp, "session-z.json")
        with mock.patch.dict(sys.modules, {"msvcrt": fake}), mock.patch.object(os, "name", "nt"):
            with self.assertRaises(OSError):
                with state.locked(path):
                    self.fail("body ran")
        self.assertEqual([c[0] for c in fake.calls], [fake.LK_NBLCK])


if __name__ == "__main__":
    unittest.main()
