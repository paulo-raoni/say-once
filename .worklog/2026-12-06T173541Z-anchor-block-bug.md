# readme-4 review found a real bug: a rename lifts a block; fix lane started

**Their words:** none since the last entry.

**What I did:** The Opus reviewer of readme-4 said fix, and found a code bug outside that lane. A rule auto-anchored at save time and struck into a block later keeps its anchor. Renaming the file on main then marks it stale, and the block is silently lifted. The reviewer ran it: the write was refused before the rename and allowed after. The same holds for `--anchor` with `--forbid`. PR #73 widened this. Three README sentences are also wrong:
- the check sentence holds only at save time;
- there is one stale line per rule, not per file;
- without git, a new place is still suggested.

I treated keeping the block as following recorded decisions (ADR 0010; unblock is person-only, PR #43), not as a new decision. I wrote fix-anchor-block: in expire._anchors, a rule with a check or a block stays active and says it is still enforced. It is spared the critique under C-74, with one plugin file. I started a Sonnet executor. readme-4 waits for this fix so its wording can match.

**Files changed:** plan/s8/fix-anchor-block/TASK.md (uncommitted).

**Where it stands:** not finished. Running: fix-anchor-block and the splitter-notes review. readme-4 is held. CI is held, waiting for the owner.
