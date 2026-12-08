#!/usr/bin/env python3
"""Prepare the owner's narration for edit.sh voice. python3 stdlib and ffmpeg only; reads, never writes, the voice folder.

  voice.py [--voice-dir D] [--out-dir O] [--tempo 1.1]

Reads D/narration-edited.wav and D/narration-edited.words.json ([start, end, word] per word) and writes, in O:
  voice-keep.txt   the segments to keep, in the audio file's time (edit.sh KEEP)
  voice-times.txt  element id -> seconds on the final audio (edit.sh TIMES)
  words-final.json [start, end, word] of every kept word, on the final audio

Audio steps, in this order: (1) cut the word "exactly" and the sentence "No stale instructions left behind.";
(2) shorten every pause longer than 0.8 s to 0.8 s; (3) atempo (edit.sh, default here 1.1);
(4) every word timestamp is shifted through 1-3. The transcript's word starts sometimes sit at the end of the
previous word, inside a pause, so a start that falls in a detected silence is moved to the end of that silence.
Then 2.0 s of lead are held before the first word and the video ends 3.0 s after the last word.
"""
import argparse, json, os, re, subprocess, sys

LEAD, TAIL, PAUSE, FADE = 2.0, 3.0, 0.8, 0.025

# Row id -> (anchor number N, words to shift from the anchor word, seconds to add). The anchor numbers are the
# underlined groups of narration.txt; ANCHORS says which spoken words they are (matched by order, not spelling).
ROWS = [
    ("s1-lead", None, 0, 0), ("s1-every", 1, 0, 0), ("s1-mistake", 2, 0, 0), ("s1-who", 3, 0, 0), ("s1-why", 4, 0, 0),
    ("s2-name", 5, 0, 0), ("s2-who", 6, 0, 0), ("s2-when", 7, 0, 0), ("s2-why", 8, 0, 0),
    ("s3-card", 9, 0, 0), ("s3-typing", 9, 6, 0), ("s3-pnpm", 10, -5, 0), ("s3-file", 11, 0, 0),
    ("s3-claudemd", 11, 4, 0), ("s3-newsession", 12, -2, 0), ("s3-ask", 12, 17, 0), ("s3-who", 13, 0, 0),
    ("s4-card", 14, 0, 0), ("s4-rule", 14, 6, 0), ("s4-server-typed", 16, -3, 0), ("s4-server-done", 16, 1, 0),
    ("s4-version-typed", 17, -8, 0), ("s4-version-answer", 17, 2, 0),
    ("s5-card", 19, 0, 0), ("s5-rule", 20, -3, 0), ("s5-redesign", 20, 0, 0), ("s5-merge", 21, -1, 0),
    ("s5-newsession", 22, -7, 0), ("s5-ended", 22, -3, 0),
    ("s6-card", 23, 0, 0), ("s6-typed", 23, 1, 0), ("s6-strike1", 24, -1, 0), ("s6-strike2", 24, 1, 0),
    ("s6-blocked", 25, -3, 0), ("s6-refused", 26, -4, 0), ("s6-unblock", 27, -1, 0),
    ("s7-learns", 28, -2, 0), ("s7-claudemd", 29, 0, 0), ("s7-enforces", 30, 0, 0), ("s7-secrets", 31, -4, 0),
    ("s7-nonet", 31, 1, 0), ("s8-close", 32, 0, 0),
]
# Rows that must stay on screen at least this long (s): the next row starts later if the voice would cut them short.
MIN_ROW = {"s6-strike2": 1.2, "s3-file": 2.5}
# anchor number -> (phrase of spoken words, index of the anchor word inside the phrase). "*" matches any word.
ANCHORS = {
    1: (["every"], 0), 2: (["same", "mistake"], 0), 3: (["remembers", "who"], 1), 4: (["or", "why"], 1),
    5: (["say", "once", "is"], 0), 6: (["with", "who", "said"], 1), 7: (["it", "when"], 1), 8: (["and", "why"], 1),
    9: (["one", "remember"], 0), 10: (["pm", "pm"], 0), 11: (["as", "a", "file"], 2), 12: (["a", "brand", "new"], 1),
    13: (["rule", "who", "said"], 1), 14: (["two"], 0), 15: (["edit", "generated", "files"], 1),
    16: (["the", "server"], 1), 17: (["a", "generated", "file"], 1), 18: (["before", "the"], 0), 19: (["3"], 0),
    20: (["until", "the", "redesigned"], 2), 21: (["i", "merge"], 1), 22: (["has", "ended"], 1), 23: (["4"], 0),
    24: (["one", "strike"], 1), 25: (["a", "block"], 1), 26: (["is", "refused"], 1), 27: (["only", "you"], 1),
    28: (["also", "learns"], 1), 29: (["*", "md", "short"], 0), 30: (["enforce", "the"], 0),
    31: (["to", "store", "secrets"], 2), 32: (["calls", "say", "once"], 1),
}


def norm(w):
    return re.sub(r"[^a-z0-9*]", "", w.lower())


def silences(wav, noise="-38dB", d=0.25):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-i", wav, "-af", f"silencedetect=n={noise}:d={d}", "-f", "null", "-"],
                       capture_output=True, text=True)
    out, start = [], None
    for line in r.stderr.splitlines():
        m = re.search(r"silence_start: ([\d.]+)", line)
        if m:
            start = float(m.group(1))
        m = re.search(r"silence_end: ([\d.]+)", line)
        if m and start is not None:
            out.append((max(start, 0.0), float(m.group(1))))
            start = None
    return out


def refine(words, sil):
    """A start inside a silence moves to its end; an end inside a silence moves to its start."""
    res = []
    for s, e, w in words:
        for a, b in sil:
            if a - 0.02 <= s < b - 0.02:
                s = min(b, e - 0.05) if e - 0.05 > s else s
            if a + 0.02 < e <= b + 0.02 and a > s + 0.05:
                e = a
        res.append([s, e, w])
    return res


def find(words, phrase, start):
    n = len(phrase)
    for i in range(start, len(words) - n + 1):
        if all(p == "*" or norm(words[i + k][2]) == p for k, p in enumerate(phrase)):
            return i
    raise SystemExit(f"anchor phrase {phrase} not found after word {start}")


def main():
    ap = argparse.ArgumentParser()
    home = os.path.expanduser("~/say-once-demo")
    ap.add_argument("--voice-dir", default=home + "/voice")
    ap.add_argument("--out-dir", default=home + "/final")
    ap.add_argument("--tempo", type=float, default=1.1)
    a = ap.parse_args()
    wav = a.voice_dir + "/narration-edited.wav"
    words = json.load(open(a.voice_dir + "/narration-edited.words.json"))
    sil = silences(wav)
    words = refine(words, sil)

    # anchors, by order
    anchor_idx, pos = {}, 0
    for n in sorted(ANCHORS):
        phrase, off = ANCHORS[n]
        anchor_idx[n] = find(words, phrase, pos) + off
        pos = anchor_idx[n]

    # 1. speech to cut: "exactly" and "No stale instructions left behind."
    i_ex = next(i for i, w in enumerate(words) if norm(w[2]) == "exactly")
    i_no = find(words, ["no", "stale", "instructions", "left", "behind"], 0)
    cuts = [(i_ex, i_ex), (i_no, i_no + 4)]
    removed_words = set()
    rem, handled = [], set()
    for i, j in cuts:
        ps, pe = words[i][0], words[j][1]
        removed_words.update(range(i, j + 1))
        sb = next((k for k, (x, y) in enumerate(sil) if ps - 0.2 <= y <= ps + 0.05), None)
        sa = next((k for k, (x, y) in enumerate(sil) if pe - 0.05 <= x <= pe + 0.2), None)
        db = sil[sb][1] - sil[sb][0] if sb is not None else 0.0
        da = sil[sa][1] - sil[sa][0] if sa is not None else 0.0
        if db + da > PAUSE:   # speech and the silences around it go; 0.8 s of pause stays
            kl = min(db, PAUSE / 2) if sb is not None else 0.0
            kr = PAUSE - kl
            ra = sil[sb][0] if sb is not None else ps
            rb = sil[sa][1] if sa is not None else pe
            rem.append((ra + kl, rb - kr))
            handled.update(k for k in (sb, sa) if k is not None)
        else:
            rem.append((ps, pe))
    # 2. every other pause longer than 0.8 s keeps 0.8 s
    first_on = words[0][0]
    for k, (x, y) in enumerate(sil):
        if k in handled or y - x <= PAUSE or x < first_on - 0.5 or y > words[-1][1] + 0.1:
            continue
        rem.append((x + PAUSE / 2, y - PAUSE / 2))
    rem.sort()
    merged = []
    for x, y in rem:
        if merged and x <= merged[-1][1] + 1e-6:
            merged[-1] = (merged[-1][0], max(merged[-1][1], y))
        else:
            merged.append((x, y))

    k0 = max(first_on - 0.4, 0.0)
    k1 = words[-1][1] + 0.3
    keep, cur = [], k0
    for x, y in merged:
        if y <= k0 or x >= k1:
            continue
        if x > cur:
            keep.append((cur, x))
        cur = max(cur, y)
    if cur < k1:
        keep.append((cur, k1))
    pad = LEAD * a.tempo - (first_on - k0)
    offs, tot = [], pad
    for x, y in keep:
        offs.append(tot)
        tot += y - x

    def joined(t):
        if t <= keep[0][0]:
            return pad
        for (x, y), o in zip(keep, offs):
            if x <= t <= y:
                return o + t - x
        for i in range(len(keep) - 1):   # inside a cut: the point where the cut joins
            if keep[i][1] < t < keep[i + 1][0]:
                return offs[i + 1]
        return tot

    final = lambda t: joined(t) / a.tempo
    wf = [[round(final(s), 3), round(final(e), 3), w] for i, (s, e, w) in enumerate(words) if i not in removed_words]
    end_video = wf[-1][1] + TAIL

    os.makedirs(a.out_dir, exist_ok=True)
    with open(a.out_dir + "/voice-keep.txt", "w") as f:
        f.write(f"pad {pad:.3f}\n")
        for x, y in keep:
            f.write(f"{x:.3f} {y:.3f}\n")
    with open(a.out_dir + "/voice-times.txt", "w") as f:
        times = []
        for rid, n, k, sec in ROWS:
            times.append([rid, 0.0 if n is None else final(words[anchor_idx[n] + k][0]) + sec])
        for i, (rid, t) in enumerate(times[:-1]):
            if rid in MIN_ROW and times[i + 1][1] < t + MIN_ROW[rid]:
                times[i + 1][1] = t + MIN_ROW[rid]
        prev = -1
        for rid, t in times:
            if t <= prev:
                raise SystemExit(f"row {rid} at {t:.2f} does not come after the previous row ({prev:.2f})")
            prev = t
            f.write(f"{rid} {t:.3f}\n")
        f.write(f"END {end_video:.3f}\n")
    json.dump(wf, open(a.out_dir + "/words-final.json", "w"), ensure_ascii=False)
    print(f"kept {len(keep)} segments, joined audio {tot / a.tempo:.2f} s after tempo {a.tempo}, video ends {end_video:.2f} s")
    for n in sorted(anchor_idx):
        w = words[anchor_idx[n]]
        print(f"anchor {n:2d} {w[2]:12s} original {w[0]:7.2f} s  final {final(w[0]):7.2f} s")


if __name__ == "__main__":
    main()
