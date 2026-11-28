---
name: yt-cut
description: >-
  Actually cut the video file with ffmpeg - vertical Shorts (center crop or facecam-over-gameplay
  stack), burned-in captions, and applying an edit list. Use for "make the clip", "cut this",
  "make it vertical", "add captions", "apply the edits".
---

# yt-cut

```bash
python3 cut.py frame vod.mp4 --at 60 --out frame.png                       # look at the layout first
python3 cut.py short vod.mp4 --start 1:02:10 --end 1:02:48 --out clip.mp4  # center crop 9:16
python3 cut.py short vod.mp4 --start 3730 --end 3768 --cam 1500,780,420,300 --srt vod.srt --out clip.mp4
python3 cut.py edl vod.mp4 --edl cuts.json --out tight.mp4                 # cuts.json from deadair.py --json
```

## Rules

- **Look before you crop.** Grab a frame and find the facecam box (`--cam x,y,w,h` in source
  pixels). A stacked Short with the cam box wrong is a Short of somebody's wall.
- **Captions come from the full-video .srt** and are re-timed to the clip automatically.
- **Check every output:** grab a frame from the result and look at it. Then hand the file over.
- `--preset veryfast` by default; `--crf 18` and `--preset slow` only when asked for best quality.

## The gate

Nothing here publishes on its own. Every output ends in a block the user can review, and the last line
of every run is the question: **ship it, or change it?**
