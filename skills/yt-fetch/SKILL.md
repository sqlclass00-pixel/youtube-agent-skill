---
name: yt-fetch
description: >-
  Get a video or stream VOD and its transcript - download from a link (YouTube, Twitch, Kick) and
  turn speech into an .srt. Use for "grab this VOD", "download this stream", "transcribe this",
  or as the first step before /yt-edit, /yt-chapters, /yt-shorts or /yt-clip.
---

# yt-fetch

Every other skill needs a file and a transcript. This gets both.

## The video

```bash
yt-dlp -f "bv*[height<=1080]+ba/b" -o "%(uploader)s - %(title)s.%(ext)s" URL
```

No yt-dlp? `pip install yt-dlp` - ask before installing anything. Or the user attaches the file.

**Someone else's stream:** only download it if the creator allows clipping - a clipping program, a
clip campaign, or their written OK. Ask which one and write it in the clip log. No permission, no
download; say so plainly.

## The transcript

Cheapest first:

1. Existing captions: `yt-dlp --write-auto-subs --sub-langs en --sub-format vtt --skip-download URL`
2. `python3 transcribe.py vod.mp4` - faster-whisper, writes `vod.srt` (`--model small` default).
3. `whisper vod.mp4 --model small --output_format srt`

If none of these can run, ask for a transcript. Never guess timings.

## The gate

Nothing here publishes on its own. Every output ends in a block the user can review, and the last line
of every run is the question: **ship it, or change it?**
