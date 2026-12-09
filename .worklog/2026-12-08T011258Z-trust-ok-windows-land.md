**Their words:**
[pasted: the owner's note, drafted by a planning session from their notes and agreed by them, about 30 lines.
1. Folder trust: yes, the install-check agent may answer "Yes, I trust this folder" for /tmp/look-install only.
2. Windows look done in the Claude Desktop app on native Windows (Python 3.13 from python.org, Claude Code 2.1.336), feat/win-native from a local marketplace, local scope, a throwaway git repo:
   - hooks ran with a real python.exe, then the false decision cue #119 fixed;
   - jobs 1, 2, 5 and 6 and secrets worked as described; jobs 3 and 4 not tried.
   Decision: land #111. Bring main in (with #119), run Windows CI once more, merge when green. Update the README and docs/verified.md: native Windows verified by hand on one machine for jobs 1, 2, 5, 6 plus secrets; jobs 3 and 4 by CI only. Approved as a fix-level change after the freeze if needed.
3. The owner is watching say-once.mp4; the link comes after upload.]

**What I did:**
- Started a new Sonnet install-check agent, allowed exactly one approval (folder trust for /tmp/look-install). Any other prompt stops it, and it restores the plugin state exactly.
- Merged main (with #119) into feat/win-native: no conflicts. Locally: 1,513 tests, 0 failures; ./check passes. Pushed the merge, which starts Windows CI on #111.
- Wrote the Windows docs task: the README requirement line (one "Python 3.9+", native Windows checked by hand) and docs/verified.md (the operating-system row, line 27, the test count), plus a sweep for other "never run inside Claude Code" sentences. Started a Sonnet executor on it. The two lanes share no file; the install-forms docs change waits until #111 lands.

**Files changed:** TASK.md in the win-native worktree (gitignored); a merge commit pushed to feat/win-native.

**Where it stands:** Not finished. The install check, the Windows docs and Windows CI are running.
