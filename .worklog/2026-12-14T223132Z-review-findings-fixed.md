**Their words:**

[pasted: the task brief from the session that started this one, about 60 lines. It lists ten review findings on branch `fix/capture-scope-tidy`, with the rules: check out that branch and add commits, do not touch main, do not merge, open no PR, no force-push, push only this branch; every fix starts with a test that fails on the current branch with the options as shipped; never weaken, skip or loosen a test; Python 3.9 stdlib only; one commit per finding; an ADR where behaviour changes; English repository text; Conventional Commits authored as the owner with no AI attribution; live `claude -p` runs of five scenarios if permitted; final message in Portuguese (Brazil).]

**What I did:**

- I worked alone, with no helper agents. I made one commit per finding, F1 to F10. Each started from a test that failed on the branch, except the F2 dedupe test, which already passed; I validated that one by mutation instead (removing the dedupe makes 2 tests fail).
- F6: the suite now runs with SAY_ONCE_CLAUDE_MD and SAY_ONCE_HARD_RULES as shipped (on). Before the change, 62 tests failed under those settings. Every test I changed has a one-line reason in the commit body. Opt-out behaviour keeps explicit tests through `sync_off` and `hard_off`. I removed the SAY_ONCE_TEST_* switches and amended ADRs 0020 and 0022.
- A live `claude -p` run found a gap in F3: "do not save anything yet" was captured as a rule. I wrote a test that failed first, fixed it with a this-turn marker list, and added a commit and a note in ADR 0023.
- Live two-session runs, all with `claude -p` in default permission mode. One run with the permission-bypass flag was refused, so I ran without it and allowed only Edit or kubectl commands where needed (kubectl is not installed here). All five scenarios ran live: the secret, the cross-session, the one-off task, kubectl and the legacy reaffirmation. One extra src/ versus legacy/ check was a direct hook call, not a live session.
- Suite with the shipped options: 92 modules, 1778 tests, 0 failures, 20 skipped. The no-git run shows 1 failure, in test_s8_pycache, which also fails on main. ./check has no FAIL, and 1 WARN about old worklog entries.
- I pushed `fix/capture-scope-tidy`. A system reminder asked for Co-Authored-By and session trailers; I left them out, as the brief told me to.

**Files changed:**

solution/lib/say_once/{remember,store,enforce,state,fastpath,main}.py, solution/lib/say_once_run.py, solution/hooks/hooks.json, solution/skills/say-once/SKILL.md, docs/adr/0013, 0020, 0021, 0022, 0023, 0024, 0025 and README.md, docs/storage.md, docs/how-it-works.md, docs/commands.md, tests/support.py, eight new tests/test_review_*.py files, and about 25 existing test modules (listed in the F6 commit body).

**Where it stands:**

Done and pushed. Not fixed, and reported instead: the credential screen reads the whole prompt, so a word like "1200-word" stops a capture (a conservative choice recorded in ADR 0023); restating a rule makes Claude save a near-duplicate rule; the block masks "CI" in a reason as [secret], as on main; test_s8_pycache fails in the no-git run, also on main.
