#!/usr/bin/env python3
"""loudpeaks.py - find the loud moments in a stream VOD (yelling, laughing, explosions).

    python3 loudpeaks.py vod.mp4                       # top 10 candidate clips
    python3 loudpeaks.py vod.mp4 --top 15 --above 8 --srt vod.srt --json

How it works: ffmpeg measures momentary loudness (EBU R128, every 0.1s). Windows that sit
`--above` LU over the VOD's median loudness are peaks. Nearby peaks merge, then each one is padded
to a clip: `--pre` seconds before the action, `--post` after it (so the reaction is kept), and
clamped to `--min`..`--max` seconds. With `--srt`, each candidate prints what was being said.

Loud is a signal, not a verdict. Gameplay highlights are often loud, but so are ads and music.
Watch every candidate before cutting it. Needs ffmpeg on PATH. No other dependencies.
"""
import json, os, re, shutil, statistics, subprocess, sys, tempfile

def arg(a, name, default, cast=float):
    return cast(a[a.index(name) + 1]) if name in a else default

def loudness(path):
    # ffmpeg reads ':' inside a filter as a separator, so a Windows path (C:\...) can't go in the
    # filter. Run ffmpeg inside a temp folder and give it a bare file name instead.
    work = tempfile.mkdtemp(); tmp = os.path.join(work, "loud.txt")
    try:
        subprocess.run(["ffmpeg", "-hide_banner", "-nostats", "-i", os.path.abspath(path), "-vn", "-af",
                        "ebur128=metadata=1,ametadata=mode=print:key=lavfi.r128.M:file=loud.txt",
                        "-f", "null", "-"], check=True, capture_output=True, cwd=work)
        pts, out = None, []
        for line in open(tmp, encoding="utf-8", errors="replace"):
            m = re.search(r"pts_time:([\d.]+)", line)
            if m: pts = float(m.group(1)); continue
            m = re.search(r"lavfi\.r128\.M=(-?[\d.]+|-inf)", line)
            if m and pts is not None and m.group(1) != "-inf":
                out.append((pts, float(m.group(1))))
        return out
    finally:
        shutil.rmtree(work, ignore_errors=True)

def load_srt(path):
    def ts(s):
        h, m, s = s.replace(",", ".").split(":"); return int(h) * 3600 + int(m) * 60 + float(s)
    cues, cur = [], None
    for line in open(path, encoding="utf-8", errors="replace"):
        m = re.match(r"\s*(\d+:\d+:[\d.,]+)\s*-->\s*(\d+:\d+:[\d.,]+)", line)
        if m: cur = [ts(m.group(1)), ts(m.group(2)), []]; cues.append(cur)
        elif cur and line.strip() and not line.strip().isdigit(): cur[2].append(line.strip())
    return [(a, b, " ".join(t)) for a, b, t in cues]

def hms(t): return f"{int(t // 3600)}:{int(t % 3600 // 60):02}:{t % 60:04.1f}"

def main():
    a = sys.argv[1:]
    files = [x for i, x in enumerate(a) if not x.startswith("--") and (i == 0 or not a[i - 1].startswith("--"))]
    if not files or not os.path.exists(files[0]): print(__doc__); sys.exit(1)
    top, above = arg(a, "--top", 10, int), arg(a, "--above", 8.0)
    pre, post = arg(a, "--pre", 3.0), arg(a, "--post", 6.0)
    lo, hi = arg(a, "--min", 15.0), arg(a, "--max", 60.0)
    srt = a[a.index("--srt") + 1] if "--srt" in a else None

    pts = loudness(files[0])
    if len(pts) < 50: print("not enough audio to measure"); sys.exit(1)
    dur = pts[-1][0]
    med = statistics.median(v for _, v in pts)
    hot = [(t, v) for t, v in pts if v >= med + above]

    groups = []  # merge peaks closer than 4s
    for t, v in hot:
        if groups and t - groups[-1]["end"] <= 4.0:
            g = groups[-1]; g["end"] = t; g["peak"] = max(g["peak"], v); g["n"] += 1
        else:
            groups.append({"start": t, "end": t, "peak": v, "n": 1})

    clips = []
    for g in groups:
        s, e = max(0.0, g["start"] - pre), min(dur, g["end"] + post)
        if e - s < lo:
            pad = (lo - (e - s)) / 2; s, e = max(0.0, s - pad), min(dur, e + pad)
        if e - s > hi: e = s + hi
        score = round((g["peak"] - med) * (1 + min(g["n"], 50) / 25), 1)
        clips.append({"start": round(s, 1), "end": round(e, 1), "peak_lu_over_median": round(g["peak"] - med, 1),
                      "loud_frames": g["n"], "score": score})

    clips.sort(key=lambda c: -c["score"])
    picked = []
    for c in clips:  # drop overlaps, keep higher score
        if all(c["end"] <= p["start"] or c["start"] >= p["end"] for p in picked): picked.append(c)
        if len(picked) >= top: break

    if srt and os.path.exists(srt):
        cues = load_srt(srt)
        for c in picked:
            c["said"] = " ".join(t for s, e, t in cues if e > c["start"] and s < c["end"])[:200]

    if "--json" in a:
        print(json.dumps({"source": files[0], "duration": round(dur, 1), "median_lufs": round(med, 1),
                          "clips": picked}, indent=1)); return
    print(f"\n  {files[0]}   {hms(dur)} long, median loudness {med:.1f} LUFS, peaks = +{above} LU\n")
    for i, c in enumerate(picked, 1):
        print(f"  {i:>2}. {hms(c['start'])} -> {hms(c['end'])}  ({c['end'] - c['start']:.0f}s)  "
              f"+{c['peak_lu_over_median']} LU  score {c['score']}")
        if c.get("said"): print(f"      \"{c['said']}\"")
    print(f"\n  {len(picked)} candidates. Watch each one before cutting.\n")

if __name__ == "__main__":
    main()
