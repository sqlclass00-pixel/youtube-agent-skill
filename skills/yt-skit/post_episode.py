#!/usr/bin/env python3
"""Post a finished episode to TikTok, Instagram, Facebook and Snapchat (and YouTube) through Zernio.

Run from the folder that holds series.json (C:\\Clipping\\skits):
  py -3.12 post_episode.py --accounts                 list the accounts connected in Zernio and save their ids
  py -3.12 post_episode.py --status                   show every scheduled/posted episode and any errors
  py -3.12 post_episode.py out\\bingo001               show exactly what would be posted (nothing is sent)
  py -3.12 post_episode.py out\\bingo001 --yes         upload the video and schedule it on every app
  add --at "2026-12-16 19:00"  to pick the time (US Eastern); default is the next series post_time
  add --now                    to publish right away instead of scheduling
  add --only instagram         post to just these apps (comma-separated), e.g. to retry one that failed
  add --replace                cancel this episode's earlier scheduled post and schedule the new edit at the same time

The key goes in zernio.env (ZERNIO_API_KEY=...) here or in C:\\Clipping. Never commit it.
Standard library only.
"""
import datetime, json, os, sys, urllib.request, urllib.error

BASE = "https://zernio.com/api/v1"
ACCOUNTS_FILE = "zernio_accounts.json"
LOG = "posted.csv"

def die(m): print("error:", m); sys.exit(1)

def key():
    for p in ("zernio.env", "zernio.env.txt", os.path.join("..", "zernio.env"), os.path.join("..", "zernio.env.txt")):
        if os.path.exists(p):
            for line in open(p, encoding="utf-8-sig"):
                k, _, v = line.strip().partition("=")
                if k.strip() == "ZERNIO_API_KEY" and v.strip(): return v.strip().strip('"')
    return os.environ.get("ZERNIO_API_KEY") or die("no ZERNIO_API_KEY - put it in C:\\Clipping\\zernio.env")

def call(method, path, body=None):
    req = urllib.request.Request(BASE + path, method=method,
                                 data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": "Bearer " + key(), "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            t = r.read(); return json.loads(t) if t else {}
    except urllib.error.HTTPError as e:
        die(f"Zernio said {e.code}: {e.read().decode(errors='replace')[:600]}")

def list_accounts():
    r = call("GET", "/accounts")
    items = r.get("accounts") or r.get("data") or (r if isinstance(r, list) else [])
    saved = {}
    for a in items:
        plat = a.get("platform"); aid = a.get("_id") or a.get("id") or a.get("accountId")
        name = a.get("username") or a.get("displayName") or a.get("name") or ""
        print(f"  {plat:10} {name:30} {aid}")
        if plat and aid and plat not in saved: saved[plat] = aid
    json.dump(saved, open(ACCOUNTS_FILE, "w"), indent=2)
    print(f"saved {len(saved)} account ids to {ACCOUNTS_FILE}")

def upload(path):
    size = os.path.getsize(path)
    p = call("POST", "/media/presign", {"filename": os.path.basename(path), "contentType": "video/mp4", "size": size})
    with open(path, "rb") as f:
        req = urllib.request.Request(p["uploadUrl"], data=f.read(), method="PUT", headers={"Content-Type": "video/mp4"})
    urllib.request.urlopen(req, timeout=600).read()
    return p["publicUrl"]

def when(series, a):
    if "--now" in a: return None
    if "--at" in a: return a[a.index("--at") + 1].replace(" ", "T") + ":00"
    hh, mm = 19, 0
    t = series.get("post_time", "7:00 PM").upper().replace(" ", "")
    h, _, rest = t.partition(":"); hh = int(h) % 12 + (12 if rest.endswith("PM") else 0); mm = int(rest[:2] or 0)
    now = datetime.datetime.now()
    d = now.replace(hour=hh, minute=mm, second=0, microsecond=0)
    if d <= now + datetime.timedelta(minutes=30): d += datetime.timedelta(days=1)
    return d.strftime("%Y-%m-%dT%H:%M:%S")

def build(series, ep, accounts, only=None):
    tags = " ".join(series["hashtags"] + ep.get("hashtags", []))
    p = ep["post"]
    short = f"{p['caption']} {tags}"
    long = f"{p['caption']}\n\n{series['footer']}\n{tags}"
    z = series.get("zernio", {})
    want = z.get("platforms", ["tiktok", "instagram", "facebook", "snapchat"])
    if only: want = [w for w in want if w in only] or only
    plats = []
    for name in want:
        if name not in accounts: print(f"  (skipping {name}: not connected in Zernio)"); continue
        entry = {"platform": name, "accountId": accounts[name],
                 "customContent": short if name in ("tiktok", "snapchat") else long}
        extra = z.get("platform_data", {}).get(name)
        if name == "youtube":
            extra = {"title": p["youtube_title"][:100], "visibility": "public", **(extra or {})}
        if extra: entry["platformSpecificData"] = extra
        plats.append(entry)
    if not plats: die("no connected accounts - run --accounts after connecting apps in Zernio")
    body = {"content": long, "platforms": plats}
    if "tiktok" in [x["platform"] for x in plats]:
        body["tiktokSettings"] = {"privacy_level": "PUBLIC_TO_EVERYONE", "allow_comment": True, "allow_duet": True,
                                  "allow_stitch": True, "video_made_with_ai": True, "content_preview_confirmed": True, "express_consent_given": True,
                                  **z.get("tiktok_settings", {})}
    return body

def main():
    a = sys.argv[1:]
    if not os.path.exists("series.json"): die("run this from the folder that holds series.json")
    series = json.load(open("series.json", encoding="utf-8"))
    if "--accounts" in a: return list_accounts()
    if "--status" in a:
        rows = [l.strip().split(",") for l in open(LOG, encoding="utf-8")][1:] if os.path.exists(LOG) else []
        live = {}
        for r in rows:
            if r[3].startswith("cancelled"): live.pop(r[1], None)
            else: live[r[1]] = r
        for ep_id, r in sorted(live.items()):
            p = call("GET", f"/posts/{r[2]}")
            p = p.get("post") or p
            print(f"{ep_id}  {r[3]}  status: {p.get('status')}")
            for pl in p.get("platforms", []):
                err = pl.get("errorMessage") or pl.get("error") or ""
                print(f"    {pl.get('platform'):10} {pl.get('status', '')}  {pl.get('platformPostUrl') or ''} {err}")
        return
    folder = next((x for x in a if not x.startswith("--") and os.path.isdir(x)), None) or die("give an episode folder, e.g. out\\bingo001")
    ep_id = os.path.basename(os.path.normpath(folder))
    snap = os.path.join(folder, "episode.json")
    ep = next((json.load(open(os.path.join("episodes", f), encoding="utf-8")) for f in sorted(os.listdir("episodes"))
               if json.load(open(os.path.join("episodes", f), encoding="utf-8"))["id"] == ep_id), None) \
         if not os.path.exists(snap) else json.load(open(snap, encoding="utf-8"))
    ep = ep or die(f"no episode file with id {ep_id}")
    video = os.path.join(folder, "final.mp4")
    if not os.path.exists(video): die(f"{video} not found - make the episode first")
    if not os.path.exists(ACCOUNTS_FILE): die("run  py -3.12 post_episode.py --accounts  first")
    only = a[a.index("--only") + 1].split(",") if "--only" in a else None
    body = build(series, ep, json.load(open(ACCOUNTS_FILE)), only)
    old = None
    if "--replace" in a:
        rows = [l.strip().split(",") for l in open(LOG, encoding="utf-8")][1:] if os.path.exists(LOG) else []
        rows = [r for r in rows if r[1] == ep_id and not r[3].startswith("cancelled")]
        if not rows: die(f"no earlier post of {ep_id} in {LOG} to replace")
        old = rows[-1]
    t = when(series, a) if (not old or "--at" in a or "--now" in a) else (None if old[3] == "now" else old[3])
    if t: body.update({"scheduledFor": t, "timezone": "America/New_York"})
    else: body["publishNow"] = True
    print(f"Episode {ep['number']}: {ep['title']}")
    print("  apps:", ", ".join(x["platform"] for x in body["platforms"]))
    print("  when:", t + " (US Eastern)" if t else "right now")
    if old: print(f"  replaces the earlier scheduled post {old[2]} (it will be cancelled)")
    print("  caption:", body["content"].replace("\n", " / ")[:160])
    if "--yes" not in a:
        print("  nothing sent. Add --yes to upload and schedule."); return
    if old:
        print(f"  cancelling the earlier scheduled post {old[2]}...")
        call("DELETE", f"/posts/{old[2]}")
        with open(LOG, "a", encoding="utf-8") as f:
            f.write(f"{datetime.datetime.now().isoformat(timespec='seconds')},{ep_id},{old[2]},cancelled (replaced)\n")
    print("  uploading video..."); body["mediaItems"] = [{"url": upload(video), "type": "video"}]
    r = call("POST", "/posts", body)
    post = r.get("post") or r
    pid = post.get("_id") or post.get("id") or "?"
    new = not os.path.exists(LOG)
    with open(LOG, "a", encoding="utf-8") as f:
        if new: f.write("date,episode,post_id,when\n")
        f.write(f"{datetime.datetime.now().isoformat(timespec='seconds')},{ep_id},{pid},{t or 'now'}\n")
    print(f"  done - post {pid} {'scheduled for ' + t if t else 'publishing now'}. Check it in the Zernio dashboard.")

if __name__ == "__main__":
    main()
