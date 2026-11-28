---
name: yt-post
description: >-
  Upload and schedule finished videos and Shorts to YouTube (API script) or YouTube Studio,
  TikTok, Instagram and Facebook (browser), after the user approves each one, and log every post.
  Use for "upload this", "schedule these", "post the clips".
---

# yt-post

## The gate is not optional

Before each upload, show: file, platform, title, description, visibility, publish time. Get a yes
for that item. "Post all 5" counts once the user has seen all 5. Never post anything unseen.

## YouTube - API script (the user's own computer)

```bash
python3 upload_youtube.py clip.mp4 --title "..." --description-file desc.txt --tags "gta,clips" \
    --privacy private --publish-at 2026-12-01T18:00:00-05:00        # dry run: prints, uploads nothing
# ...same command + --yes once the user approves
```

One-time setup is in the script's `--help`: the user's own Google Cloud OAuth client
(`client_secret.json`), YouTube Data API v3 enabled. The token stays on their machine. Never ask
for a password. **Never commit `client_secret.json` or `token.json`.** About 6 uploads a day on
the default quota.

## Everywhere else - the browser

YouTube Studio, TikTok, Instagram, Facebook (Meta Business Suite) in the user's own signed-in
browser. Fill everything in, then stop at the final Publish / Schedule button for the gate.

## The log

One row per post: date, platform, file, title, URL, source creator, permission source. Keep it in a
sheet or CSV the user owns.

## The gate

Nothing here publishes on its own. Every output ends in a block the user can review, and the last line
of every run is the question: **ship it, or change it?**
