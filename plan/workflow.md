# How the work runs in this repo

Companion to `plan/slices.md` (decisions, calendar, slices).

## 1. Roles

```
 OWNER (you)                 decides direction, looks at visible results in batches, merges
   │  one-line decisions
   ▼
 AUTHOR / LANDER (this main session)
   │  writes plan/, task files; never writes plugin code; integrates; keeps the work log
   │
   ├──► CRITIC     fresh subagent: critiques a design or task file before dispatch
   ├──► EXECUTOR   fresh subagent, one per lane, in its own worktree: builds, tests, audits
   └──► REVIEWER   fresh subagent, never the executor: reads the diff, runs gates, mutates
```

## 2. One slice, start to finish

```
  ┌──────────────────────┐
  │ 1 task file written  │  plan/sN/TASK.md          (author)
  └──────────┬───────────┘
             ▼
  ┌──────────────────────┐   verdict file plan/sN/critique.md
  │ 2 critique (fresh)   │── rework? ──► back to 1
  └──────────┬───────────┘
             ▼ accept (with changes applied to the task file)
  ┌──────────────────────┐
  │ 3 task file committed│  on main: "docs(plan): task for sN"
  └──────────┬───────────┘
             ▼
  ┌──────────────────────┐   git worktree add .worktrees/sN -b feat/sN-<name>
  │ 4 lane created       │   plan/sN/TASK.md copied to the worktree root as TASK.md (gitignored)
  └──────────┬───────────┘
             ▼ dispatch = one line: "read TASK.md at your root and follow it"
  ┌──────────────────────┐
  │ 5 executor builds    │   rough visible result FIRST, then the rest
  │   tests first        │   attack cases → seen failing → code → green
  │   gates              │   unittest · plugin validate · sh -n · ./check · headless smoke
  │   audit              │   plan/sN/audit.md, committed on the lane branch
  └──────────┬───────────┘
             ▼
  ┌──────────────────────┐   reads diff (diff beats audit), re-runs gates,
  │ 6 review (fresh)     │   writes prediction → mutates a DIFFERENT line → compares → reverts,
  │                      │   opens/runs the visible result, secret search on the diff,
  │                      │   appends "## Review" to the audit (the receipt)
  └──────────┬───────────┘
        findings? ──yes──► fix commits on the lane branch (executor) ──► 6 again
             │ no
             ▼
  ┌──────────────────────┐
  │ 7 land               │   push lane branch, open PR, merge with a merge commit
  │                      │   worktree removed, lane branch deleted after it is in main
  └──────────┬───────────┘
             ▼
  ┌──────────────────────┐
  │ 8 visible result     │   owner: scripts/make-sample ~/say-once-sample
  │   queued for owner   │          ./try-plugin ~/say-once-sample   (looked at in batches)
  └──────────────────────┘
```

## 3. Worktrees and lanes

```
 ~/projects/say-once                  (main checkout: author only, on main)
 ├── plan/                            task, critique, audit files (committed)
 ├── solution/                        the plugin
 ├── tests/
 └── .worktrees/                      gitignored
     ├── s2/   branch feat/s2-scope       ─┐
     ├── s3/   branch feat/s3-failures     ├─ in parallel, at most 3, file-disjoint
     └── s5/   branch feat/s5-expire      ─┘

 Each lane owns only its own files:

   S1 (alone, first)   bin/say-once  hooks/hooks.json  lib/say_once/{main,store,secrets,
                       guard,state,remember}.py  skills/  commands/  tests/test_s1_*  fixture
   S2  scope           lib/say_once/scope.py     tests/test_scope*     fixture: api/ web/ rules
   S3  failures        lib/say_once/failures.py  tests/test_failures*  fixture: broken npm script
   S5  expire          lib/say_once/expire.py    tests/test_expire*    fixture: redesign branch
   S4  enforce         lib/say_once/enforce.py   tests/test_enforce*      (after S2: reuses
   S6  tidy            lib/say_once/tidy.py      tests/test_tidy*          its "shown" set)
   S7  walk-through    plan/s7/audit.md, fixes, README.md

 Shared files are written in S1 only. A later lane that needs one changed says so in its task file
 and runs alone.
```

## 4. Timeline

```
 Fri 4 night ── S1 ──────────┐
 Sat 5                       ├── S2 ──┐     (parallel)
                             └── S3   │
 Sun 6          S5 ───────────────────┤
                S4 (after S2 landed) ─┤
                S6 ───────────────────┤
 Sun 6 night                          └── S7 all six end to end · testing starts
 Mon 7 morning  all seven landed
 Mon 7 – Tue 8  fresh-project testing · fixes · extensions · README · video
 Tue 8 23:00    FREEZE
 Wed 9 <09:00   ./check · push · submit
```

## 5. Git

```
 main ──●──────────●─────────────●───────────●──── ...
         \        /  \          / \         /
          ●──●──●     ●──●──●──●   ●──●──●─●
          feat/s1     feat/s2      feat/s3        merged with --no-ff, never squashed,
                                                  rebased or force-pushed
```

- Commits: Conventional Commits (`feat(store): …`, `test(secrets): …`, `docs(plan): …`); the body
  says why; no AI attribution, no co-author or generated-by line.
- Branch prefixes: `feat/`, `fix/`, `docs/`, `test/`, `chore/`.
- `plan/` and `.worklog/` changes land on main by the author (`docs(plan): …`, `chore(worklog): …`).

### PR body template

```
## What this slice delivers
<one paragraph: the job(s) from the README and the visible result>

## How to see it
scripts/make-sample ~/say-once-sample
./try-plugin ~/say-once-sample
<the two or three things to say, and what should happen>

## What it writes, where
<files under .say-once/, the data dir, CLAUDE.md block: added or changed by this slice>

## Secrets
<entry points covered by attack tests; the mutation run that showed them failing>

## Checks
- [ ] python3 -m unittest discover -s tests
- [ ] claude plugin validate solution
- [ ] ./check (README FAIL expected until S7)
- [ ] headless smoke outside the repo and outside any scratchpad

## Not done / known limits
<anything that was raised instead of built>

Task: plan/sN/TASK.md · Critique: plan/sN/critique.md · Audit and review: plan/sN/audit.md
```

## 6. How a lane lands (decided)

GitHub pull request per slice, merged with "Create a merge commit". Never squash or rebase merge.
The lander pushes the lane branch only after review, once (fix pushes only for a red check or a
finding), and opens the PR with the template above.

**Never chain a merge with a destructive step** (owner, 2026-12-06). A merge, and any step that
deletes or rewrites (a branch, a worktree, a remote ref), run as separate commands. Delete only after
confirming the merge landed: `gh pr view N --json state,mergeCommit` shows `MERGED` and a commit, and
`git pull --ff-only` on main brings it in. Why: on 2026-12-06 one chained command
(`gh pr edit ... && gh pr merge ...; ... git push origin --delete ci/s8-actions`) failed at the edit,
skipped the merge, and still deleted the unmerged PR branch on origin. It was restored from its commit.

## 7. Deciding while the owner is away (owner, 2026-12-07, until the submission)

The session decides alone, and keeps going, whenever it has a recommendation: it picks it, records it
in `plan/status.md` under "Decided while Paulo was away" (one line: what, why, how to undo), and
continues. The owner reviews those on return and may overrule. This covers test infrastructure,
refactors, performance, docs, the README, plan files, CI, choosing between investigated options, and
deviations from the owner's exact wording that keep its intent.

It stops and asks only for:
- anything that weakens secret handling or lets a secret be kept;
- cutting or weakening one of the six jobs' behaviour as a user sees it;
- changing the dates (feature freeze, full freeze, deadline);
- anything irreversible or public: making the repo public or private, deleting a branch with
  unmerged work, force-push, rewriting history, submitting the entry;
- installing software from a source that is not the OS package manager or the vendor's official
  release page;
- loosening what an existing test asserts (speeding a test up without loosening it is the
  session's).

Even then it never stalls the queue: it parks that item, writes the question in
`plan/waiting-for-paulo.md`, and moves to the next item.
