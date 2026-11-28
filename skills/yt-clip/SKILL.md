---
name: yt-clip
description: >-
  Clip a livestream VOD - GTA RP or any streamer - into ranked Short candidates using audio peaks,
  the transcript and chat, then package, cut and queue them. Use for "clip this stream", "GTA
  clips", "find the best moments", "farm shorts from this VOD", or a VOD link.
---

# yt-clip

A stream clip is a moment that works for someone who never watched the stream.

## 1. Permission

Clip only creators who allow it: a clipping program, a clip campaign, or their written OK. Record
which one in the clip log. No permission, stop.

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
without the rest of the stream. Show the top 5-10 with timecodes, one line each, and why. The user picks.

## 4. Package each

- Title: **name + situation** ("Deen gets arrested mid-heist") - run through `../yt-package/title.py`.
- On-screen text for the first 2 seconds, different words from the title.
- Description: credit the creator with a link to their channel, the game, the server.
- A few tags: game, creator, server.

## 5. Cut, queue, log

`../yt-cut/cut.py` with the facecam stack and captions, then `/yt-post`. Batch a VOD into 5-10
clips and spread them: 1-3 a day per platform beats ten in an hour.

## Staying monetizable

YouTube's reused-content policy demonetizes raw re-uploads. Add something: captions, context text,
a tight edit, a clear moment. Credit the creator. Skip clips where copyrighted music is the main
audio. Don't post the same clip across many channels.

## The gate

Nothing here publishes on its own. Every output ends in a block the user can review, and the last line
of every run is the question: **ship it, or change it?**
