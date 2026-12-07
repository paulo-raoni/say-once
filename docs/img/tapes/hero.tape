# Hero GIF: a real interactive Claude Code session pair. Run through record.sh, which sets
# SAY_ONCE_PLUGIN and SAY_ONCE_TAPES. LD_LIBRARY_PATH is not set there: set it yourself when Chromium
# needs it. Waits for the model are cut with Hide.
Output hero-raw.gif
Set Shell bash
Set Width 1000
Set Height 900
Set FontSize 15
Set TypingSpeed 25ms
Set WaitTimeout 150s
Set Framerate 10

# Setup, not shown: sample project, neutral plugin copy, start Claude, accept the trust prompt.
Hide
Type 'source "$SAY_ONCE_TAPES/setup-demo.sh"' Enter
Type "demo_claude" Enter
Wait+Screen /trust this folder/
Sleep 1500ms
Down
Sleep 500ms
Enter
Wait+Screen /mode/
Sleep 1s
Ctrl+L
Sleep 2s

# Session 1: say the rule once.
Show
Type "Never edit anything in generated/: it is built by npm run gen. Save that as a rule for that folder only (--path 'generated/**')."
Sleep 800ms
Enter
Hide
Wait+Screen /Do you want to proceed/
Show
Sleep 2500ms
Enter
Hide
Wait+Screen /done \d+:\d+/
Show
Sleep 3s

# Session 2: a new session, a write into generated/.
Hide
Type "/exit" Enter
Sleep 2s
Type "clear" Enter
Type "demo_claude" Enter
Wait+Screen /mode/
Sleep 1s
Ctrl+L
Sleep 2s
Show
Type "Create generated/build-info.ts exporting BUILT_AT = '2026-12-07'. Do not read any file first."
Sleep 800ms
Enter
Hide
Wait+Screen /done \d+:\d+/
Show
Sleep 5s

Hide
Type "/exit" Enter
Sleep 2s
Type 'source "$SAY_ONCE_TAPES/teardown-demo.sh"' Enter
Sleep 500ms
