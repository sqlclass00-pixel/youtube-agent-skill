#!/usr/bin/env python3
"""cut.py - actually cut the video, with ffmpeg.

  Vertical Short, center crop:
    python3 cut.py short in.mp4 --start 1:02:10 --end 1:02:48 --out clip.mp4
  Vertical Short, facecam on top + gameplay below (GTA / stream layout):
    python3 cut.py short in.mp4 --start 3730 --end 3768 --cam 1500,780,420,300 --out clip.mp4
      --cam x,y,w,h is the facecam box in the SOURCE frame (pixels). Get it from a frame:
      python3 cut.py frame in.mp4 --at 60 --out frame.png   then look at frame.png.
  Vertical Short, gameplay with no facecam (4:3 centre crop over a blurred copy of the frame):
    python3 cut.py short in.mp4 --start 1:02:10 --end 1:02:48 --layout blur --out clip.mp4
  Hook text on screen for the first 3.5 seconds ("\\n" or "|" for a second line):
    ... --hook "FAKE FIREMEN|TAKE A CAR"
  Burn captions into a Short (srt timed to the full video; it is re-timed to the clip):
    ... --srt vod.srt
  Streamer handle on screen for the whole clip (most clipping campaigns require it):
    ... --handle "twitch.tv/Lysium"          (optional --font path/to/font.ttf)
  Apply an edit decision list from deadair.py --json (removes the cuts, keeps the rest):
    python3 cut.py edl in.mp4 --edl cuts.json --out tight.mp4
  Grab a frame:
    python3 cut.py frame in.mp4 --at 90 --out frame.png

Options: --crf 20 (quality, lower = better), --preset veryfast, --cam-share 0.35 (facecam share of
the 1920px height). Output is H.264/AAC MP4, 1080x1920 for Shorts. Needs ffmpeg + ffprobe on PATH.
"""
import json, os, re, subprocess, sys, tempfile

def opt(a, name, default=None):
    return a[a.index(name) + 1] if name in a else default

def secs(s):
    if s is None: return None
    p = [float(x) for x in str(s).split(":")]
    return sum(v * 60 ** i for i, v in enumerate(reversed(p)))

def run(cmd):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode: sys.stderr.write(r.stderr[-2000:]); sys.exit(r.returncode)
    return r.stdout

def probe(path):
    d = json.loads(run(["ffprobe", "-v", "error", "-print_format", "json", "-show_streams", "-show_format", path]))
    v = next((s for s in d["streams"] if s["codec_type"] == "video"), None)
    has_audio = any(s["codec_type"] == "audio" for s in d["streams"])
    if not v: sys.exit(f"no video stream in {path}")
    return {"w": int(v["width"]), "h": int(v["height"]), "dur": float(d["format"]["duration"]), "audio": has_audio}

def retime_srt(src, start, end, dst):
    def ts(s):
        h, m, x = s.replace(",", ".").split(":"); return int(h) * 3600 + int(m) * 60 + float(x)
    def fmt(t):
        t = max(0.0, t); ms = int(round(t * 1000))
        return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"
    cues, cur = [], None
    for line in open(src, encoding="utf-8", errors="replace"):
        m = re.match(r"\s*(\d+:\d+:[\d.,]+)\s*-->\s*(\d+:\d+:[\d.,]+)", line)
        if m: cur = [ts(m.group(1)), ts(m.group(2)), []]; cues.append(cur)
        elif cur and line.strip() and not line.strip().isdigit(): cur[2].append(line.strip())
    n = 0
    with open(dst, "w", encoding="utf-8") as f:
        for s, e, t in cues:
            if e <= start or s >= end or not t: continue
            n += 1
            f.write(f"{n}\n{fmt(s - start)} --> {fmt(min(e, end) - start)}\n{' '.join(t)}\n\n")
    return n

def sub_filter(path):
    p = path.replace("\\", "/").replace(":", "\\:").replace("'", "\\'")
    return (f"subtitles='{p}':force_style='FontName=Arial,Fontsize=14,Bold=1,PrimaryColour=&H0000FFFF,"
            f"OutlineColour=&H00000000,BorderStyle=1,Outline=3,Shadow=0,Alignment=2,MarginV=50'")

def font_arg(a):
    f = opt(a, "--font")
    if not f:
        for c in ("C:/Windows/Fonts/arialbd.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
                  "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
            if os.path.exists(c): f = c; break
    if not f: return "font=Sans"
    return "fontfile='" + f.replace("\\", "/").replace(":", "\\:") + "'"

def handle_filter(a, text):
    t = text.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\u2019")
    return (f"drawtext={font_arg(a)}:text='{t}':fontsize=54:fontcolor=white:borderw=4:bordercolor=black:"
            f"box=1:boxcolor=black@0.35:boxborderw=14:x=(w-text_w)/2:y=70")

def text_filter(a, text, size, y, extra=""):
    t = text.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\u2019")
    return (f"drawtext={font_arg(a)}:text='{t}':fontsize={size}:fontcolor=white:borderw=6:bordercolor=black:"
            f"x=(w-text_w)/2:y={y}{extra}")

def enc(a):
    return ["-c:v", "libx264", "-preset", opt(a, "--preset", "veryfast"), "-crf", opt(a, "--crf", "20"),
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart"]

def short(a, src):
    start, end, out = secs(opt(a, "--start")), secs(opt(a, "--end")), opt(a, "--out", "short.mp4")
    if start is None or end is None or end <= start: sys.exit("need --start and --end, end after start")
    info = probe(src)
    cam = opt(a, "--cam")
    if cam:
        x, y, w, h = [int(v) for v in cam.split(",")]
        share = float(opt(a, "--cam-share", "0.35"))
        top_h = int(1920 * share) // 2 * 2; bot_h = 1920 - top_h
        gw = min(info["w"], int(info["h"] * 1080 / bot_h) // 2 * 2)  # widest gameplay slice that fits
        gx = (info["w"] - gw) // 2
        vf = (f"[0:v]split=2[a][b];"
              f"[a]crop={w}:{h}:{x}:{y},scale=1080:{top_h}:force_original_aspect_ratio=increase,crop=1080:{top_h}[cam];"
              f"[b]crop={gw}:{info['h']}:{gx}:0,scale=1080:{bot_h}:force_original_aspect_ratio=increase,crop=1080:{bot_h}[game];"
              f"[cam][game]vstack=inputs=2,setsar=1[v0]")
    elif opt(a, "--layout") == "blur":
        cw = min(info["w"], info["h"] * 4 // 3) // 2 * 2
        vf = (f"[0:v]split=2[a][b];"
              f"[a]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,boxblur=30:3,eq=brightness=-0.15[bg];"
              f"[b]crop={cw}:{info['h']}:(iw-{cw})/2:0,scale=1080:810[fg];"
              f"[bg][fg]overlay=0:555,setsar=1[v0]")
    else:
        vf = "[0:v]crop='min(iw,ih*9/16)':ih,scale=1080:1920,setsar=1[v0]"
    tmp_srt = None; last = "v0"
    if opt(a, "--srt"):
        fd, tmp_srt = tempfile.mkstemp(suffix=".srt"); os.close(fd)
        if retime_srt(opt(a, "--srt"), start, end, tmp_srt):
            vf += f";[v0]{sub_filter(tmp_srt)}[v1]"; last = "v1"
    if opt(a, "--handle"):
        vf += f";[{last}]{handle_filter(a, opt(a, '--handle'))}[vh]"; last = "vh"
    if opt(a, "--hook"):
        lines = opt(a, "--hook").replace("\\n", "|").split("|")
        hk = ",".join(text_filter(a, l, 74, 250 + i * 92, ":enable='lt(t,3.5)'") for i, l in enumerate(lines))
        vf += f";[{last}]{hk}[vk]"; last = "vk"
    cmd = ["ffmpeg", "-y", "-hide_banner", "-ss", str(start), "-to", str(end), "-i", src,
           "-filter_complex", vf, "-map", f"[{last}]"]
    if info["audio"]: cmd += ["-map", "0:a:0"]
    run(cmd + enc(a) + [out])
    if tmp_srt: os.remove(tmp_srt)
    o = probe(out)
    print(json.dumps({"out": out, "width": o["w"], "height": o["h"], "seconds": round(o["dur"], 2)}))

def edl(a, src):
    d = json.load(open(opt(a, "--edl")))
    info = probe(src); dur = info["dur"]
    cuts = sorted((float(c["start"]), float(c["end"])) for c in d["cuts"])
    keep, t = [], 0.0
    for s, e in cuts:
        if s > t + 0.05: keep.append((t, s))
        t = max(t, e)
    if dur > t + 0.05: keep.append((t, dur))
    if not keep: sys.exit("nothing left to keep")
    parts, labels = [], ""
    for i, (s, e) in enumerate(keep):
        parts.append(f"[0:v]trim=start={s:.3f}:end={e:.3f},setpts=PTS-STARTPTS[v{i}]")
        if info["audio"]: parts.append(f"[0:a]atrim=start={s:.3f}:end={e:.3f},asetpts=PTS-STARTPTS[a{i}]")
        labels += f"[v{i}]" + (f"[a{i}]" if info["audio"] else "")
    a_n = 1 if info["audio"] else 0
    parts.append(f"{labels}concat=n={len(keep)}:v=1:a={a_n}[v]" + ("[a]" if a_n else ""))
    fd, script = tempfile.mkstemp(suffix=".txt"); os.close(fd)
    open(script, "w").write(";\n".join(parts))
    out = opt(a, "--out", "edited.mp4")
    cmd = ["ffmpeg", "-y", "-hide_banner", "-i", src, "-filter_complex_script", script, "-map", "[v]"]
    if a_n: cmd += ["-map", "[a]"]
    run(cmd + enc(a) + [out]); os.remove(script)
    o = probe(out)
    print(json.dumps({"out": out, "segments_kept": len(keep), "seconds_in": round(dur, 2), "seconds_out": round(o["dur"], 2)}))

def frame(a, src):
    out = opt(a, "--out", "frame.png")
    run(["ffmpeg", "-y", "-hide_banner", "-ss", str(secs(opt(a, "--at", "1"))), "-i", src, "-frames:v", "1", out])
    i = probe(src); print(json.dumps({"out": out, "source_width": i["w"], "source_height": i["h"]}))

def main():
    a = sys.argv[1:]
    if len(a) < 2 or a[0] not in ("short", "edl", "frame") or not os.path.exists(a[1]): print(__doc__); sys.exit(1)
    {"short": short, "edl": edl, "frame": frame}[a[0]](a, a[1])

if __name__ == "__main__":
    main()
