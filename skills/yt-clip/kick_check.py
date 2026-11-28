#!/usr/bin/env python3
"""kick_check.py - test the Kick connection and show who is live.

    py kick_check.py                  # checks the channels in WATCH below
    py kick_check.py lysium n3on      # or any channel slugs

Reads KICK_CLIENT_ID and KICK_CLIENT_SECRET from kick.env in this folder:
    KICK_CLIENT_ID=paste-client-id
    KICK_CLIENT_SECRET=paste-client-secret
Never share kick.env or put it on GitHub. Read-only: this script cannot post, chat or change anything.
No extra installs needed (standard Python only).
"""
import json, os, sys, urllib.parse, urllib.request

WATCH = ["lysium"]
HERE = os.path.dirname(os.path.abspath(__file__))
UA = {"User-Agent": "sqlclassclips/1.0 (personal clip scheduler)", "Accept": "application/json"}

def env():
    p = os.path.join(HERE, "kick.env")
    if not os.path.exists(p): sys.exit(f"missing {p} - create it with KICK_CLIENT_ID=... and KICK_CLIENT_SECRET=...")
    vals = {}
    for line in open(p, encoding="utf-8-sig"):
        if "=" in line and not line.strip().startswith("#"):
            k, v = line.split("=", 1); vals[k.strip()] = v.strip().strip('"').strip("'")
    if not vals.get("KICK_CLIENT_ID") or not vals.get("KICK_CLIENT_SECRET"):
        sys.exit("kick.env needs both KICK_CLIENT_ID and KICK_CLIENT_SECRET")
    return vals

def token(v):
    data = urllib.parse.urlencode({"grant_type": "client_credentials", "client_id": v["KICK_CLIENT_ID"],
                                   "client_secret": v["KICK_CLIENT_SECRET"]}).encode()
    req = urllib.request.Request("https://id.kick.com/oauth/token", data=data,
                                 headers={**UA, "Content-Type": "application/x-www-form-urlencoded"})
    try:
        return json.load(urllib.request.urlopen(req, timeout=20))["access_token"]
    except urllib.error.HTTPError as e:
        sys.exit(f"Kick refused the app login ({e.code}): {e.read()[:300]!r}\nCheck the Client ID / Secret in kick.env.")

def get(path, tok, **q):
    url = "https://api.kick.com/public/v1/" + path + ("?" + urllib.parse.urlencode(q, doseq=True) if q else "")
    req = urllib.request.Request(url, headers={**UA, "Authorization": "Bearer " + tok})
    return json.load(urllib.request.urlopen(req, timeout=20))

def main():
    slugs = sys.argv[1:] or WATCH
    tok = token(env())
    print("Connected to Kick with app token.\n")
    d = get("channels", tok, slug=slugs).get("data", [])
    found = {c.get("slug", "").lower(): c for c in d}
    for s in slugs:
        c = found.get(s.lower())
        if not c: print(f"  {s:<16} not found"); continue
        st = c.get("stream") or {}
        live = st.get("is_live")
        cat = (c.get("category") or {}).get("name", "?")
        title = (c.get("stream_title") or "")[:70]
        print(f"  {s:<16} {'LIVE' if live else 'offline':<8} {cat:<28} {title}")
        if live: print(f"  {'':<16} started {st.get('start_time')}  viewers {st.get('viewer_count')}")

if __name__ == "__main__":
    main()
