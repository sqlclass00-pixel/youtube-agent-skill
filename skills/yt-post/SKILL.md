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

## Campaign clips: approval first

If `campaigns/<name>.md` says **Pre-approval: yes**, nothing gets posted until the campaign approves it:

1. **Check the draft against the brief:** on-screen handle present for the whole clip, description
   uses the brief's template, bio link set on the posting account, moment matches "They want" and
   nothing in "Avoid".
2. **Submit the draft** on the campaign page (the user does this, or Claude fills the form in the
   user's browser and stops at Submit for the user's yes). Log status `submitted`.
3. **Wait.** Status stays `submitted` until the campaign approves. Rejected: log `rejected` with the
   reason, fix or drop - never post a rejected clip.
4. **Approved:** log `approved`, then post (the gate below still applies).
5. **Submit the live post URL** back to the campaign so views are counted. Log `posted`.

Statuses in `campaigns/clip-log.csv`: cut -> submitted -> approved | rejected -> posted -> paid.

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

`campaigns/clip-log.csv` - one row per clip: date, campaign, file, source and timecodes, title,
status, draft submitted, approved, platform, post URL, views, paid. Update the status at each step.

## The gate

Nothing here publishes on its own. Every output ends in a block the user can review, and the last line
of every run is the question: **ship it, or change it?**
