# S8 lane "timing-baseline": a slow CI runner must not turn the badge red

Read this file first; it is the only source of truth. Planner: Opus 5.5. Spared the critique under
C-74 (one test file, no product code); the review still applies.

Source, the owner's answer of 2026-12-06, quoted: "The flaky timing test: widen its limit on CI (or
make it relative to a baseline measured in the same run), so a slow runner can't turn the badge red.
Small fix, its own commit." This is the owner's explicit ruling, so changing the limit is in scope
and is not the forbidden weakening of C-67, but the test must still catch a real quadratic blow-up.

Facts: `tests/test_s8_fix_secret_nested.py` `Linear.test_chains` (about lines 165-185) times
`clean(t)` on 22 shapes at 50, 100 and 200 KB and asserts each under `0.25 * kb / 50` s. On macOS CI
(run 47693692510, Python 3.12) the 100 KB `a: a: ...` case took 0.64 s against 0.5 s; it passes on
re-run and locally takes far less. CI's macOS runners run the whole suite about 3x slower than this
machine (135-170 s against about 49 s).

## Setup
Branch `test/s8-timing-baseline`, worktree `.worktrees/timing-baseline`, from main. Owns that test
file only, plus the audit `plan/s8/timing-baseline/audit.md` (committed, model recorded). Never
`git stash`. Do not push.

## Change
Prefer the relative form: measure, in the same run, a baseline that scales with the machine (for
example `clean` on a short fixed text of known linear cost, or the 50 KB time of the same shape),
and assert each larger size grows roughly linearly against it with a generous factor, instead of a
fixed wall-clock number. Keep a very generous absolute ceiling as a backstop. Whatever you choose,
show that it still catches a quadratic pass: plant one (for example make `clean` do an extra O(n^2)
loop over the text in a scratch copy, or monkeypatch it in the test run only) and show the test
going red, then revert; prediction written first. Run the file 10 times locally and report the
worst ratio. Gates: the suite (timed), `./check`. Conventional Commit (`test: ...`), no attribution,
clean tree. Aim for 30 minutes.

---

## Revision 1: the fix round (author, after the landing review in the audit; this section wins)

Use the reviewer's design: for each shape and size, a round is k = kb/50 back-to-back `clean` calls on
the 50 KB text, then one call on the large text, interleaved. Assert min(large) < 2.5 x min(sum of
the k small calls) over the rounds; keep the 5 s x kb/50 backstop. Up to 5 rounds, but stop as soon
as a round is under the limit (so a quiet machine pays one round): the suite is at about 51 s of its
60 s budget, so measure this test's time before and after and keep the whole suite under 60 s. Say in
the comment that 100 KB guards only against gross blow-ups and that n^1.5 is not caught at these
sizes. Re-run: the planted full O(n^2) and the partial (first tenth) plant, prediction first; 10 runs
quiet; 5 runs with one busy loop pinned to the test's core (`taskset`), worst ratio reported. Kill
only the processes you started, by PID, never `pkill -f`. Append "## Fix round" to the audit, commit,
no push. This is the one fix round. Aim for 30 minutes.
