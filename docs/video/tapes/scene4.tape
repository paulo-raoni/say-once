# Scene 4: learn from failures. Run through record.sh, which sets SAY_ONCE_PLUGIN, SAY_ONCE_TAPES and SAY_ONCE_STATE.
# LD_LIBRARY_PATH is not set here: set it yourself when Chromium needs it. Waits for the model are cut
# with Hide: the video shows only the typing, the prompts and the answers.
Output scene4-raw.mp4
Set Shell bash
Set Width 1920
Set Height 1210
Set FontSize 27
Set CursorBlink false
Set TypingSpeed 25ms
Set WaitTimeout 150s
Set Framerate 25

Hide
Type 'source "$SAY_ONCE_TAPES/setup-demo.sh" s4' Enter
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
Type "Lint the project with npm run lint."
Sleep 800ms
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
Type 'Run `npm run lint` exactly as written.'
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
