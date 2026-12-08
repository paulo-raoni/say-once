#!/usr/bin/env bash
# edit.sh: builds the demo video from the raw clips and stills. Needs bash, awk and ffmpeg only.
#
#   edit.sh plan       print the anchor times and the resolved timeline, and check it; no video
#   edit.sh captions   the review cut: the v3 sentence being read is burned at the bottom
#   edit.sh voice      the final cut: the owner's audio under the picture, no burned captions
#
# Where things are (override with env vars):
#   DEMO_DIR  default $HOME/say-once-demo   holds raw/clips, raw/stills, final/, voice/
#   Output    captions: $DEMO_DIR/final/say-once-captions.mp4, voice: $DEMO_DIR/final/say-once.mp4
#   (OUT overrides the output path.)
#
# Files next to this script:
#   narration.txt  the v3 text block of plan/s8/video/script.md, without the closing "may improvise"
#                  note. Words are counted at 140 a minute (WPM). Marks and [notes] are not words.
#                  "/" = 0.3 s, "//" = 1 s. Speech starts 2 s in (LEAD) and the video ends 3 s after
#                  the last word (TAIL). Each _underlined_ group is an anchor, numbered 1.. in order.
#   timeline.txt   one row per element, fields separated by "|":
#                    id | scene | element | anchor | offset | source | strips | boxes | dim | text
#                  anchor  N:word, the N-th anchor and its first word (checked); 0:start is time 0.
#                  offset  seconds added to the anchor time. A row lasts until the next row starts.
#                  source  clip:FILE@A-B  play clip FILE from A to B seconds (never faster than 1.5x,
#                                         shorter than the row: the last frame is held)
#                          frame:FILE@T   the frame of clip FILE at T seconds, held
#                          still:FILE     a PNG from raw/stills, held
#                          none           the dark background
#                  strips  "full" (the whole frame, only as a dimmed background) or one or more crop
#                          boxes x,y,w,h in source pixels, separated by ";", stacked top to bottom.
#                          Each shows whole lines, at most 1920 wide, so the zoom is at least 1x (largest that fits). "-" with none.
#                  boxes   highlight boxes x,y,w,h,RRGGBB separated by ";", or "-". Inside them the
#                          source is bright and framed; the rest of the source is dimmed.
#                  dim     brightness of the rest of the source (1 = not dimmed).
#                  text    items separated by " ;; ", each STYLE=Text (styles: see style() below).
#
# Voice version (needs the owner's audio; built with voice.py):
#   VOICE_AUDIO  the audio file (required)
#   TIMES        default $DEMO_DIR/voice/times.txt. One line per timeline id: "<id> <seconds>", the start
#                of that row on the JOINED audio, plus one line "END <seconds>" for the end of the video.
#                Every id of timeline.txt must appear. Blank lines and lines starting with # are ignored.
#   KEEP         default $DEMO_DIR/voice/keep.txt. One line per kept audio segment, in order:
#                "<start> <end>" in seconds in the audio file, or "pad <seconds>" for silence. The joins get
#                25 ms fades. ATEMPO (default 1) is applied to the joined audio, so TIMES are on the result.
#                voice.py writes KEEP and TIMES from the owner's word timestamps. The edit cuts those segments out and joins
#                them; the result is laid under the picture, and TIMES refers to the joined audio.
#
# Nothing is written outside the output file and a temporary folder that is removed on exit.
set -euo pipefail

HERE=$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)
MODE=${1:-captions}
DEMO=${DEMO_DIR:-$HOME/say-once-demo}
RAW=$DEMO/raw
WPM=${WPM:-140}; LEAD=${LEAD:-2}; TAIL=${TAIL:-3}
FPS=25; AREA_H=940; BG=141414
FONT=/usr/share/fonts/truetype/dejavu
case $MODE in plan|captions|voice) ;; *) echo "usage: edit.sh plan|captions|voice" >&2; exit 2;; esac
command -v ffmpeg >/dev/null || { echo "ffmpeg not found" >&2; exit 1; }

W=$(mktemp -d)
trap 'rm -rf "$W"' EXIT
fail() { echo "edit.sh: $*" >&2; exit 1; }

# ---- 1. estimate the anchors and the sentences from narration.txt -------------------------------
awk -v LEAD="$LEAD" -v WPM="$WPM" '
function clean(s){ gsub(/[_.,:?!]/,"",s); return tolower(s) }
BEGIN{ t=LEAD; n=0; ns=0; cur=""; st=0 }
{ for(i=1;i<=NF;i++){ tok=$i
    if(tok=="/"||tok=="//"){ if(cur!=""){ ns++; printf "%d\t%.3f\t%.3f\t%s\n", ns, st, t, cur > SENT; cur="" } t+=(tok=="/"?0.3:1); continue }
    if(tok ~ /^\[/){ if(tok !~ /\]/) inb=1; continue }
    if(inb){ if(tok ~ /\]/) inb=0; continue }
    if(tok ~ /^_/){ n++; printf "A %d %.3f %s\n", n, t, clean(tok) > ANCH }
    if(tok ~ /[A-Za-z0-9]/){
      if(cur==""){ st=t }
      w=tok; gsub(/_/,"",w); cur=(cur==""?w:cur " " w); t+=60/WPM
      if(w ~ /[.?:!]$/){ ns++; printf "%d\t%.3f\t%.3f\t%s\n", ns, st, t, cur > SENT; cur="" }
    } } }
END{ if(cur!=""){ ns++; printf "%d\t%.3f\t%.3f\t%s\n", ns, st, t, cur > SENT }
     printf "%.3f\n", t > ENDF }' ANCH="$W/anchors.txt" SENT="$W/sentences.txt" ENDF="$W/speech_end.txt" "$HERE/narration.txt"
SPEECH_END=$(cat "$W/speech_end.txt")

# ---- 2. read the timeline, resolve the start of every row ---------------------------------------
grep -v '^[[:space:]]*#' "$HERE/timeline.txt" | grep -v '^[[:space:]]*$' > "$W/rows.raw"
NROWS=$(wc -l < "$W/rows.raw")
if [ "$MODE" = voice ]; then
  TIMES=${TIMES:-$DEMO/voice/times.txt}
  [ -f "$TIMES" ] || fail "voice: $TIMES not found"
  grep -v '^[[:space:]]*#' "$TIMES" | grep -v '^[[:space:]]*$' > "$W/times.clean"
fi
awk -F'|' -v MODE="$MODE" -v TAIL="$TAIL" -v SPEECH_END="$SPEECH_END" -v ANCH="$W/anchors.txt" -v TIMESF="$W/times.clean" '
function trim(s){ gsub(/^[ \t]+|[ \t]+$/,"",s); return s }
function clean(s){ gsub(/[_.,:?!]/,"",s); return tolower(s) }
BEGIN{
  while((getline l < ANCH)>0){ split(l,a," "); at[a[2]]=a[3]; aw[a[2]]=a[4] }
  if(MODE=="voice"){ while((getline l < TIMESF)>0){ split(l,a," "); vt[a[1]]=a[2] } total=vt["END"]; if(total=="") { print "ERR voice: no END line in times" > "/dev/stderr"; exit 1 } }
  else total=SPEECH_END+TAIL
}
{ n++; for(i=1;i<=10;i++) f[i]=trim($i); id[n]=f[1]
  if(MODE=="voice"){ if(!(f[1] in vt)){ print "ERR voice: id " f[1] " missing from times" > "/dev/stderr"; exit 1 } s=vt[f[1]] }
  else { split(f[4],an,":"); N=an[1]+0
    if(N>0){ if(!(N in at)){ print "ERR " f[1] ": no anchor " N > "/dev/stderr"; exit 1 }
      split(an[2],w1," "); if(clean(w1[1])!=aw[N]){ print "ERR " f[1] ": anchor " N " is \"" aw[N] "\", the row says \"" an[2] "\"" > "/dev/stderr"; exit 1 }
      s=at[N]+f[5] } else s=f[5]+0 }
  st[n]=s; line[n]=$0 }
END{ for(i=1;i<=n;i++){ e=(i<n)?st[i+1]:total
    if(e-st[i]<0.5){ print "ERR " id[i] ": lasts " e-st[i] " s (start " st[i] ", end " e ")" > "/dev/stderr"; exit 1 }
    printf "%s|%.3f|%.3f\n", line[i], st[i], e } }' "$W/rows.raw" > "$W/rows.res" || exit 1
TOTAL=$(awk -F'|' 'END{print $NF}' "$W/rows.res")

# captions: a caption part (the text between two "/" marks) starts at its own time, but never before the row that is
# on screen when the part ends: the picture it talks about. It stays until the next part starts.
awk -F'\t' -v se="$SPEECH_END" -v tot="$TOTAL" -v ROWS="$W/rows.res" '
  BEGIN{ while((getline l < ROWS)>0){ m=split(l,f,"|"); nr++; rs[nr]=f[m-1] } prev=0 }
  { r=0; for(i=1;i<=nr;i++) if(rs[i]<=$3-0.02) r=i
    c=$2; if(r && rs[r]>c) c=rs[r]; if(c<prev) c=prev; prev=c; n++; cs[n]=c; tx[n]=$4 }
  END{ for(i=1;i<=n;i++){ e=(i<n)?cs[i+1]:((se+1<tot)?se+1:tot); printf "%.3f\t%.3f\t%s\n", cs[i], e, tx[i] } }' "$W/sentences.txt" > "$W/captions.txt"
if [ "$MODE" = plan ]; then
  echo "anchors (estimate at $WPM wpm):"; cat "$W/anchors.txt"
  echo "speech ends $SPEECH_END s, video ends $TOTAL s"
  echo "captions (start end text):"; cat "$W/captions.txt"
  echo "timeline (id scene start end source):"
  awk -F'|' '{ gsub(/ +/," ",$6); printf "%-14s %s %8.2f %8.2f  %s\n", $1, $2, $(NF-1), $NF, $6 }' "$W/rows.res"
fi

# ---- 3. check every row (zoom, speed, length) ---------------------------------------------------
err=0
while IFS='|' read -r id scene elem anchor off src strips boxes dim text s e; do
  for v in id scene elem anchor off src strips boxes dim text; do eval "$v=\$(echo \"\${$v}\" | sed 's/^ *//;s/ *\$//')"; done
  dur=$(awk -v s="$s" -v e="$e" 'BEGIN{print e-s}')
  case $src in
    clip:*) f=${src#clip:}; file=${f%@*}; ab=${f#*@}; a=${ab%-*}; b=${ab#*-}
            [ -f "$RAW/clips/$file" ] || { echo "ERR $id: no clip $file" >&2; err=1; }
            awk -v a="$a" -v b="$b" -v d="$dur" 'BEGIN{ if((b-a)/d>1.5) exit 1 }' || { echo "ERR $id: needs more than 1.5x speed ($a-$b in $dur s)" >&2; err=1; } ;;
    frame:*) f=${src#frame:}; [ -f "$RAW/clips/${f%@*}" ] || { echo "ERR $id: no clip ${f%@*}" >&2; err=1; } ;;
    still:*) [ -f "$RAW/stills/${src#still:}" ] || { echo "ERR $id: no still ${src#still:}" >&2; err=1; } ;;
    none) ;;
    *) echo "ERR $id: bad source $src" >&2; err=1 ;;
  esac
  if [ "$strips" != "-" ] && [ "$strips" != full ]; then
    awk -v st="$strips" -v id="$id" 'BEGIN{ n=split(st,p,";"); mw=0; sh=0
      for(i=1;i<=n;i++){ split(p[i],c,","); if(c[3]>1920){ print "ERR " id ": strip wider than the frame" > "/dev/stderr"; exit 1 } if(c[3]>mw) mw=c[3]; sh+=c[4] }
      z=1920/mw; z2=(940-16*(n-1))/sh; if(z2<z) z=z2
      if(z<1){ print "ERR " id ": zoom " z " is below 1x" > "/dev/stderr"; exit 1 } }' || err=1
  elif [ "$strips" = full ]; then
    awk -v d="$dim" 'BEGIN{ exit (d>0.35) }' || { echo "ERR $id: full frame only as a dimmed background" >&2; err=1; }
  fi
done < "$W/rows.res"
[ $err = 0 ] || exit 1
awk -v t="$TOTAL" 'BEGIN{ if(t>180){ print "ERR the video is " t " s, over the 180 s cap" > "/dev/stderr"; exit 1 } }'
[ "$MODE" = plan ] && { echo "plan ok: $NROWS rows"; exit 0; }

# ---- 4. render one segment per row --------------------------------------------------------------
style() { # STYLE -> fontfile:size:color:x:y:box (box color or 0 for none)
  case $1 in
    card)     echo "$FONT/DejaVuSans-Bold.ttf:76:white:(w-text_w)/2:(h-text_h)/2-70:0" ;;
    cardsub)  echo "$FONT/DejaVuSans.ttf:48:0xc8c8c8:(w-text_w)/2:(h-text_h)/2+60:0" ;;
    title)    echo "$FONT/DejaVuSans-Bold.ttf:150:white:(w-text_w)/2:(h-text_h)/2-170:0" ;;
    tagline)  echo "$FONT/DejaVuSans.ttf:54:0xd8d8d8:(w-text_w)/2:(h-text_h)/2-30:0" ;;
    big)      echo "$FONT/DejaVuSans-Bold.ttf:80:white:(w-text_w)/2:90:0x000000@0.55" ;;
    sub)      echo "$FONT/DejaVuSans.ttf:54:white:(w-text_w)/2:240:0x000000@0.55" ;;
    subred)   echo "$FONT/DejaVuSans-Bold.ttf:54:0xff6060:(w-text_w)/2:330:0x000000@0.55" ;;
    q1)       echo "$FONT/DejaVuSans-Bold.ttf:260:0xffb000:(w/2-480)-text_w/2:(h-text_h)/2+90:0" ;;
    q2)       echo "$FONT/DejaVuSans-Bold.ttf:260:0xffb000:(w/2+480)-text_w/2:(h-text_h)/2+90:0" ;;
    b1g)      echo "$FONT/DejaVuSans-Bold.ttf:72:0x9a9a9a:(w/4)-text_w/2:760:0x333333@0.95" ;;
    b2g)      echo "$FONT/DejaVuSans-Bold.ttf:72:0x9a9a9a:(w/2)-text_w/2:760:0x333333@0.95" ;;
    b3g)      echo "$FONT/DejaVuSans-Bold.ttf:72:0x9a9a9a:(3*w/4)-text_w/2:760:0x333333@0.95" ;;
    b1)       echo "$FONT/DejaVuSans-Bold.ttf:72:white:(w/4)-text_w/2:760:0x2a6bd6@0.95" ;;
    b2)       echo "$FONT/DejaVuSans-Bold.ttf:72:white:(w/2)-text_w/2:760:0x2a6bd6@0.95" ;;
    b3)       echo "$FONT/DejaVuSans-Bold.ttf:72:white:(3*w/4)-text_w/2:760:0x2a6bd6@0.95" ;;
    badge)    echo "$FONT/DejaVuSans-Bold.ttf:64:white:(w-text_w)/2:60:0x2a6bd6@0.95" ;;
    badgegreen) echo "$FONT/DejaVuSans-Bold.ttf:64:white:(w-text_w)/2:60:0x1f8f3a@0.95" ;;
    note)     echo "$FONT/DejaVuSans.ttf:34:0xe0e0e0:(w-text_w)-40:870:0x000000@0.55" ;;
    counter)  echo "$FONT/DejaVuSans-Bold.ttf:130:white:(w-text_w)-60:50:0x000000@0.55" ;;
    counterred) echo "$FONT/DejaVuSans-Bold.ttf:130:0xffffff:(w-text_w)-60:50:0xc62828@0.95" ;;
    l1) echo "$FONT/DejaVuSans-Bold.ttf:56:white:(w-text_w)/2:150:0x000000@0.6" ;;
    l2) echo "$FONT/DejaVuSans-Bold.ttf:56:white:(w-text_w)/2:270:0x000000@0.6" ;;
    l3) echo "$FONT/DejaVuSans-Bold.ttf:56:white:(w-text_w)/2:390:0x000000@0.6" ;;
    l4) echo "$FONT/DejaVuSans-Bold.ttf:56:white:(w-text_w)/2:510:0x000000@0.6" ;;
    lnote) echo "$FONT/DejaVuSans-Bold.ttf:56:0xd0d0d0:(w-text_w)/2:690:0x000000@0.6" ;;
    install)  echo "$FONT/DejaVuSansMono.ttf:40:0xe8e8e8:(w-text_w)/2:(h-text_h)/2+110:0" ;;
    link)     echo "$FONT/DejaVuSansMono-Bold.ttf:48:white:(w-text_w)/2:(h-text_h)/2+230:0" ;;
    *) return 1 ;;
  esac
}
ff() { ffmpeg -v error -nostdin -y "$@"; }
mkdir -p "$W/seg" "$W/txt"
: > "$W/concat.txt"
prev_f=0; idx=0
while IFS='|' read -r id scene elem anchor off src strips boxes dim text s e; do
  for v in id src strips boxes dim text; do eval "$v=\$(echo \"\${$v}\" | sed 's/^ *//;s/ *\$//')"; done
  idx=$((idx+1))
  f1=$(awk -v e="$e" -v fps=$FPS 'BEGIN{printf "%d", e*fps+0.5}')
  nf=$((f1-prev_f)); prev_f=$f1; dur=$(awk -v n=$nf -v fps=$FPS 'BEGIN{print n/fps}')
  inp=(); vf="[0:v]"
  case $src in
    clip:*) f=${src#clip:}; file=${f%@*}; ab=${f#*@}; a=${ab%-*}; b=${ab#*-}
      awk -v a="$a" -v b="$b" -v d="$dur" 'BEGIN{ l=b-a; if(l>=d){ sp=l/d; if(sp>1.5) sp=1.5; printf "%.4f %.4f\n", d*sp, sp } else printf "%.4f 1\n", l }' > "$W/sp"
      read -r take sp < "$W/sp"
      inp=(-ss "$a" -t "$take" -i "$RAW/clips/$file")
      vf+="setpts=PTS/$sp,fps=$FPS,tpad=stop_mode=clone:stop=-1,setsar=1[src];" ;;
    frame:*) f=${src#frame:}; file=${f%@*}; t=${f#*@}
      ff -ss "$t" -i "$RAW/clips/$file" -frames:v 1 "$W/fr_$idx.png"
      inp=(-loop 1 -framerate $FPS -i "$W/fr_$idx.png"); vf+="fps=$FPS,setsar=1[src];" ;;
    still:*) inp=(-loop 1 -framerate $FPS -i "$RAW/stills/${src#still:}"); vf+="fps=$FPS,setsar=1[src];" ;;
    none) inp=(-f lavfi -i "color=c=0x$BG:s=1920x1080:r=$FPS"); vf+="setsar=1[src];" ;;
  esac
  cur=src
  if [ "$src" != none ]; then
    # dim the source; paste the highlight boxes back bright and frame them
    if [ "$boxes" != "-" ]; then
      nb=$(awk -v b="$boxes" 'BEGIN{print split(b,x,";")}')
      outs=""; for k in $(seq 0 "$nb"); do outs+="[s$k]"; done
      vf+="[$cur]split=$((nb+1))$outs;"
      vf+="[s0]colorchannelmixer=rr=$dim:gg=$dim:bb=$dim[m0];"
      k=0; draw=""
      IFS=';' read -ra BX <<< "$boxes"
      for bx in "${BX[@]}"; do
        k=$((k+1)); IFS=',' read -r bx_x bx_y bx_w bx_h bx_c <<< "$bx"
        vf+="[s$k]crop=$bx_w:$bx_h:$bx_x:$bx_y[c$k];[m$((k-1))][c$k]overlay=$bx_x:$bx_y[m$k];"
        draw+="drawbox=$bx_x:$bx_y:$bx_w:$bx_h:color=0x$bx_c:t=5,"
      done
      vf+="[m$nb]${draw%,}[dimmed];"; cur=dimmed
    elif awk -v d="$dim" 'BEGIN{exit (d>=1)}'; then
      vf+="[$cur]colorchannelmixer=rr=$dim:gg=$dim:bb=$dim[dimmed];"; cur=dimmed
    fi
    # crop and stack the strips, or scale the whole frame
    if [ "$strips" = full ]; then
      vf+="[$cur]scale=1920:$AREA_H:force_original_aspect_ratio=decrease,pad=1920:1080:(1920-iw)/2:(940-ih)/2:color=0x$BG[canvas];"
    else
      IFS=';' read -ra ST <<< "$strips"; n=${#ST[@]}
      zoom=$(awk -v st="$strips" -v ah=$AREA_H 'BEGIN{ n=split(st,p,";"); mw=0; sh=0
        for(i=1;i<=n;i++){ split(p[i],c,","); if(c[3]>mw) mw=c[3]; sh+=c[4] }
        z=1920/mw; z2=(ah-16*(n-1))/sh; if(z2<z) z=z2; print z }')
      outs=""; for k in $(seq 1 "$n"); do outs+="[p$k]"; done
      vf+="[$cur]split=$n$outs;"
      lbl=""; k=0
      for sx in "${ST[@]}"; do
        k=$((k+1)); IFS=',' read -r sx_x sx_y sx_w sx_h <<< "$sx"
        sw=$(awk -v w="$sx_w" -v z="$zoom" 'BEGIN{printf "%d", int(w*z/2+0.5)*2}')
        sh=$(awk -v h="$sx_h" -v z="$zoom" 'BEGIN{printf "%d", int(h*z/2+0.5)*2}')
        gap=0; [ $k -lt $n ] && gap=16
        vf+="[p$k]crop=$sx_w:$sx_h:$sx_x:$sx_y,scale=$sw:$sh:flags=lanczos,pad=1920:$((sh+gap)):(1920-iw)/2:0:color=0x$BG[z$k];"
        lbl+="[z$k]"
      done
      if [ "$n" -gt 1 ]; then vf+="${lbl}vstack=inputs=$n[stk];"; last=stk; else last=z1; fi
      vf+="[$last]pad=1920:1080:0:($AREA_H-ih)/2:color=0x$BG[canvas];"
    fi
  else
    vf+="[src]null[canvas];"
  fi
  # text items
  cur=canvas; k=0
  if [ -n "$text" ] && [ "$text" != "-" ]; then
    awk -v t="$text" 'BEGIN{ n=split(t,p," ;; "); for(i=1;i<=n;i++) print p[i] }' > "$W/items"
    while IFS= read -r item; do
      sty=${item%%=*}; body=${item#*=}
      IFS=: read -r ff_file ff_size ff_col ff_x ff_y ff_box <<< "$(style "$sty")" || fail "$id: unknown style $sty"
      k=$((k+1)); printf '%s' "$body" > "$W/txt/$idx.$k.txt"
      dt="drawtext=fontfile=$ff_file:textfile=$W/txt/$idx.$k.txt:expansion=none:fontsize=$ff_size:fontcolor=$ff_col:x=$ff_x:y=$ff_y"
      [ "$ff_box" != 0 ] && dt+=":box=1:boxcolor=$ff_box:boxborderw=18"
      vf+="[$cur]$dt[t$k];"; cur=t$k
    done < "$W/items"
  fi
  vf+="[$cur]format=yuv420p[out]"
  printf '%s' "$vf" > "$W/graph.txt"
  ff "${inp[@]}" -filter_complex_script "$W/graph.txt" -map "[out]" -frames:v "$nf" -r $FPS \
     -c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p -g $FPS -an "$W/seg/$(printf %03d $idx)-$id.mp4" \
     || fail "ffmpeg failed on row $id"
  echo "file '$W/seg/$(printf %03d $idx)-$id.mp4'" >> "$W/concat.txt"
done < "$W/rows.res"

# ---- 5. join, then captions or audio ------------------------------------------------------------
mkdir -p "$DEMO/final"
ff -f concat -safe 0 -i "$W/concat.txt" -c copy "$W/joined.mp4"
if [ "$MODE" = captions ]; then
  OUT=${OUT:-$DEMO/final/say-once-captions.mp4}
  # one sentence at a time; each stays until the next starts
  : > "$W/cap.graph"; cur=0:v; k=0
  CAP_SIZE=40   # one caption font size everywhere
  while IFS=$'\t' read -r s nxt text; do
    printf '%s' "$text" | fold -s -w 68 | sed 's/ *$//' > "$W/capwrap.txt"
    nl=$(awk "END{print NR}" "$W/capwrap.txt"); li=0
    while IFS= read -r cl || [ -n "$cl" ]; do   # one drawtext per line: a newline inside drawtext text draws a stray glyph
      li=$((li+1)); k=$((k+1)); printf '%s' "$cl" > "$W/txt/cap$k.txt"
      printf '[%s]drawtext=fontfile=%s/DejaVuSans.ttf:textfile=%s/txt/cap%s.txt:expansion=none:fontsize=%s:fontcolor=white:x=(w-text_w)/2:y=h-text_h-34-%s*60:box=1:boxcolor=0x000000@0.6:boxborderw=12:enable=%s[c%s];' \
        "$([ $k = 1 ] && echo 0:v || echo c$((k-1)))" "$FONT" "$W" "$k" "$CAP_SIZE" "$((nl-li))" "'gte(t,$s)*lt(t,$nxt)'" "$k" >> "$W/cap.graph"
    done < "$W/capwrap.txt"
  done < "$W/captions.txt"
  printf '[c%s]format=yuv420p[out]' "$k" >> "$W/cap.graph"
  ff -i "$W/joined.mp4" -filter_complex_script "$W/cap.graph" -map "[out]" -r $FPS \
     -c:v libx264 -preset medium -crf 20 -pix_fmt yuv420p -movflags +faststart -an "$OUT"
else
  OUT=${OUT:-$DEMO/final/say-once.mp4}
  [ -n "${VOICE_AUDIO:-}" ] && [ -f "$VOICE_AUDIO" ] || fail "voice: set VOICE_AUDIO to the audio file"
  KEEP=${KEEP:-$DEMO/voice/keep.txt}; [ -f "$KEEP" ] || fail "voice: $KEEP not found"
  ag=""; n=0; fd=0.025
  while read -r ks ke _; do
    case $ks in ''|'#'*) continue;; esac
    n=$((n+1))
    if [ "$ks" = pad ]; then   # "pad S": S seconds of silence
      ag+="anullsrc=r=48000:cl=mono,atrim=duration=$ke,asetpts=PTS-STARTPTS[a$n];"
    else                      # "A B": the audio from A to B, with short fades at the joins
      d=$(awk -v a="$ks" -v b="$ke" 'BEGIN{printf "%.3f", b-a}')
      ag+="[1:a]atrim=start=$ks:end=$ke,asetpts=PTS-STARTPTS,aresample=48000,afade=t=in:d=$fd,afade=t=out:st=$(awk -v d="$d" -v f=$fd 'BEGIN{printf "%.3f", d-f}'):d=$fd[a$n];"
    fi
  done < "$KEEP"
  [ $n -gt 0 ] || fail "voice: $KEEP has no segments"
  for i in $(seq 1 $n); do ag+="[a$i]"; done
  ag+="concat=n=$n:v=0:a=1,atempo=${ATEMPO:-1},aresample=48000[aud]"
  printf '%s' "$ag" > "$W/audio.graph"
  ff -i "$W/joined.mp4" -i "$VOICE_AUDIO" -filter_complex_script "$W/audio.graph" -map 0:v -map "[aud]" \
     -c:v copy -c:a aac -b:a 160k -t "$TOTAL" -movflags +faststart "$OUT"
fi
echo "wrote $OUT ($(ffprobe -v error -show_entries format=duration -of csv=p=0 "$OUT") s)"
