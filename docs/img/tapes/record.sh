#!/usr/bin/env bash
# Re-record docs/img/hero.gif and docs/img/rules.png from real, interactive Claude Code sessions.
# Needs vhs, ttyd, ffmpeg and a signed-in `claude`. Run from anywhere:
#   docs/img/tapes/record.sh
# If vhs's Chromium cannot start for lack of libnss3 and libnspr4, unpack them into a folder and
# set LD_LIBRARY_PATH to it before running. Model replies differ from take to take: look at the
# result, and run again if the refusal or the three rules are not on screen.
set -euo pipefail
root=$(cd "$(dirname "$0")/../../.." && pwd)
work=$(mktemp -d)
export SAY_ONCE_PLUGIN="$root/solution" SAY_ONCE_TAPES="$root/docs/img/tapes"
cd "$work"
vhs "$SAY_ONCE_TAPES/hero.tape"
vhs "$SAY_ONCE_TAPES/rules.tape"
# The Claude Code start header (plan, folder) stays in the top 145 px of the hero because the
# terminal is tall enough that the screen never scrolls: crop it away, never blur it. The rules
# screen has scrolled past the header; look at the PNG to confirm.
# 145 is fixed: it is the header height of the Claude Code version recorded (2.1.337). If a new version
# has a taller or shorter header, change the 145 in the crop filter below after looking at the first frame.
ffmpeg -y -loglevel error -i hero-raw.gif \
  -vf "crop=iw:ih-145:0:145,scale=900:-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=64[p];[b][p]paletteuse" \
  "$root/docs/img/hero.gif"
cp rules-raw.png "$root/docs/img/rules.png"
rm -rf "$work"
