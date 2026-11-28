#!/usr/bin/env python3
"""upload_youtube.py - upload (and optionally schedule) a video to YOUR YouTube channel.

    python3 upload_youtube.py clip.mp4 --title "..." --description-file desc.txt \
        --tags "gta,gta rp,clips" --privacy private --publish-at 2026-12-01T18:00:00-05:00
    ...add --yes to actually upload. Without --yes it only prints what WOULD be uploaded.

Scheduling: --publish-at needs --privacy private; YouTube flips it public at that time.
Shorts: vertical video under 3 minutes is treated as a Short automatically.

One-time setup (on your own computer, never in a shared folder):
  1. pip install google-api-python-client google-auth-oauthlib
  2. Google Cloud console -> new project -> enable "YouTube Data API v3"
     -> OAuth consent screen (External, add yourself as a test user)
     -> Credentials -> Create OAuth client ID -> "Desktop app" -> download as client_secret.json
  3. Put client_secret.json next to this script or pass --secrets PATH.
  First run opens a browser to sign in; the token is saved to token.json (same folder) and reused.
NEVER commit client_secret.json or token.json. The repo .gitignore blocks them.

Quota: check Google Cloud -> APIs & Services -> YouTube Data API v3 -> Quotas (current docs list
100 uploads/day by default). Uploads from unverified projects may be locked to private until audited.
"""
import json, os, sys

SCOPES = ["https://www.googleapis.com/auth/youtube.upload"]

def opt(a, name, default=None):
    return a[a.index(name) + 1] if name in a else default

def main():
    a = sys.argv[1:]
    if not a or not os.path.exists(a[0]) or "--title" not in a: print(__doc__); sys.exit(1)
    path, title = a[0], opt(a, "--title")
    desc = opt(a, "--description", "")
    if opt(a, "--description-file"): desc = open(opt(a, "--description-file"), encoding="utf-8").read()
    tags = [t.strip() for t in (opt(a, "--tags", "") or "").split(",") if t.strip()]
    privacy = opt(a, "--privacy", "private")
    publish_at = opt(a, "--publish-at")
    if publish_at and privacy != "private": sys.exit("--publish-at requires --privacy private")
    if len(title) > 100: sys.exit(f"title is {len(title)} chars; YouTube max is 100")
    body = {"snippet": {"title": title, "description": desc, "tags": tags,
                        "categoryId": opt(a, "--category", "20")},  # 20 = Gaming
            "status": {"privacyStatus": privacy, "selfDeclaredMadeForKids": False}}
    if publish_at: body["status"]["publishAt"] = publish_at

    summary = {"file": path, "megabytes": round(os.path.getsize(path) / 1e6, 1), **body}
    if "--yes" not in a:
        print("DRY RUN - nothing uploaded. Review, then re-run with --yes:\n" + json.dumps(summary, indent=1)); return

    try:
        from google.auth.transport.requests import Request
        from google.oauth2.credentials import Credentials
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build
        from googleapiclient.http import MediaFileUpload
    except ImportError:
        sys.exit("missing libraries: pip install google-api-python-client google-auth-oauthlib")

    here = os.path.dirname(os.path.abspath(__file__))
    secrets = opt(a, "--secrets", os.path.join(here, "client_secret.json"))
    token = opt(a, "--token", os.path.join(os.path.dirname(os.path.abspath(secrets)), "token.json"))
    creds = Credentials.from_authorized_user_file(token, SCOPES) if os.path.exists(token) else None
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token: creds.refresh(Request())
        else:
            if not os.path.exists(secrets): sys.exit(f"no {secrets} - see setup in --help")
            creds = InstalledAppFlow.from_client_secrets_file(secrets, SCOPES).run_local_server(port=0)
        open(token, "w").write(creds.to_json())

    yt = build("youtube", "v3", credentials=creds)
    req = yt.videos().insert(part="snippet,status", body=body,
                             media_body=MediaFileUpload(path, chunksize=8 * 1024 * 1024, resumable=True))
    resp = None
    while resp is None:
        status, resp = req.next_chunk()
        if status: print(f"  uploading {int(status.progress() * 100)}%", file=sys.stderr)
    print(json.dumps({"video_id": resp["id"], "url": f"https://youtu.be/{resp['id']}",
                      "privacy": privacy, "publish_at": publish_at}))

if __name__ == "__main__":
    main()
