---
name: yt-skit
description: Original AI comedy-skit series (e.g. "Bingo the Dog") - write episodes, generate them with the Kling API, caption, and prepare posts for every app.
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
