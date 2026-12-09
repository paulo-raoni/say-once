**Their words:**
[pasted: the owner's message (drafted by the planning session, reviewed by the owner): 1) housekeeping, list the 6 running shells and 2 background agents, stop the stale ones including the "Execute wrapper-speed lane" agent and leftover CI watchers, and say what was stopped; 2) don't sit idle while macOS CI is queued: start the third blind grading on both models and triage it, the final README pass, and the vhs recordings if ffmpeg and ttyd are installed (else park); merge each PR as soon as its CI passes under the recorded rule; about 15 lines]

**What I did:**
- Housekeeping, stopped:
  - three stale CI-watch loops: two for PRs #99 to #102, which had already merged, and one covering #100 to #104 without #105 and #106;
  - the "Execute wrapper-speed lane" agent (its PR #91 landed long ago);
  - the wrapper-forms executor (its work is done and its PR #106 is open).
- Kept: the Windows CI watcher (run 47857462442, still running). A leftover old shell id was no longer a task. I confirmed with pgrep that only the Windows watch is left, then started one new watcher for #100 and #103 to #106.
- Told the owner the third blind grading and the README pass were already done earlier today (grading results and fixes #103 to #105; README merged as #102).
- `command -v` found ffmpeg, ttyd and vhs. I wrote the recordings task (hero GIF, rules PNG, tapes, strict no-personal-data frame check), and an Opus critique is running first.

**Files changed:** plan/s8/recordings/TASK.md (new, uncommitted).

**Where it stands:** Not finished. The recordings wait on their critique; the code PRs wait on macOS CI; Windows CI is running.
