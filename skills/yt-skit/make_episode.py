#!/usr/bin/env python3
"""Make one episode of an AI comedy-skit series, end to end (Kling 4.0 by default; model is set in series.json).

  episode JSON  ->  one Kling video (multi-shot, native audio)  ->  captions + hook + series label
                ->  out/epNNN/final.mp4  +  post.md (title, captions, hashtags for every app)

Usage (run from the folder that holds series.json, e.g. C:\\Clipping\\skits):
  py -3.12 make_episode.py --next              make the next episode that has no video yet
  py -3.12 make_episode.py episodes/ep001.json make that episode
  add --dry-run  to test everything with a free placeholder video (no API call, no cost)
  add --yes      to really spend credits (without it, it only prints what it would do and the cost)
  py -3.12 make_episode.py --spent             show this month's spend against the cap
  py -3.12 make_episode.py --reedit            re-edit every made episode with the current editing settings ($0)

Needs: ffmpeg on PATH. The API key goes in kling.env (KLING_API_KEY=...) next to series.json
or one folder up (C:\\Clipping\\kling.env). Never commit kling.env.
Only the standard library is used, so there is nothing to pip install.
"""
import csv, datetime, glob, json, os, re, shutil, subprocess, sys, tempfile, time, urllib.request, urllib.error

HERE = os.getcwd()

def die(msg):
    print("error:", msg); sys.exit(1)

def load_json(p):
    with open(p, encoding="utf-8") as f: return json.load(f)

def load_key():
    for p in ("kling.env", "kling.env.txt", os.path.join("..", "kling.env"), os.path.join("..", "kling.env.txt"),
              os.path.join("..", "kick.env")):
        if os.path.exists(p):
            for line in open(p, encoding="utf-8-sig"):
                k, _, v = line.strip().partition("=")
                if k.strip() == "KLING_API_KEY" and v.strip(): return v.strip().strip('"')
    return os.environ.get("KLING_API_KEY")

# ---------- budget ----------
LEDGER = "ledger.csv"

def month_spent():
    if not os.path.exists(LEDGER): return 0.0
    m = datetime.date.today().strftime("%Y-%m")
    with open(LEDGER, newline="", encoding="utf-8") as f:
        return sum(float(r["usd"]) for r in csv.DictReader(f) if r["date"].startswith(m))

def log_spend(ep, task, usd, note):
    new = not os.path.exists(LEDGER)
    with open(LEDGER, "a", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        if new: w.writerow(["date", "episode", "task_id", "usd", "note"])
        w.writerow([datetime.datetime.now().isoformat(timespec="seconds"), ep, task, f"{usd:.3f}", note])

# ---------- prompt ----------
def build_prompt(series, ep):
    c = series["characters"]
    lines = [series["style"], "Setting: " + ep.get("setting", series["setting"]) + "."]
    text = " ".join(s["action"] + " " + s.get("speaker", "") for s in ep["shots"])
    cast = ep.get("cast") or [n for n in c if n in text]
    v2 = series.get("voice_v2") or {}
    v2 = v2 if ep.get("number", 0) >= v2.get("from_episode", 10**9) else {}   # Ep. 1-10 keep their exact prompt
    for name in cast:
        if name in v2.get("voices", {}):   # the new voice replaces the old "talks in ..." part
            look = re.sub(r"(;|,|\s+and)?\s*talks [^;]*", "", c[name]).strip("; ")
            lines.append(f"{name}: {look}"); lines.append(f"{name}'s voice: {v2['voices'][name]}")
        else: lines.append(f"{name}: {c[name]}")
    lines.append("Multi-shot scene. Characters speak their lines out loud with matching lip movement, natural room sound, no background music, no on-screen text.")
    if v2.get("direction"): lines.append(v2["direction"])
    for i, s in enumerate(ep["shots"], 1):
        say = ""
        if s.get("line"):
            how = f', {s["delivery"]}' if v2 and s.get("delivery") else ""
            say = f' {s["speaker"]} says{how}: "{s["line"]}"'
        lines.append(f"shot {i}, {s['seconds']}, {s['action']}.{say};")
    lines.append(series.get("negative", ""))
    return "\n".join(l for l in lines if l)

# ---------- Kling ----------
def api(method, url, key, body=None):
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"Authorization": "Bearer " + key, "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=60) as r: return json.load(r)
    except urllib.error.HTTPError as e:
        die(f"Kling said {e.code}: {e.read().decode(errors='replace')[:400]}")

def kling_generate(series, ep, prompt, key, dest):
    k = series["kling"]
    total = sum(s["seconds"] for s in ep["shots"])
    body = {"prompt": prompt,
            "settings": {"resolution": k.get("resolution", "720p"), "aspect_ratio": "9:16", "duration": total},
            "options": {"external_task_id": f"{ep['id']}-{int(time.time())}", "watermark_info": {"enabled": False}}}
    r = api("POST", k["base_url"] + k["path"], key, body)
    if r.get("code") not in (0, None): die(f"Kling refused the task: {r}")
    task = r["data"]["id"]
    print(f"  task {task} submitted, waiting for the video (usually 1-5 minutes)...")
    for _ in range(120):
        time.sleep(15)
        q = api("GET", k["base_url"] + "/tasks?task_ids=" + task, key)
        items = q.get("data") or []
        if isinstance(items, dict): items = items.get("result") or [items]
        t = items[0] if items else {}
        st = t.get("status")
        if st == "succeeded":
            url = next(o["url"] for o in t["outputs"] if o.get("type") == "video")
            urllib.request.urlretrieve(url, dest)
            # Kling's billing amounts are resource units, not dollars, so log the dollar estimate
            return task, total * k["usd_per_second"]
        if st == "failed": die(f"Kling task failed: {t.get('message')}")
        print("  ...", st)
    die("gave up after 30 minutes; the task may still finish - check the Kling console")

def placeholder(ep, dest):
    total = sum(s["seconds"] for s in ep["shots"])
    subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", f"testsrc2=s=720x1280:r=30:d={total}",
                    "-f", "lavfi", "-i", f"sine=f=330:d={total}", "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p",
                    "-c:a", "aac", dest], check=True)

# ---------- editing ----------
def font_file():
    for c in ("C:/Windows/Fonts/arialbd.ttf", "/System/Library/Fonts/Supplemental/Arial Bold.ttf",
              "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"):
        if os.path.exists(c): return c

def esc_text(t):
    t = re.sub(r"[^\x20-\x7E\u00C0-\u024F\u2019]", "", t).strip()   # fonts here have no emoji
    return t.replace("\\", "\\\\").replace(":", "\\:").replace("'", "\u2019").replace("%", "\\%")

def cold_open(series, ep):
    """(start, seconds, shot) of the punchline teaser that opens the video, or None."""
    co = series.get("cold_open", {})
    if not co.get("enabled") or ep.get("cold_open") is False: return None
    spoken = [i for i, s in enumerate(ep["shots"]) if s.get("line")]
    if not spoken: return None
    i = ep.get("cold_open_shot", spoken[-1])
    start = sum(s["seconds"] for s in ep["shots"][:i]) + co.get("offset", 0.2)
    secs = min(co.get("seconds", 2.0), ep["shots"][i]["seconds"] - co.get("offset", 0.2))
    return start, secs, ep["shots"][i]

def write_srt(ep, path, shift=0.0, teaser=None):
    def ts(x):
        ms = int(round(x * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
        return f"{h:02}:{m:02}:{s:02},{ms:03}"
    t, n = shift, 0
    with open(path, "w", encoding="utf-8") as f:
        if teaser:
            n += 1
            f.write(f"{n}\n{ts(0.1)} --> {ts(shift - 0.05)}\n{teaser['speaker']}: {teaser['line']}\n\n")
        for s in ep["shots"]:
            if s.get("line"):
                n += 1
                f.write(f"{n}\n{ts(t + 0.3)} --> {ts(t + s['seconds'] - 0.1)}\n{s['speaker']}: {s['line']}\n\n")
            t += s["seconds"]

def finish(series, ep, raw, out):
    """Cold open (punchline teaser first), then the whole skit; 1080x1920, captions, hook text, series label."""
    work = tempfile.mkdtemp(prefix="skit_")
    try:
        shutil.copy(raw, os.path.join(work, "raw.mp4"))
        co = cold_open(series, ep)
        shift = co[1] if co else 0.0
        write_srt(ep, os.path.join(work, "subs.srt"), shift, co[2] if co else None)
        ff = font_file()
        fnt = ("fontfile='" + ff.replace(":", "\\:") + "'") if ff else "font=Sans"
        label = esc_text(f"{series['name']}  -  Ep. {ep['number']}")
        hook = esc_text(ep.get("hook", ""))
        look = ("scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,setsar=1,fps=30,"
                "subtitles=subs.srt:force_style='FontName=Arial,Fontsize=10,Bold=1,PrimaryColour=&H0000FFFF,"
                "OutlineColour=&H00000000,BorderStyle=1,Outline=3,Shadow=0,Alignment=2,MarginV=70',"
                f"drawtext={fnt}:text='{label}':fontsize=40:fontcolor=white:borderw=3:bordercolor=black:x=(w-text_w)/2:y=90")
        if hook:
            hsize = min(62, int(960 / (0.6 * max(len(hook), 1))))
            look += (f",drawtext={fnt}:text='{hook}':fontsize={hsize}:fontcolor=white:borderw=5:bordercolor=black:"
                     f"box=1:boxcolor=black@0.45:boxborderw=18:x=(w-text_w)/2:y=300:enable='lt(t,{max(shift, 3):.2f})'")
        if co:
            s, d = co[0], co[1]
            fc = (f"[0:v]split[v1][v2];[0:a]asplit[a1][a2];"
                  f"[v1]trim=start={s:.2f}:duration={d:.2f},setpts=PTS-STARTPTS[cv];"
                  f"[a1]atrim=start={s:.2f}:duration={d:.2f},asetpts=PTS-STARTPTS[ca];"
                  f"[v2]setpts=PTS-STARTPTS[mv];[a2]asetpts=PTS-STARTPTS[ma];"
                  f"[cv][ca][mv][ma]concat=n=2:v=1:a=1[cat][aout];[cat]{look}[vout]")
            filt = ["-filter_complex", fc, "-map", "[vout]", "-map", "[aout]"]
        else:
            filt = ["-vf", look]
        subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", "raw.mp4", *filt,
                        "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p",
                        "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart", "final.mp4"], cwd=work, check=True)
        shutil.copy(os.path.join(work, "final.mp4"), out)
    finally:
        shutil.rmtree(work, ignore_errors=True)

def post_text(series, ep):
    tags = " ".join(series["hashtags"] + ep.get("hashtags", []))
    p = ep["post"]
    return (f"# {series['name']} - Ep. {ep['number']}: {ep['title']}\n\n"
            f"Video: final.mp4\n\n"
            f"## YouTube Shorts\nTitle: {p['youtube_title']}\nDescription:\n{p['caption']}\n\n{series['footer']}\n{tags}\n"
            f"Tick: Altered or synthetic content = Yes\n\n"
            f"## TikTok\n{p['caption']} {tags}\nTick: AI-generated content label\n\n"
            f"## Instagram Reels / Facebook Reels\n{p['caption']}\n\n{series['footer']}\n{tags}\n"
            f"Turn on: AI info label\n\n"
            f"Best time to post (US Eastern): {series.get('post_time', '7:00 PM')}\n")

# ---------- main ----------
def next_episode():
    for p in sorted(glob.glob("episodes/ep*.json")):
        e = load_json(p)
        if not os.path.exists(os.path.join("out", e["id"], "final.mp4")): return p
    die("every episode in episodes/ already has a video - write more scripts first")

def main():
    a = sys.argv[1:]
    if not os.path.exists("series.json"): die("run this from the folder that holds series.json")
    series = load_json("series.json")
    if "--spent" in a:
        print(f"spent this month: ${month_spent():.2f} of ${series['budget']['monthly_usd_cap']:.2f}"); return
    if "--reedit" in a:
        done = 0
        for d in sorted(glob.glob(os.path.join("out", "*"))):
            raw, snap = os.path.join(d, "raw.mp4"), os.path.join(d, "episode.json")
            if os.path.exists(raw) and os.path.exists(snap):
                e = load_json(snap)
                finish(series, e, raw, os.path.join(d, "final.mp4"))
                with open(os.path.join(d, "post.md"), "w", encoding="utf-8") as f: f.write(post_text(series, e))
                print(f"  re-edited Ep. {e['number']}: {e['title']}  ($0)"); done += 1
        print(f"done: {done} episodes re-edited, no Kling credits used"); return
    path = next_episode() if "--next" in a else next((x for x in a if x.endswith(".json")), None)
    if not path: die("give an episode file or --next")
    ep = load_json(path)
    dry, yes = "--dry-run" in a, "--yes" in a
    total = sum(s["seconds"] for s in ep["shots"])
    est = total * series["kling"]["usd_per_second"]
    prompt = build_prompt(series, ep)
    print(f"Episode {ep['number']}: {ep['title']}  ({len(ep['shots'])} shots, {total}s, about ${est:.2f})")
    lim = series["kling"].get("max_prompt_chars", 2500)
    if len(prompt) > lim: die(f"prompt is {len(prompt)} characters; this model allows {lim} - shorten the character text")
    outdir = os.path.join("out", ep["id"]); os.makedirs(outdir, exist_ok=True)
    raw = os.path.join(outdir, "raw.mp4")
    if not os.path.exists(raw) or dry:
        with open(os.path.join(outdir, "prompt.txt"), "w", encoding="utf-8") as f: f.write(prompt)
    snap = os.path.join(outdir, "episode.json")
    if os.path.exists(raw) and os.path.exists(snap) and not dry:
        ep = load_json(snap)   # re-edit with the exact script this video was generated from

    if dry:
        placeholder(ep, raw); print("  dry run: placeholder video made (no API call, $0)")
    elif os.path.exists(raw):
        print("  raw.mp4 already made - re-editing only, no new spend (delete raw.mp4 to regenerate)")
    else:
        cap, spent = series["budget"]["monthly_usd_cap"], month_spent()
        if spent + est > cap: die(f"monthly cap reached: ${spent:.2f} spent + ${est:.2f} > ${cap:.2f}")
        if not yes:
            print(f"  would spend about ${est:.2f} (this month so far ${spent:.2f} of ${cap:.2f}).")
            print("  prompt saved to", os.path.join(outdir, "prompt.txt"), "- add --yes to generate"); return
        key = load_key()
        if not key: die("no KLING_API_KEY found - put it in C:\\Clipping\\kling.env")
        task, usd = kling_generate(series, ep, prompt, key, raw)
        log_spend(ep["id"], task, usd, "generate"); print(f"  video downloaded, cost ${usd:.2f}")
    if not os.path.exists(snap):
        with open(snap, "w", encoding="utf-8") as f: json.dump(ep, f, ensure_ascii=False, indent=2)

    finish(series, ep, raw, os.path.join(outdir, "final.mp4"))
    with open(os.path.join(outdir, "post.md"), "w", encoding="utf-8") as f: f.write(post_text(series, ep))
    print("  done:", os.path.join(outdir, "final.mp4"), "and post.md")

if __name__ == "__main__":
    main()
