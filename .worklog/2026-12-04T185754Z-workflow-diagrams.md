**Their words:**

could you give me an ascii draw of the workflow you'll follow, the PR bodies template you'll use, the split worktree way of work, and other stuff related to what I have in mind and drafted with the planner session?

**What I did:**

- I wrote `plan/workflow.md` with ASCII diagrams: the roles, one slice from task file to landing, the worktree lanes and which files each one owns, the timeline up to the freeze, and the git branch shape with `--no-ff` merges. It also has the commit conventions and a PR body template.
- I marked one point as open for the person: whether a lane lands through a GitHub PR merged with a merge commit, or through a local `--no-ff` merge pushed in batches.
- The slice 1 task file critic, a helper agent, was still running. Nothing is dispatched or committed.

**Files changed:** plan/workflow.md (new, uncommitted).

**Where it stands:** waiting for the critic's verdict. The person also needs to choose how lanes land, PR or local merge.
