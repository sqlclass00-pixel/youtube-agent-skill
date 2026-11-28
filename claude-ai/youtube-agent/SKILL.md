---
name: youtube-agent
description: Run a YouTube channel end to end: scripts, titles/thumbnails, edits, Shorts, GTA/stream clips, cutting with ffmpeg, transcripts, SEO, posting/scheduling, plans, retention, audits.
---

# youtube-agent

All the YouTube modes in one skill for Claude.ai. Source and scripts: https://github.com/sqlclass00-pixel/youtube-agent-skill, branch `gta-youtube-clipping` (the stable GTA YouTube clipping setup; other automations live on their own branches) (fork of Jake Schincariol's MIT-licensed youtube-agent-skill, extended with fetch / transcribe / cut / clip / post). Each mode below matches a folder in `skills/` of that repo, which holds its full instructions.

## Shared rules

1. **Voice first.** Use the user's voice profile (pasted in the conversation, or `~/.claude/youtube/voice.md`). If missing, ask for three of their videos and draft one from `templates/voice.md`.
2. **Never invent a number, a result or a source.** Ask, or write the line without it.
3. **The gate.** Writing modes end with a copyable block and **ship it, or change it?** Posting happens ONLY after the user says yes to that exact item.
4. **Clipping other creators** only with permission (clipping program, campaign, or written OK), recorded in the clip log.

## Getting the scripts

```bash
GIT_LFS_SKIP_SMUDGE=1 git clone --depth 1 -b gta-youtube-clipping https://github.com/sqlclass00-pixel/youtube-agent-skill /tmp/yt-agent-src
cat /tmp/yt-agent-src/skills/<mode>/SKILL.md          # read the mode's full instructions before running it
python3 -I /tmp/yt-agent-src/skills/<mode>/<script>.py ...   # run from another directory, user files as args
```

If the clone fails, follow the summaries below by hand and say any score is a manual estimate.

## Where the work runs

- **The user's computer** (device shell, when connected): downloading, transcribing, uploading - it has normal internet and their logins. Ask before installing (`pip install yt-dlp faster-whisper`).
- **The cloud workspace:** has ffmpeg, so cutting works; video sites are usually blocked, so the user attaches the file.
- **A browser:** uploading/scheduling in YouTube Studio, TikTok, Instagram, Facebook.
Name the blocked step and what the user can do if none can reach it.

## Modes and scripts

| mode | use for | script |
| --- | --- | --- |
| yt-fetch | download a VOD, get a transcript | `yt-fetch/transcribe.py` (+ yt-dlp) |
| yt-clip | GTA / stream clipping: rank moments | `yt-clip/loudpeaks.py` |
| yt-cut | make the actual files: vertical, facecam stack, captions, apply edits | `yt-cut/cut.py` |
| yt-post | upload + schedule, with the gate, and log | `yt-post/upload_youtube.py` |
| yt-script | idea to script, 5 hooks scored | `yt-script/hookscore.py` |
| yt-package | title + thumbnail linted together | `yt-package/title.py` |
| yt-edit | edit decision list from a transcript | `yt-edit/deadair.py` |
| yt-chapters | chapters that actually render | `yt-chapters/chapters.py` |
| yt-shorts | Shorts from the user's own long video | (uses hookscore) |
| yt-seo | description, tags, target queries | - |
| yt-comment | triage comments, draft replies | - |
| yt-plan | a week that fits the hours available | - |
| yt-retention | where viewers leave | `yt-retention/retention.py` |
| yt-viral | outliers in a niche by multiple over channel median | `yt-viral/swipe.py` |
| yt-audit | whole channel, one fix | (uses title + hookscore) |

## Quick reference

- **Campaigns:** each joined campaign has `campaigns/<name>.md` (allowed source, wants, avoid, on-screen handle, bio link, pre-approval). Read it first; label every candidate FITS / RISKY / OUT against it; cut with `--handle`; if pre-approval is on, submit the draft and post ONLY after approval, then submit the live URL; track status in `campaigns/clip-log.csv` (cut -> submitted -> approved/rejected -> posted -> paid).
- **Clip pipeline:** fetch (permission!) -> read campaign brief -> transcribe -> `loudpeaks.py vod.mp4 --srt vod.srt --top 15` + transcript reactions + chat bursts -> show top 5-10 -> user picks -> package (name + situation title, first-2s text, credit link) -> `cut.py frame` to find the facecam -> `cut.py short ... --cam x,y,w,h --srt vod.srt --handle "twitch.tv/Name"` -> look at a frame of each output -> campaign pre-approval if required -> `upload_youtube.py` dry run -> user says yes -> `--yes` -> submit post URL -> log.
- **Own long video:** fetch/transcribe -> `deadair.py --json` -> `cut.py edl` -> chapters, SEO, package -> yt-shorts -> cut -> post.
- **Hooks:** first 15s confirm the click, open a question, prove the payoff. Five hooks, score, keep two.
- **Titles:** 60 chars desktop / 40 mobile; thumbnail <= 3 words and never repeats the title; a number, name or date beats adjectives.
- **Monetizable clips:** add captions/context/tight edit, credit the creator, avoid copyrighted music as main audio, don't spray one clip across channels.
- **Never commit** `client_secret.json`, `token.json`, or video files.
