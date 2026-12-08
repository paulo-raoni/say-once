"""Runs the fast suite with one process per test module, as many at once as there are cores.

Usage, from the repository root:  python3 -B tests/run_parallel.py [-j N] [--folder DIR] [--timeout S] [-v|-q|-f|-b|-c]

Each tests/test*.py module runs as `python -B -m unittest discover -s <folder> -p <module>` in its own
process, so imports behave as in the serial run. Output is buffered and printed whole, failing modules
first, then one summary line. The exit code is non-zero if any module fails, errors, crashes, times
out or runs zero tests, or if no module is found. -j 1 runs the modules one at a time, in order. The modules in TIMED_MODULES
(wall-clock assertions) run alone, after all the others. The environment
is passed through unchanged. The serial command `python3 -B -m unittest discover -s tests` still works.
Python 3.9, standard library only.
"""
import argparse
import os
import re
import signal
import subprocess
import sys
import threading
import time
import traceback

sys.dont_write_bytecode = True

PASS_THROUGH = ("-v", "-q", "-f", "-b", "-c")
DEFAULT_TIMEOUT = 300
# Modules that hold wall-clock assertions. They run one at a time, after every other module has
# finished, with nothing else running, because a loaded runner makes a timing limit fail without any
# fault in the code (seen on 3-4 core CI machines). A module added here must also hold such an assertion.
TIMED_MODULES = ("test_s8_fix_secret_nested.py", "test_hardening_3.py", "test_s8_redteam.py",
                 "test_blind_b.py")
RAN = re.compile(r"^Ran (\d+) tests? in ", re.M)
RESULT = re.compile(r"^(OK|FAILED)(?: \((.*)\))?\s*$", re.M)


def _count(detail, key):
    m = re.search(r"(?<![\w ])%s=(\d+)" % re.escape(key), detail or "")
    return int(m.group(1)) if m else 0


def parse(output):
    """Counts from unittest's own text: (ran, failures, errors, skipped, failed_line_seen) or None if no Ran line."""
    ran = RAN.findall(output)
    if not ran:
        return None
    results = RESULT.findall(output)
    status, detail = results[-1] if results else ("", "")
    return (int(ran[-1]), _count(detail, "failures"), _count(detail, "errors"),
            _count(detail, "skipped"), status == "FAILED")


def _kill_tree(proc):
    try:
        if os.name == "nt":
            subprocess.run(["taskkill", "/F", "/T", "/PID", str(proc.pid)],
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        else:
            os.killpg(proc.pid, signal.SIGKILL)
    except (OSError, ProcessLookupError):
        pass
    try:
        proc.kill()
    except OSError:
        pass


def run_module(folder, name, flags, timeout):
    """Runs one module. Returns a dict with output, counts and the reasons it failed (empty means fine)."""
    cmd = [sys.executable, "-B", "-m", "unittest", "discover", "-s", folder, "-p", name] + list(flags)
    kw = {}
    if os.name == "nt":
        kw["creationflags"] = subprocess.CREATE_NEW_PROCESS_GROUP
    else:
        kw["start_new_session"] = True
    start = time.time()
    proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, **kw)
    reasons = []
    try:
        out, _ = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        _kill_tree(proc)
        try:
            out, _ = proc.communicate(timeout=10)
        except subprocess.TimeoutExpired:
            out = b""
        reasons.append("timed out after %s s" % timeout)
    text = out.decode("utf-8", "replace") if out else ""
    counts = parse(text)
    rc = proc.returncode
    if counts is None:
        if not reasons:
            reasons.append("crashed: exit %s and no unittest summary" % rc)
        counts = (0, 0, 0, 0, False)
    elif counts[0] == 0:
        reasons.append("ran zero tests")
    if rc not in (0, None) and rc != 5 and not any(r.startswith("crashed") for r in reasons):
        reasons.append("exit code %s" % rc)
    if rc == 5 and "ran zero tests" not in reasons:
        reasons.append("ran zero tests")
    if counts[4] or counts[1] or counts[2]:
        reasons.append("failures=%d errors=%d" % (counts[1], counts[2]))
    return {"name": name, "out": text, "counts": counts, "reasons": reasons,
            "secs": time.time() - start}


def find_modules(folder):
    names = [n for n in os.listdir(folder) if n.startswith("test") and n.endswith(".py")]
    # Longest first: the largest files hold the slowest modules, so they start early.
    names.sort(key=lambda n: (-os.path.getsize(os.path.join(folder, n)), n))
    return names


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0], add_help=True)
    ap.add_argument("-j", type=int, default=os.cpu_count() or 1, help="modules at once (default: cores)")
    ap.add_argument("--folder", default=os.path.dirname(os.path.abspath(__file__)),
                    help="folder with the test*.py modules (default: this file's folder)")
    ap.add_argument("--timeout", type=int, default=DEFAULT_TIMEOUT, help="seconds per module (default 300)")
    ap.add_argument("--timed", default=",".join(TIMED_MODULES),
                    help="comma-separated modules run alone after all others (default: the wall-clock ones)")
    args, rest = ap.parse_known_args(argv)
    bad = [a for a in rest if a not in PASS_THROUGH]
    if bad:
        print("run_parallel: unsupported argument(s) %s; only %s are passed through"
              % (" ".join(bad), " ".join(PASS_THROUGH)), file=sys.stderr)
        return 2
    if args.j < 1:
        print("run_parallel: -j must be at least 1", file=sys.stderr)
        return 2
    folder = os.path.abspath(args.folder)
    modules = find_modules(folder) if os.path.isdir(folder) else []
    if not modules:
        print("run_parallel: no test*.py module found in %s" % folder, file=sys.stderr)
        return 1

    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(errors="replace")
        except (AttributeError, ValueError):
            pass
    start = time.time()
    results = []

    def run_phase(names, jobs):
        queue = list(names)
        lock = threading.Lock()

        def worker():
            while True:
                with lock:
                    if not queue:
                        return
                    name = queue.pop(0)
                try:
                    r = run_module(folder, name, rest, args.timeout)
                except Exception:
                    r = {"name": name, "out": traceback.format_exc(), "counts": (0, 0, 0, 0, False),
                         "reasons": ["runner error while running the module"], "secs": 0.0}
                with lock:
                    results.append(r)

        threads = [threading.Thread(target=worker) for _ in range(max(1, min(jobs, len(queue))))]
        for t in threads:
            t.start()
        for t in threads:
            t.join()

    timed = [m for m in modules if m in set(args.timed.split(","))]
    if args.j == 1:
        run_phase(modules, 1)  # the serial order, unchanged
    else:
        run_phase([m for m in modules if m not in timed], args.j)
        run_phase(timed, 1)

    reported = set(r["name"] for r in results)
    for name in modules:
        if name not in reported:
            results.append({"name": name, "out": "", "counts": (0, 0, 0, 0, False),
                            "reasons": ["found but never reported"], "secs": 0.0})
    failed = sorted((r for r in results if r["reasons"]), key=lambda r: r["name"])
    passed = sorted((r for r in results if not r["reasons"]), key=lambda r: r["name"])
    for r in failed + passed:
        mark = "FAIL" if r["reasons"] else "ok"
        print("===== %s: %s%s (%.1f s)" % (mark, r["name"],
              " -- " + "; ".join(r["reasons"]) if r["reasons"] else "", r["secs"]))
        print(r["out"].rstrip("\n"))
    tot = [sum(r["counts"][i] for r in results) for i in range(4)]
    print("\nrun_parallel: %d modules, %d tests, %d failures, %d errors, %d skipped, %d failed modules, %.1f s"
          % (len(results), tot[0], tot[1], tot[2], tot[3], len(failed), time.time() - start))
    for r in failed:
        print("  FAILED MODULE %s: %s" % (r["name"], "; ".join(r["reasons"])))
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
