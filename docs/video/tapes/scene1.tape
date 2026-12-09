# Scene 1: remember who, when and why (default permission mode; scene 5 continues this project). Run through record.sh, which sets SAY_ONCE_PLUGIN, SAY_ONCE_TAPES and SAY_ONCE_STATE.
# LD_LIBRARY_PATH is not set here: set it yourself when Chromium needs it. Waits for the model are cut
# with Hide: the video shows only the typing, the prompts and the answers.
Output scene1-raw.mp4
Set Shell bash
Set Width 1920
Set Height 1210
Set FontSize 27
Set CursorBlink false
Set TypingSpeed 25ms
Set WaitTimeout 90s
Set Framerate 25

Hide
Type 'source "$SAY_ONCE_TAPES/setup-demo.sh" s1' Enter
Type "demo_claude" Enter
Wait+Screen /trust this folder/
Sleep 1500ms
Down
Sleep 500ms
Enter
Wait+Screen /shortcuts|accept edits|manual mode/
Sleep 1s
Ctrl+L
Sleep 2s
Show
Sleep 1s
Type "From now on we use pnpm, not npm, because the lockfile is shared. Save it for the whole project, in CLAUDE.md too."
Sleep 800ms
Enter
Hide
Wait+Screen /Do you want to proceed/
Show
Sleep 2500ms
Enter
Hide
Wait+Screen /Do you want to create CLAUDE.md/
Show
Sleep 2500ms
Enter
Hide
Wait+Screen /done \d+:\d+/
Show
Sleep 3s

Hide
Type "/exit" Enter
Sleep 2s
Type "clear" Enter
Type "demo_claude" Enter
Wait+Screen /shortcuts|accept edits|manual mode/
Sleep 1s
Ctrl+L
Sleep 2s
Show
Type "What did we agree about the package manager?"
Sleep 800ms
Enter
Hide
Wait+Screen /done \d+:\d+/
Show
Sleep 5s

Hide
Type "/exit" Enter
Sleep 2s
