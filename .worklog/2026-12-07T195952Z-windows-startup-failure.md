**Their words:**
(none since the last entry)

**What I did:**
- Found the two Windows CI runs on feat/win-native since the merge of main (one dispatched, one from the draft PR) ended in "startup_failure" with no jobs. The workflow file there is identical to main's and parses as YAML, and main's runs start normally, so this points to GitHub's side.
- Stopped the old watcher on the failed run, dispatched a new run (47906068210), and started a watcher that reports whether it starts and how its Windows and Ubuntu jobs end.

**Files changed:** none.

**Where it stands:** Not finished. Waiting on the retried Windows run, the three fixes and the video.
