#!/usr/bin/env python3
"""auto_clip.py - watch streamers' YouTube stream uploads and turn each new one into draft Shorts.

    py auto_clip.py --once                  # one check of every channel in channels.json (use this on a schedule)
    py auto_clip.py --vod https://www.youtube.com/watch?v=<id> --channel lysium   # clip one stream now
    py auto_clip.py --file stream.mp4 --channel lysium                          # clip a local file (testing)

What one run does, per channel in channels.json:
  1. If the channel has "kick" set, asks Kick's official API (your app key in kick.env, via
     kick_check.py) whether it is live. Live -> wait until the stream ends.
  2. Lists the newest uploads on the streamer's YouTube Live tab ("youtube_channel_id") and picks the
     newest finished stream (longer than "min_minutes") it has not clipped yet.
     Kick recordings are NOT downloaded: Kick blocks scripts from doing that, and we respect it.
  3. Downloads a LOW-QUALITY copy (for audio), finds the loud moments (loudpeaks.py).
  4. Transcribes only those moments (faster-whisper, if installed) and ranks them.
  5. Downloads ONLY the top sections in 1080p (yt-dlp --force-keyframes-at-cuts) and cuts each into a
     vertical Short with captions, the channel handle and the layout from channels.json (cut.py).
  6. Writes drafts\\<channel>_<date>\\review.md and adds rows to clip-log.csv with status "cut".
  7. If channels.json has "youtube": "private" for the channel, uploads each draft to YOUR YouTube as
     PRIVATE (nobody can see it) with upload_youtube.py, status "uploaded-private". Making a video
     public stays a separate step, done only after the campaign approves it.
It never makes anything public, never submits to a campaign, never logs in anywhere. Review the drafts, submit the
ones you like to the campaign, and post only what the campaign approves.

Needs, in this folder: cut.py, loudpeaks.py, channels.json, upload_youtube.py (+ client_secret.json)
and, only for the Kick live check, kick_check.py + kick.env.
Installed: ffmpeg, yt-dlp, faster-whisper (captions):  py -m pip install -U yt-dlp faster-whisper
"""
import csv, datetime as dt, json, os, re, shutil, subprocess, sys, urllib.request

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
PY = sys.executable
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0 Safari/537.36",
      "Accept": "application/json"}
HYPE = re.compile(r"no way|bro+\b|oh my god|what the|let'?s go|holy|crash(ing)? out|run+!?|go go|wait wait|"
                  r"no no|\(laugh|haha|lmao|insane|crazy|yo+o+\b", re.I)

def pid_alive(pid):
    """True if the process that wrote the lock is still running (stale locks are ignored)."""
    if not pid.isdigit(): return False
    if os.name == "nt":
        r = subprocess.run(["tasklist", "/FI", f"PID eq {pid}", "/NH"], capture_output=True, text=True)
        return pid in r.stdout
    try:
        os.kill(int(pid), 0); return True
    except OSError:
        return False

ACTION = re.compile(r"cops?|police|shoot|shot|gun|chase|run(ning)?|crash|rob|bank|heist|jail|"
                    r"cuffs?|arrest|ambush|fight|dead|down him|swat|getaway", re.I)

def log(*m): print(dt.datetime.now().strftime("%H:%M:%S"), *m, flush=True)

def opt(a, name, default=None): return a[a.index(name) + 1] if name in a else default

def load_json(name, default):
    p = os.path.join(HERE, name)
    return json.load(open(p, encoding="utf-8")) if os.path.exists(p) else default

def save_json(name, data):
    json.dump(data, open(os.path.join(HERE, name), "w", encoding="utf-8"), indent=1)

def run(cmd, **kw):
    r = subprocess.run(cmd, capture_output=True, text=True, **kw)  # timeout=... raises TimeoutExpired
    if r.returncode: raise RuntimeError(f"{os.path.basename(cmd[0])} failed: {r.stderr[-800:]}")
    return r.stdout

def ytdlp(): return [PY, "-m", "yt_dlp", "--socket-timeout", "30", "--retries", "5"]

# ---------- Kick ----------
def is_live(slug):
    """Kick official API live check. Any problem -> treat as not live (never blocks the run)."""
    try:
        import kick_check
        tok = kick_check.token(kick_check.env())
        d = kick_check.get("channels", tok, slug=[slug]).get("data", [])
        return bool(d and (d[0].get("stream") or {}).get("is_live"))
    except (Exception, SystemExit) as e:
        log(f"kick live check skipped ({e})")
        return False

def youtube_ready(url):
    """False while YouTube is still processing a just-ended stream (live_status post_live): then
    downloads crawl and seeking into the middle returns broken pieces."""
    try:
        st = run(ytdlp() + ["--skip-download", "--print", "%(live_status)s", url]).strip().splitlines()[-1]
    except Exception as e:
        log(f"could not check {url} ({str(e)[-200:]}) - will try later"); return False
    return st not in ("post_live", "is_live", "is_upcoming")

def youtube_streams(channel_id, n=6):
    """Newest finished streams on the channel's YouTube Live tab, via yt-dlp (no login)."""
    out = run(ytdlp() + ["--flat-playlist", "--playlist-end", str(n), "--print",
                         "%(id)s\t%(duration)s\t%(live_status)s\t%(title)s",
                         f"https://www.youtube.com/channel/{channel_id}/streams"])
    vids = []
    for line in out.splitlines():
        parts = line.split("\t", 3)
        if len(parts) < 4: continue
        vid, dur, status, title = parts
        if status in ("is_live", "is_upcoming", "post_live"): continue  # not finished processing yet
        try: secs = int(float(dur))
        except ValueError: secs = 0
        vids.append({"id": vid, "url": f"https://www.youtube.com/watch?v={vid}", "title": title, "seconds": secs})
    return vids

# ---------- moments ----------
def transcribe_window(model, src, s, e, tmp):
    wav = os.path.join(tmp, f"w_{int(s)}.wav")
    run(["ffmpeg", "-v", "error", "-y", "-ss", str(s), "-to", str(e), "-i", src, "-vn", "-ac", "1", "-ar", "16000", wav])
    # hand the model the samples directly: faster-whisper's own file reader depends on PyAV,
    # whose newer versions break it (open() got an unexpected keyword argument 'metadata_errors')
    import wave, numpy as np
    with wave.open(wav, "rb") as w:
        audio = np.frombuffer(w.readframes(w.getnframes()), np.int16).astype(np.float32) / 32768.0
    segs, _ = model.transcribe(audio, vad_filter=True)
    return [(s + x.start, s + x.end, x.text.strip()) for x in segs if x.text.strip()]

def find_moments(src, top, tmp, cfg=None):
    """Loudest moments -> drop the stream's opening chat part -> transcribe -> rank -> keep moments
    at least "min_gap_minutes" apart so the drafts are not five takes of one scene."""
    cfg = cfg or {}
    skip = float(cfg.get("skip_first_minutes", 0)) * 60
    gap = float(cfg.get("min_gap_minutes", 10)) * 60
    out = run([PY, os.path.join(HERE, "loudpeaks.py"), src, "--top", str(top * 6), "--json",
               "--min", "20", "--max", "55"])
    cands = [c for c in json.loads(out)["clips"] if c["start"] >= skip]
    if skip: log(f"ignoring the first {skip / 60:.0f} min of the stream (chatting / videos before the game)")
    cands = cands[:top * 3]
    try:
        from faster_whisper import WhisperModel
        model = WhisperModel("small", compute_type="int8")
    except Exception:
        model = None
        log("faster-whisper not installed - drafts will have no captions (py -m pip install faster-whisper)")
    for c in cands:
        c["cues"] = transcribe_window(model, src, c["start"], c["end"], tmp) if model else []
        text = " ".join(t for _, _, t in c["cues"])
        c["text"] = text
        c["rank"] = c["score"] + 4 * len(HYPE.findall(text)) + 3 * len(ACTION.findall(text)) \
            + min(len(text.split()), 80) / 20
    cands.sort(key=lambda c: -c["rank"])
    picked = []
    for c in cands:
        if all(abs(c["start"] - p["start"]) >= gap for p in picked): picked.append(c)
        if len(picked) >= top: break
    return picked

def write_srt(cues, start, end, path, offset):
    """Write cues inside [start, end] (stream time) with times shifted by -offset."""
    def f(t):
        ms = int(round(max(0, t) * 1000))
        return f"{ms // 3600000:02}:{ms // 60000 % 60:02}:{ms // 1000 % 60:02},{ms % 1000:03}"
    n = 0
    with open(path, "w", encoding="utf-8") as fh:
        for s, e, t in cues:
            words = t.split()
            chunks = [words[i:i + 3] for i in range(0, len(words), 3)] or [[]]
            for j, ch in enumerate(chunks):
                a = s + (e - s) * j / len(chunks); b = s + (e - s) * (j + 1) / len(chunks)
                a, b = max(a, start), min(b, end)
                if b - a < 0.2 or not ch: continue
                n += 1; fh.write(f"{n}\n{f(a - offset)} --> {f(b - offset)}\n{' '.join(ch)}\n\n")
    return n

def upload_private(cfg, slug, stream_title, out_dir, name, i):
    """Upload one draft as PRIVATE. Never public: publishing happens only after campaign approval."""
    title = (cfg.get("title_template") or "{handle_name} - GTA moment #{n}").format(
        handle_name=slug.capitalize(), n=i, stream=stream_title[:60])[:100]
    desc = cfg.get("description", "")
    dpath = os.path.join(out_dir, "_work", name + ".desc.txt")
    open(dpath, "w", encoding="utf-8").write(desc)
    try:
        out = run([PY, os.path.join(HERE, "upload_youtube.py"), os.path.join(out_dir, name + ".mp4"),
                   "--title", title, "--description-file", dpath, "--tags", ",".join(cfg.get("tags", [])),
                   "--privacy", "private", "--yes"])
        url = json.loads(out.strip().splitlines()[-1]).get("url", "")
        log(f"uploaded {name} as PRIVATE: {url}")
        return url
    except Exception as e:
        log(f"upload of {name} failed (draft kept): {e}")
        return ""

def pcm(path, start=None, length=None, rate=8000):
    import numpy as np
    cmd = ["ffmpeg", "-v", "error"] + (["-ss", str(start)] if start is not None else []) + ["-i", path]
    cmd += (["-t", str(length)] if length else []) + ["-vn", "-ac", "1", "-ar", str(rate), "-f", "s16le", "-"]
    raw = subprocess.run(cmd, capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.int16).astype(np.float32)

def align_section(section, full_audio, s, rate=8000):
    """Stream time at which the downloaded section starts, found by matching its sound against the
    full stream audio around s. Returns None if no clear match."""
    import numpy as np
    look = 40.0                                     # search from 40 s before s to 5 s after
    ref = pcm(full_audio, max(0, s - look), look + 25, rate)
    probe = pcm(section, 0, 15, rate)
    if len(probe) < rate * 3 or len(ref) < len(probe): return None
    probe = probe - probe.mean(); ref = ref - ref.mean()
    n = 1 << int(np.ceil(np.log2(len(ref) + len(probe))))
    corr = np.fft.irfft(np.fft.rfft(ref, n) * np.conj(np.fft.rfft(probe, n)), n)[:len(ref) - len(probe) + 1]
    win = np.convolve(ref * ref, np.ones(len(probe)), "valid")[:len(corr)]
    score = corr / (np.sqrt(win * float((probe * probe).sum())) + 1e-9)
    k = int(score.argmax())
    if score[k] < 0.5: return None
    return max(0, s - look) + k / rate

def download_sections(url, moments, tmp, cfg):
    """Download only the chosen moments, several at once. A section that fails or takes longer than
    "section_timeout_min" (default 25) is skipped, so one stuck download never blocks the run."""
    from concurrent.futures import ThreadPoolExecutor
    height = int(cfg.get("section_height", 720))
    limit = int(cfg.get("section_timeout_min", 25)) * 60
    def one(i, m):
        s, e = m["start"], m["end"]
        try:
            # no --force-keyframes-at-cuts: with YouTube it produced empty files. The section then starts
            # a few seconds early (at a keyframe); align_section() finds exactly where.
            out = run(ytdlp() + ["--download-sections", f"*{s}-{e + 3}",
                                 "-f", f"bv*[height<={height}]+ba/b[height<={height}]/b",
                                 "--merge-output-format", "mp4", "--print", "after_move:filepath",
                                 "-o", os.path.join(tmp, f"sec{i}.%(ext)s"), url], timeout=limit)
            # the file yt-dlp says it finished - never a leftover or half-written piece
            f = [l.strip() for l in out.splitlines() if l.strip()][-1]
            if not os.path.exists(f): raise RuntimeError(f"yt-dlp reported {f} but it is not there")
            dur = float(run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                             "-of", "csv=p=0", f]).strip() or 0)
            if dur < (e - s) * 0.8: raise RuntimeError(f"section is incomplete ({dur:.0f}s of {e - s:.0f}s)")
            if os.path.getsize(f) < 100_000: raise RuntimeError(f"section file is empty ({os.path.getsize(f)} bytes)")
            log(f"section {i}/{len(moments)} downloaded ({hms(s)}-{hms(e)})")
            return i, f
        except subprocess.TimeoutExpired:
            log(f"section {i} took longer than {limit // 60} min - skipped")
        except Exception as ex:
            log(f"section {i} failed - skipped: {str(ex)[-300:]}")
        return i, None
    log(f"downloading {len(moments)} sections in {height}p, {int(cfg.get('parallel', 3))} at a time...")
    with ThreadPoolExecutor(max_workers=int(cfg.get("parallel", 3))) as ex:
        return dict(ex.map(lambda im: one(*im), enumerate(moments, 1)))

def hms(t): return f"{int(t // 3600)}:{int(t % 3600 // 60):02}:{int(t % 60):02}"

# ---------- one stream ----------
def clip_stream(slug, cfg, url=None, local=None, title=""):
    stamp = dt.datetime.now().strftime("%Y-%m-%d_%H%M")
    out_dir = os.path.join(HERE, "drafts", f"{slug}_{stamp}"); tmp = os.path.join(out_dir, "_work")
    os.makedirs(tmp, exist_ok=True)
    top = int(cfg.get("top", 5))
    if local:
        low = local
    else:
        log("getting the audio for listening:", url)
        # audio is kept in cache\ so a retry of the same stream does not download it again
        cache = os.path.join(HERE, "cache"); os.makedirs(cache, exist_ok=True)
        key = re.sub(r"[^A-Za-z0-9_-]", "_", (re.search(r"[?&]v=([\w-]+)", url) or re.search(r"([\w-]+)/?$", url)).group(1))
        have = [f for f in os.listdir(cache) if f.startswith(key + ".") and not f.endswith((".part", ".ytdl"))]
        if have:
            low = os.path.join(cache, have[0]); log("using the audio already downloaded:", have[0])
        else:
            run(ytdlp() + ["-f", "ba[abr<=80]/ba/worst", "-o", os.path.join(cache, key + ".%(ext)s"), url])
            low = next(os.path.join(cache, f) for f in os.listdir(cache)
                       if f.startswith(key + ".") and not f.endswith((".part", ".ytdl")))
    log("finding moments...")
    moments = find_moments(low, top, tmp, cfg)
    rows, lines = [], [f"# Drafts: {slug} - {title or url or local}\n",
                       f"Source: {url or local}\n", "Review each clip. Submit the good ones to the campaign; "
                       "post only after approval.\n"]
    sections = {} if local else download_sections(url, moments, tmp, cfg)
    for i, m in enumerate(moments, 1):
        s, e = m["start"], m["end"]
        name = f"{slug}_{i:02d}_{hms(s).replace(':', '-')}"
        if local:
            sect = local; ss, ee = s, e
        else:
            sect = sections.get(i)
            if not sect:
                log(f"skipping moment {i}: its section did not download"); continue
            t0 = align_section(sect, low, s)
            if t0 is None:
                log(f"skipping moment {i}: could not line the section up with the stream"); continue
            ss, ee = s - t0, e - t0
        srt = os.path.join(tmp, f"{name}.srt")
        # local file: captions in stream time (cut.py re-times from --start);
        # downloaded section: the file starts at stream time t0, so shift captions by t0
        has_caps = write_srt(m["cues"], s, e, srt, 0 if local else t0) > 0
        cmd = [PY, os.path.join(HERE, "cut.py"), "short", sect, "--start", str(ss), "--end", str(ee),
               "--out", os.path.join(out_dir, name + ".mp4")]
        if cfg.get("cam"): cmd += ["--cam", cfg["cam"]]
        else: cmd += ["--layout", cfg.get("layout", "blur")]
        if cfg.get("handle"): cmd += ["--handle", cfg["handle"]]
        if has_caps: cmd += ["--srt", srt]
        log(f"cutting {name}")
        run(cmd)
        yt = ""
        if cfg.get("youtube") == "private":
            yt = upload_private(cfg, slug, title, out_dir, name, i)
        lines.append(f"\n## {i}. {name}.mp4  ({hms(s)} -> {hms(e)}, {e - s:.0f}s, rank {m['rank']:.1f})\n"
                     f"> {m['text'][:400] or '(no transcript)'}\n" + (f"YouTube (private): {yt}\n" if yt else ""))
        rows.append([dt.date.today().isoformat(), cfg.get("campaign", slug), name + ".mp4", url or local,
                     hms(s), hms(e), "", "uploaded-private" if yt else "cut", "", "",
                     "youtube" if yt else "", yt, "", ""])
    open(os.path.join(out_dir, "review.md"), "w", encoding="utf-8").write("".join(lines))
    logp = os.path.join(HERE, "clip-log.csv"); new = not os.path.exists(logp)
    with open(logp, "a", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh)
        if new: w.writerow(["date", "campaign", "clip_file", "source_url", "source_start", "source_end", "title",
                            "status", "draft_submitted", "approved", "platform", "post_url", "views", "paid"])
        w.writerows(rows)
    if "--keep-work" not in sys.argv: shutil.rmtree(tmp, ignore_errors=True)
    log(f"done: {len(moments)} drafts in {out_dir}")
    return out_dir

# ---------- main ----------
def main():
    a = sys.argv[1:]
    channels = load_json("channels.json", {})
    if not channels: sys.exit("channels.json missing or empty - see the example in the README")
    state = load_json("state.json", {})
    if opt(a, "--vod") or opt(a, "--file"):
        slug = opt(a, "--channel") or next(iter(channels))
        if opt(a, "--vod") and "youtube" in opt(a, "--vod") and not youtube_ready(opt(a, "--vod")):
            log("YouTube is still processing this stream - try again in a few hours"); return
        clip_stream(slug, channels.get(slug, {}), url=opt(a, "--vod"), local=opt(a, "--file")); return
    if "--once" not in a: print(__doc__); return
    lock = os.path.join(HERE, "watcher.lock")
    if os.path.exists(lock) and dt.datetime.now().timestamp() - os.path.getmtime(lock) < 6 * 3600 \
            and pid_alive(open(lock).read().strip()):
        log("another run is still working - skipping this one"); return
    open(lock, "w").write(str(os.getpid()))
    try:
        check_channels(channels, state)
    finally:
        try: os.remove(lock)
        except OSError: pass

def check_channels(channels, state):
    for slug, cfg in channels.items():
        st = state.setdefault(slug, {"done": []})
        try:
            if cfg.get("kick") and is_live(cfg["kick"]):
                log(f"{slug}: live on Kick - waiting for the stream to end"); continue
            if not cfg.get("youtube_channel_id"):
                log(f"{slug}: no youtube_channel_id in channels.json - skipped"); continue
            vods = youtube_streams(cfg["youtube_channel_id"])
            if not st.get("initialized"):
                # first run: only the newest stream counts as new, older ones are marked done
                st["done"] = [v["id"] for v in vods[1:]]; st["initialized"] = True
            min_s = int(cfg.get("min_minutes", 30)) * 60
            words = [w.lower() for w in cfg.get("title_must_include", [])]
            new = [v for v in vods if v["id"] not in st["done"] and v["seconds"] >= min_s
                   and (not words or any(w in v["title"].lower() for w in words))]
            if not new: log(f"{slug}: nothing new"); continue
            v = new[0]
            if not youtube_ready(v["url"]):
                log(f"{slug}: '{v['title'][:50]}' is still being processed by YouTube - will try again later")
                continue
            log(f"{slug}: new stream '{v['title'][:60]}' ({v['seconds'] // 60} min)")
            clip_stream(slug, cfg, url=v["url"], title=v["title"])
            st["done"].append(v["id"])
        except Exception as e:
            log(f"{slug}: ERROR {e}")
        finally:
            save_json("state.json", state)

if __name__ == "__main__":
    main()
