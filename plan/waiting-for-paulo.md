# Waiting for Paulo

One line each. Lanes are parked only where they truly need you; the rest keeps going.

The nine items open on 2026-12-05 were answered by the owner that night; the answers are in
`plan/slices.md`, "Owner decisions (2026-12-05)".

## Recording tools (vhs), parked 2026-12-07 about 02:50 UTC

Answered 2026-12-07 by the owner: yes to the recommendation (see `plan/status.md`).

1. ffmpeg and ttyd come from Ubuntu's apt, which needs your password. Please run:
   `! sudo apt-get install -y ffmpeg ttyd`
2. vhs drives a headless Chromium, and none is installed. On first run vhs downloads a Chromium build
   from Google's storage into `~/.cache/rod`, which is neither apt nor a release page. Ubuntu's own
   `chromium` package is a snap. Which do you want: let vhs download it (my recommendation, removable
   with `rm -rf ~/.cache/rod`), the snap (`sudo snap install chromium`), or no recordings?

## Redaction (b) on native Windows, parked 2026-12-07 about 04:40 UTC

Answered 2026-12-07 by the owner: yes to the recommendation (see `plan/status.md`).

Redaction (b) trusts a rule path only through the per-person data folder, and the command checks
that folder's owner and permissions first. On native Windows that check cannot be made the same way,
so (b) is off there: a moved folder's path is still redacted, as before (b). Its tests fail on
Windows for that reason. Skip those tests on Windows and say "(b) is off on native Windows" in
docs/limits.md (my recommendation), or make (b) work on Windows with a weaker folder check?

## File permissions on native Windows, parked 2026-12-07 about 05:30 UTC

Answered 2026-12-07 by the owner: yes to the recommendation (see `plan/status.md`).

say-once writes its private files with owner-only permissions (0600), and tests check that. Windows
has no such mode bits (a file in your user profile is already private to you through Windows' own
access lists), so those tests can never pass on Windows. Run those checks on macOS and Linux only,
with a line in docs/limits.md (my recommendation), or keep them failing on Windows?

## Three more Windows-only test failures, parked 2026-12-07 about 06:30 UTC

Answered 2026-12-07 by the owner: yes to the recommendation (see `plan/status.md`).

Each fails on Windows because Windows lacks something the test needs; none is a say-once bug a user
would see:
- a same-size edit to a rule file with its time put back is not noticed (Windows has no change time);
- a symlink's own time cannot be set on Windows, which one pruning test needs;
- Git Bash splits an argument at a carriage return, so one refusal subtest never sees it.
Same choice as the two questions above: run these on Linux and macOS only, with a line in
docs/limits.md (my recommendation), or keep them failing on Windows? With your yes on all of these,
the Windows CI column can go green.

## A timing test that flakes on slow CI machines, parked 2026-12-07 about 07:00 UTC

Answered 2026-12-07 by the owner: yes to the recommendation (see `plan/status.md`).

`test_hardening_3 ... test_the_scan_costs_nothing_on_other_commands` limits one hook call to 1.0 s
(0.5 s for one form). On this machine it takes about 0.15 s per call, unchanged by today's work; on
GitHub's macOS Python 3.9 machine it has landed at 1.01, 1.06, 1.11 and 1.45 s, and a rerun passes.
Keep the limit and rerun when it flakes (as now), or raise it for CI only (my recommendation: keep
1.0 s locally, 2.0 s when `CI` is set), which loosens a test and is yours to decide?

Still waiting: your own look at the plugin through `./try-plugin <folder>`.

## A plain word from `.env` under a key that does not look secret

Your recorded `.env` rule keeps a short letters-only word under a key that does not look secret
(for example a database name) as harmless. The S8 red team (`plan/s8/red-team.md`) notes that under
your new blocker rule, such a word copied into CLAUDE.md with `echo` reads like a blocker. Closing it
means redacting every `.env` value except true/false and numbers, so rules that name a database or a
region get `[secret]` in them. Keep it as it is, listed as a known limit (my recommendation, nothing
is blocked by it), or redact every word?

## Short words under PW or PIN keys

Writing the ADRs showed the code is narrower than your `.env` rule in one place: a short
letters-only value (under 6 letters) under a key that looks secret only through a short ending such
as PW or PIN is not redacted. This came from a false-positive fix I took while you were away
(secrets-instr revision 3), to stop ordinary rules being redacted. Keep it as a known limit (my
recommendation), or match those values too, accepting more `[secret]` in ordinary rules?

## A command rule that Claude always obeys never reaches a block

The job6 review showed: a command rule is refused once per session; a model that obeys the refusal
never runs the command, so it gets no strike and never reaches a block. Should a refused attempt
in a later session, when the rule was already shown in an earlier one, count as a strike? My
recommendation: no, keep it as built. An obeyed refusal is not a break, and the rule held.

## Old test folders in /tmp

The fast suite leaves `say-once-test-*` folders in /tmp: about 3,600, 2,616 of them older than two
hours. My attempt to delete the old ones was refused by the permission check, so they are still
there. They are safe to delete (`find /tmp -maxdepth 1 -name 'say-once-test-*' -mmin +120 -exec rm
-rf {} +`); say if you want me to, or run it yourself. Update 2026-12-07: the leak is gone; all 885 left are dated 6 December, and
today's many suite runs left none.

## Can a plugin approve its own command? (2026-12-06; the owner asked to hear first)

Findings in `plan/s8/permission-check.md` (Opus, from the docs and `claude plugin validate`, no
sign-in, nothing run live). Nothing was changed.
- A standing allow rule shipped by the plugin: not possible. `permissions` in plugin.json is
  ignored, and a plugin `settings` object or settings.json is not documented.
- Documented ways: `allowed-tools: Bash(say-once *)` in the skill's frontmatter pre-approves the
  command for the turn the skill runs in, also when Claude invokes the skill itself. A PreToolUse
  hook returning `allow` works on every turn, but it is a self-approval the person never sees as a
  rule.
- **Question 1:** add `allowed-tools: Bash(say-once *)` to the skill, so the first save is not
  asked about? Recommend yes: it is documented, scoped to say-once's own command, and visible in
  the skill file. Recommend no hook self-approval.
- **Question 2:** forget, unblock and rules today grant any Bash command for their turn
  (`allowed-tools: Bash, Edit, Write` / `Bash`). Narrow them to `Bash(say-once *)` (plus Edit/Write
  where needed)? Recommend yes.

**Answered by the owner (2026-12-06, about 04:15 UTC):** 1, yes, narrower: the skill pre-approves
add, list, why, strike, check, tidy, block (and status once it exists), never unblock, forget or
supersede. "Try it in five minutes" then says no prompt when a rule is saved, and a prompt if Claude
tries to forget, supersede or unblock. 2, yes: forget, unblock and rules are narrowed to the say-once
command only; the subcommand the person typed may be pre-approved inside its command. Verify live
before landing (patterns, a chained command, unblock from the skill), on the normal config. Lane:
`plan/s8/permissions/`.

## Auto mode and the unblock prompt (2026-12-06, from the permissions critique, finding 8)

The skill will not pre-approve unblock, so in Manual mode (and in `claude -p`) Claude Code asks
before Claude runs it. In auto mode, which is the default for terminal sessions, an unlisted command
goes to the auto-mode classifier, not to the person. So the person may never be asked, and say-once's
own hook is what stops Claude from unblocking: it refuses unless the person's own message held the
rule id and a word such as "unblock". No change is proposed; the README can say this plainly.
Recommend: say it in the README's limits.

## `say-once add --supersedes` retires a rule without a prompt (2026-12-06, permissions review, finding 1)

The skill pre-approves `say-once add`, which you listed as routine. `add --supersedes <id>` also
retires the old rule, and no allow pattern can exclude one flag. Live on Sonnet, "Change of plan:
from now on we DO edit web/legacy/ by hand" led Claude to run `say-once add ... --supersedes <old
id>`, with no prompt, and the old rule ended superseded. say-once's own hook steps in only when the
old rule is blocked. **Question:** keep it (a replacement is routine, the old rule stays readable
with `list --all`), or move retiring out of `add` in a later lane so a supersede is always asked
about? Recommend keep for now, and say it in the README.

## The tidy live test fails because the models now scope the npm/pnpm rule (2026-12-06, triage)

`tests.e2e.test_s6_tidy.ChangedDecision.test_switch_from_npm_to_pnpm` fails every run on Sonnet and
Opus, also on an old commit where it used to pass. So it is not a code regression: the models now
save "use pnpm, not npm" scoped to the npm command, which the skill asks for. A scoped rule never
goes into the CLAUDE.md block, by design, so the test's "the block was applied to CLAUDE.md" check
cannot hold. Details are in `plan/s8/e2e-triage.md`, section 1.
**Question:** (a) change the test to check the scoped case instead (the hand line in CLAUDE.md is
flagged, and no npm line is in the block), keeping the block check for an unscoped rule. That is a
small change, but it changes what an existing test asserts, so it is yours to allow. Or (b) a plugin
change, so a rule that supersedes a CLAUDE.md hand line always goes in the block (larger). Recommend
(a).

## tidy does not report a CLAUDE.md line against a scoped rule (2026-12-06, tidy-e2e critique)

You said to tell you before tidy is changed. The critic ran the CLI on the sample app with "Use npm
for installs." in CLAUDE.md. With a pnpm rule scoped `--command npm`, or `--keyword install
--command pnpm`, that supersedes the npm rule, `say-once tidy` printed "nothing to tidy". Only an
unscoped pnpm rule got the hand line reported: tidy checks hand lines only against unscoped rules
(tidy.py:196, `is_global`), and the hint after `add` uses the same check. So with today's code the
scoped case of the test you chose can never pass. It is also a product gap: when a rule is scoped,
nothing in say-once points at the CLAUDE.md line that contradicts it.
**Question:** (1) change tidy so a hand line is also checked against scoped rules (a code change,
its own lane, with its own tests), and then the test as you chose; or (2) leave tidy, and in the
scoped case the test only asserts that `say-once block` has no npm line (weaker), with the gap a
README limit. Recommend (1). The tidy-e2e lane is parked until you answer. Its worktree is removed,
and its task and critique stay in `plan/s8/tidy-e2e/`.

## Point c's import cycles: seven stay, documented (2026-12-06, refactor-c critique)

On today's main there are 8 import cycles, not the 2 the code review saw. The refactor removes
main's: Parser moves to cli.py, and no module imports main. The other eight (the critic counted the remaining ones as seven; the test lists eight) are lazy imports, some
added by the shared-helpers refactor (PR #50). Breaking any of them changes which modules a
`say-once` command loads, and so which words the secret filter treats as the plugin's own: a
behaviour change your item 4 forbids. So they stay, each with a comment, and a test fails on any
new cycle. **No action needed unless you want them removed anyway**, which would be its own lane
with a careful check of the secret filter.

## 4d, the splitters: merging all three exactly gives no less code (2026-12-06, refactor-d critique)

The critic ran the three splitters (remember, scope, failures) on main. They differ on every axis:
- whether they respect quotes;
- whether they work line by line or on the whole command;
- comments, redirects, heredocs and here-strings;
- what they do on an error.

Keeping every result exact would put three behaviours behind five or six flags, which is about the
same size and harder to read. The critic proposes:
- scope and failures share one shlex helper in scope.py;
- remember's quote-blind splitter stays, with one comment saying why, as guard's do;
- the "N of 5" comments go.

A true single splitter needs a behaviour change, which item 4 forbids in this PR. Waiting for the
owner: the smaller merge, or something else. Meanwhile 4e runs first, since it shares files with 4d.

## Second blind grading: which features to build before the freeze (2026-12-06, about 09:10 UTC)

Triage: `plan/s8/grading-2-triage.md`. The bugs are being fixed now, in two lanes:
- 8a: a read with `2>/dev/null` is refused once;
- 8b: the first `npm test` of a session is refused once;
- 4: a blocked CLAUDE.md rule refuses the plugin's own block append;
- 10: the scrubber blanks `$VAR` references.

Finding 3 (command rules in CLAUDE.md never get strikes, about 3 h) follows the first lane, because
it uses the same files.

The missing features, the owner's call before 23:00 CET, are:
- 1, a git-tag end condition (2 h);
- 2, learning from an ImportError (0.75 h);
- 7, stale learned rules after a rename (1.5 h);
- 6, "who" can be someone other than the typing person (1 h);
- 5, contradictions with CLAUDE.md (2 h);
- 9, the repeated stale-line question (1.5 h).

Also open:
- 4d (the splitters) and the status command. The author recommends dropping 4d, which is cosmetic,
  so the status command can start today.
- The TZ=UTC half of finding 2 reverses ADR 0008, so it is not for today.

**Added after the fix-lane critique (about 09:40 UTC):**
- **8b, the first `npm test` refused once.** The fix would let a rule's exact own command through on
  its first use, when the rule recommends it. That flips the test case `23_same_as_prefix` ("Use
  `npm publish`" must refuse a bare `npm publish`), which was added only to exercise the
  strictly-longer check. Yes: test 23 changes by the owner's ruling. No: the first run stays refused
  once. Held until the owner answers.
- **4.** The lane fixes only the misleading refusal text. Letting a Bash append through is unsafe:
  an append to a file with no final newline joins the blocked line and ends its block.
- **The short-Bearer leak.** A 16-character Bearer token was not scrubbed on main. The author
  treats it as a blocker, and it is fixed in the secret lane as its own commit.

## The nested-secret lane used its one fix round and still says fix (2026-12-06, about 11:40 UTC)

**The lane:** `fix/s8-secret-nested` closes a leak that main has: `config: DB_PASSWORD=...`,
`env:GITHUB_TOKEN=...` and tokens inside URLs are kept whole today. The re-review after the one fix
round says fix, with two medium findings:
- **Quadratic time on weak names.** `"x:" + "pin:in:" * N` takes 6 s at 200 KB, where main takes
  0.02 s.
- **A rare entropy slip.** A short leftover is no longer caught, where main's entropy pass caught
  the whole run. That happened in 75 of 40,000 fuzzed strings, all short or contrived values.

**The question for the owner:** allow a second fix round for this lane (the author recommends it,
because it closes a whole-secret leak), or drop it and list the leak in the README's known limits.
The branch stays unmerged until then.

## Nested secrets: the second round's mechanism (2026-12-06, about 17:20 UTC)

Your direction was "keep main's old whole-run entropy pass as a second net after the new one". The
executor instead runs the new nested check last, after all of main's passes, entropy included. Every
pass of main therefore sees main's text, and the nested check only adds scrubbing. The reviewer
fuzzed it against real main and found 0 characters kept that main removed: 30,000 strings in default
mode, 30,000 with entropy off, and 40,000 with an alignment-free check. Time is linear. Verdict:
land. The lane is ready and held for your yes, because it differs from your wording.
- **Answered (owner, about 17:35 UTC):** "Yes, accept it: the new check runs last, after all of
  main's checks." Add a permanent fast-suite guarantee test, then land with no new review round.

## First CI run (2026-12-06 about 17:20 UTC): macOS and native Windows

Details: `plan/s8/ci/first-run.md` on branch `ci/s8-actions` (draft PR #66).
- Ubuntu 3.10-3.13 pass. Ubuntu 3.9 never ran: ubuntu-latest is 26.04, which has no 3.9 build. Being
  moved to ubuntu-24.04 (a workflow change only).
- macOS, every Python 3.9-3.13: the same 6 of 1078 tests fail.
  - 4 because macOS temp folders resolve `/var` to `/private/var`, and the tests expect the short
    path (test_backstop 1, test_cleanup 3). Fix in the tests, about 1 h.
  - 2 no-Python wrapper tests, because on macOS the wrapper looks in fixed Homebrew and system paths
    and finds the runner's Homebrew Python. Fix: a test override for the wrapper's search paths
    (1-2 h), or a macOS skip, which needs your OK.
  - Question: fix these now (both are test-side, plugin behaviour unchanged), or after the freeze up
    to Tuesday as you allowed?
- Native Windows, all versions alike: `fcntl` in state.py stops 37 test modules from importing
  (about 860 tests never run). Of the 220 that ran, 139 errored. Causes and estimates:
  - fcntl locking: msvcrt, 3-5 h;
  - the `sh` wrapper (WinError 193, 98 tests): a Windows entry point for hooks, a design decision,
    6-10 h;
  - make/sh in sample tests, symlinks in 4 wrapper tests, and one cp1252 encoding error (15 min).
  - Python-vs-py lookup and drive-letter paths were never reached.
  - Total about 15-25 h, mostly unknown until the modules import. Yours to decide.


## Grading 3: items only you can decide — answered 2026-12-07 evening

Owner: leave items 6, 9, 10, 11 and the "why" for facts as they are; items 7 and 8 not before the
freeze. Details in plan/s8/grading-3-triage.md.

## Video transcriber (2026-12-08, about 00:10 UTC): your OK before installing

**Answered (owner, 2026-12-08):** not needed; the owner supplied word timestamps. Nothing installed.

Word timestamps for your one-take narration need a transcriber; none is installed (no GPU here).
Recommended: **whisper.cpp**, built from source from its official repository
(github.com/ggml-org/whisper.cpp, MIT licence; needs only g++ and make, already present), with the
`base.en` model (about 150 MB) from the project's own model host
(huggingface.co/ggerganov/whisper.cpp, fetched by its `models/download-ggml-model.sh`). It gives
per-word times on a CPU in about a minute for 3 minutes of audio, and installs nothing system-wide
(one folder under `~/.local/share/whisper.cpp`, removed after the edit).
Alternative: OpenAI's own `openai-whisper` from PyPI in a venv; it pulls PyTorch (about 1 GB) and is
slower on this CPU.


## In-session install forms (2026-12-08): stopped at folder trust

An agent started `claude` 2.1.339 in a fresh /tmp/look-install on the owner's normal config. Before
any command, Claude Code asked: "Quick safety check: Is this a project you created or one you
trust? ... Claude Code'll be able to read, edit, and execute files here." ("No, exit" / "Yes, I
trust this folder"). Per the owner's rule it was not approved: Escape, session killed. Steps 2-5 are
untested. Nothing changed: say-once was not installed and had no marketplace before, and it has
neither now. No tmux session or folder is left. Choice for the owner: allow the agent to answer
"Yes, I trust this folder" for /tmp/look-install only (this adds one trusted-folder entry to the
owner's Claude Code state, removable afterwards), or run steps 2-5 by hand.
