---
name: yt-clip
description: >-
  Clip a livestream VOD - GTA RP or any streamer - into ranked Short candidates using audio peaks,
  the transcript and chat, then package, cut and queue them. Use for "clip this stream", "GTA
  clips", "find the best moments", "farm shorts from this VOD", or a VOD link.
---

# yt-clip

A stream clip is a moment that works for someone who never watched the stream.

## 1. Permission and the campaign brief

Clip only creators who allow it: a clipping program, a clip campaign, or their written OK. No
permission, stop.

For a campaign, open `campaigns/<name>.md` (copy `campaigns/TEMPLATE.md` if it does not exist and
fill it from the campaign page). Everything below follows it: allowed source, what they want, what
to avoid, the on-screen handle, the bio link, whether drafts need pre-approval.

## 2. Find moments - three signals

```bash
python3 loudpeaks.py vod.mp4 --srt vod.srt --top 15    # yelling, laughing, crashes
```

- **Loud** - `loudpeaks.py` (needs only ffmpeg). Loud is a signal, not a verdict: ads and music are loud too.
- **Said** - in the transcript: "no way", "bro", screams, arguments, punchlines, chases, heists going wrong.
- **Chat** - bursts of messages and emotes, if a chat log exists (YouTube: `yt-dlp --write-subs --sub-langs live_chat`).

A moment two signals agree on outranks one that only one signal flags.

## 3. Pick

Each clip 15-60s, starting 2-3s before the action and ending ON the reaction, and it must make sense
without the rest of the stream.

**Check every candidate against the brief before showing it.** Mark each one:
- **FITS** - matches a "They want" line (say which one).
- **RISKY** - could read as an "Avoid" item (e.g. an argument that looks like drama bait). Say why.
- **OUT** - breaks the brief (wrong source, forbidden topic). Drop it; do not show it as a pick.

Show the top 5-10 FITS (and any RISKY, labelled) with timecodes, one line each, and why. The user picks.

## 4. Package each

- Title: **name + situation** ("Deen gets arrested mid-heist") - run through `../yt-package/title.py`.
- On-screen text for the first 2 seconds, different words from the title.
- Description: credit the creator with a link to their channel, the game, the server.
- A few tags: game, creator, server.

## 5. Cut, queue, log

`../yt-cut/cut.py` with the facecam stack, captions and `--handle "<on-screen handle>"` from the
brief, then `/yt-post` (which handles pre-approval). Add a row to `campaigns/clip-log.csv` per clip
with status `cut`. Batch a VOD into 5-10
clips and spread them: 1-3 a day per platform beats ten in an hour.

## Automatic mode (Kick)

`auto_clip.py --once` on a 15-minute schedule does steps 2-5 by itself for every channel in
`channels.json`: waits while the channel is live, then downloads a low-quality copy, finds and
transcribes the loud moments, downloads only those sections in 1080p, cuts drafts into
`drafts/<channel>_<date>/` with `review.md`, and logs them as `cut`. It never submits or posts -
the user reviews, submits drafts to the campaign, and posts only what is approved.
Setup: `kick_check.py` + `kick.env` (Kick developer app, client credentials, read-only),
`channels.json` (see `campaigns/channels.example.json`), ffmpeg, yt-dlp, faster-whisper.

## Staying monetizable

YouTube's reused-content policy demonetizes raw re-uploads. Add something: captions, context text,
a tight edit, a clear moment. Credit the creator. Skip clips where copyrighted music is the main
audio. Don't post the same clip across many channels.

## The gate

Nothing here publishes on its own. Every output ends in a block the user can review, and the last line
of every run is the question: **ship it, or change it?**
