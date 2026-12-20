---
name: yt-skit
description: Original AI comedy-skit series (e.g. "Chief the Dog") - write episodes, generate them with the Kling API, caption, and prepare posts for every app.
---

# yt-skit

Makes a recurring AI skit series from short episode scripts. 100% original content, so there is no
creator permission or campaign approval to wait for.

## Files
- `series.json` - characters (word-for-word every time, so they stay consistent), setting, model, price per second, **monthly spend cap**, hashtags.
- `episodes/epNNN.json` - one episode: hook text, 3-5 shots (seconds, action, speaker, line), post title and caption.
- `make_episode.py` - episode -> one multi-shot Kling 4.0 video with native dialogue audio -> captions, hook, "Ep. N" label -> `out/epNNN/final.mp4` + `post.md`.
- `ledger.csv` - every paid generation (never exceeds the cap). `kling.env` holds `KLING_API_KEY` and is never committed.

## Run (from the folder with series.json)
```
py -3.12 make_episode.py --next --dry-run    # free test with a placeholder video
py -3.12 make_episode.py --next              # shows the cost, spends nothing
py -3.12 make_episode.py --next --yes        # generates for real
py -3.12 make_episode.py --spent             # month's spend vs cap
```

## Writing episodes
- 12-15 seconds, 3-4 shots, one joke, punchline in the last shot.
- Hook text = the situation in under 6 words. Title: situation + emoji + "| Bingo Ep. N".
- Every episode must be a genuinely new joke (repetitive mass-produced AI content gets demonetized).
- Every post is labeled as AI / altered content on each app.
- From Ep. 11 on, write every line by `PIDGIN.md` (real Naija Pidgin, each character's voice) and give each shot a `"delivery"`. `voice_v2` in series.json adds real Nigerian voices automatically from Ep. 11. Ep. 1-10 stay as written.

## Posting (Zernio)
- `post_episode.py --accounts` saves the ids of the apps connected in Zernio.
- `post_episode.py out\bingo001` shows what would post; add `--yes` to upload and schedule (default: next `post_time`, US Eastern; `--at "YYYY-MM-DD HH:MM"` or `--now`).
- Key in `zernio.env` (`ZERNIO_API_KEY=`), never committed. Every post is logged in `posted.csv`.
- Only post a batch after the user says yes to it.

## Cold open (free)
- `series.json` -> `cold_open` puts the first ~2 s of the punchline shot at the very start, then plays the whole skit. Episode can set `"cold_open": false` or `"cold_open_shot": n`.
- Every generated video keeps the exact script it was made from in `out/<id>/episode.json`; re-edits and posts use that.
- `make_episode.py --reedit` re-edits every made episode with the current settings, no Kling spend.
- `post_episode.py out\<id> --replace --yes` cancels the episode's earlier scheduled post and schedules the new edit at the same time.

## New or wiped PC
One PowerShell line rebuilds everything in `C:\Clipping\skits` (Python 3.12, ffmpeg, scripts, episodes,
keys in `C:\Clipping`, this month's spend, Zernio account ids, a free test video). It spends nothing:
```
powershell -ExecutionPolicy Bypass -c "irm https://raw.githubusercontent.com/sqlclass00-pixel/youtube-agent-skill/claude/trusting-faraday-8sdhin/skills/yt-skit/setup_windows.ps1 | iex"
```
