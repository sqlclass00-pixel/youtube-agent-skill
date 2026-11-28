#!/usr/bin/env python3
"""transcribe.py - speech to an .srt file, with faster-whisper.

    python3 transcribe.py vod.mp4                 # writes vod.srt
    python3 transcribe.py vod.mp4 --model small --out vod.srt --lang en

Setup once: pip install faster-whisper   (runs on CPU; a GPU is faster but not needed)
Models: tiny / base / small (default, good balance) / medium / large-v3 (best, slowest).
A 3-hour stream on CPU with "small" can take a while: transcribe once, reuse the .srt.

Cheaper first: if the video is already on YouTube, its auto-captions may exist:
    yt-dlp --write-auto-subs --sub-langs en --sub-format vtt --skip-download URL
"""
import os, sys

def opt(a, name, default=None):
    return a[a.index(name) + 1] if name in a else default

def ts(t):
    ms = int(round(t * 1000))
    return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"

def main():
    a = sys.argv[1:]
    if not a or not os.path.exists(a[0]): print(__doc__); sys.exit(1)
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        sys.exit("missing: pip install faster-whisper")
    out = opt(a, "--out", os.path.splitext(a[0])[0] + ".srt")
    model = WhisperModel(opt(a, "--model", "small"), compute_type=opt(a, "--compute", "int8"))
    segs, info = model.transcribe(a[0], language=opt(a, "--lang"), vad_filter=True)
    n = 0
    with open(out, "w", encoding="utf-8") as f:
        for s in segs:
            if not s.text.strip(): continue
            n += 1
            f.write(f"{n}\n{ts(s.start)} --> {ts(s.end)}\n{s.text.strip()}\n\n")
            if n % 200 == 0: print(f"  {n} lines, at {ts(s.end)}", file=sys.stderr)
    print(f"{out}: {n} lines, language {info.language}")

if __name__ == "__main__":
    main()
