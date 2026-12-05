**Their words:**

[pasted: the owner's request to update plan/handoff.md so a fresh session can resume from files alone, commit plan/ and the work log through the usual pull request, and say when it is safe to clear; about 5 lines]

**What I did:**

- I rewrote `plan/handoff.md`. It covers:
  - what is on main (0f3d868, PRs #1-#29) and that nothing is in flight;
  - the freezes and the owner's model pattern;
  - the standing orders;
  - where the owner's recorded decisions and my own are kept, with the ones worth his look;
  - the eight open items in `plan/waiting-for-paulo.md`;
  - the hardening list's classes and the lesson from hardening-2;
  - where every plan file lives.
- I corrected the suite-time heading in `plan/waiting-for-paulo.md` from 21 s to 29 s.
- I committed `plan/` and `.worklog/` through a pull request merged with a merge commit, and ran `./check`.

**Files changed:** plan/handoff.md, plan/waiting-for-paulo.md, this entry.

**Where it stands:** done.
- Nothing is in flight.
- Safe to clear once the PR is merged and `./check` is clean, both reported in my reply.
