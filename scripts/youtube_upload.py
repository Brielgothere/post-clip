"""Upload a clip to YouTube with the YouTube Data API v3 (full quality, no browser).

  python youtube_upload.py --file CLIP.mp4 --title "Title" --description-file desc.txt \
      --tags "gaming,funny" [--category 20] [--privacy public] [--account name]

  python youtube_upload.py --auth-only [--account name]   # log in once, saves the login
  python youtube_upload.py --set-public VIDEO_ID           # switch an uploaded video to Public

Files in ~/.post-clip/:
  client_secret.json          OAuth "Desktop app" client from Google Cloud (see docs/SETUP_YOUTUBE.md)
  youtube_token.json          saved login for the default channel (written automatically)
  youtube_token_<name>.json   saved login for an extra channel (--account <name>)

Always uploads as Not made for kids. Prints the channel to stderr and a JSON line {id, url, privacy}.
"""
import argparse
import json
import sys
from pathlib import Path

try:
    from google.auth.transport.requests import Request
    from google.oauth2.credentials import Credentials
    from google_auth_oauthlib.flow import InstalledAppFlow
    from googleapiclient.discovery import build
    from googleapiclient.errors import HttpError
    from googleapiclient.http import MediaFileUpload
except ImportError:
    sys.exit("Missing Python packages. Run:  python -m pip install -r requirements.txt  (in the post-clip folder)")

SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube",  # needed for --set-public / reading status
]
CONF_DIR = Path.home() / ".post-clip"
CLIENT_SECRET = CONF_DIR / "client_secret.json"


def token_file(account):
    return CONF_DIR / (f"youtube_token_{account}.json" if account else "youtube_token.json")


def get_service(account=None):
    token = token_file(account)
    creds = None
    if token.exists():
        creds = Credentials.from_authorized_user_file(str(token), SCOPES)
    if not creds or not creds.valid:
        if creds and creds.expired and creds.refresh_token:
            try:
                creds.refresh(Request())
            except Exception:
                creds = None
        if not creds or not creds.valid:
            if not CLIENT_SECRET.exists():
                sys.exit(f"Missing {CLIENT_SECRET}. Follow docs/SETUP_YOUTUBE.md to download it from Google Cloud.")
            flow = InstalledAppFlow.from_client_secrets_file(str(CLIENT_SECRET), SCOPES)
            print("A browser window is opening - pick the Google account (and channel) you post Shorts to.",
                  file=sys.stderr, flush=True)
            creds = flow.run_local_server(port=0, prompt="consent")
        CONF_DIR.mkdir(parents=True, exist_ok=True)
        token.write_text(creds.to_json())
    return build("youtube", "v3", credentials=creds)


def channel_name(yt):
    r = yt.channels().list(part="snippet", mine=True).execute()
    items = r.get("items", [])
    return items[0]["snippet"]["title"] if items else None


def upload(yt, args):
    desc = Path(args.description_file).read_text(encoding="utf-8").strip()
    tags = [t.strip() for t in args.tags.split(",") if t.strip()] if args.tags else []
    body = {
        "snippet": {
            "title": args.title,
            "description": desc,
            "tags": tags,
            "categoryId": str(args.category),
        },
        "status": {
            "privacyStatus": args.privacy,
            "selfDeclaredMadeForKids": False,  # fixed default: not made for kids
            "embeddable": True,
        },
    }
    media = MediaFileUpload(args.file, mimetype="video/*", chunksize=8 * 1024 * 1024, resumable=True)
    req = yt.videos().insert(part="snippet,status", body=body, media_body=media)
    resp = None
    while resp is None:
        status, resp = req.next_chunk()
        if status:
            print(f"uploading {int(status.progress() * 100)}%", file=sys.stderr, flush=True)
    vid = resp["id"]
    got = yt.videos().list(part="status", id=vid).execute()["items"][0]["status"]
    print(json.dumps({
        "id": vid,
        "url": f"https://youtube.com/shorts/{vid}",
        "privacy": got.get("privacyStatus"),
        "madeForKids": got.get("madeForKids"),
        "requestedPrivacy": args.privacy,
    }))


def set_public(yt, vid):
    cur = yt.videos().list(part="status", id=vid).execute()["items"][0]["status"]
    cur["privacyStatus"] = "public"
    cur["selfDeclaredMadeForKids"] = False
    yt.videos().update(part="status", body={"id": vid, "status": cur}).execute()
    got = yt.videos().list(part="status", id=vid).execute()["items"][0]["status"]
    print(json.dumps({"id": vid, "privacy": got.get("privacyStatus")}))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file")
    ap.add_argument("--title")
    ap.add_argument("--description-file")
    ap.add_argument("--tags", default="")
    ap.add_argument("--category", default=20, type=int, help="20 = Gaming, 24 = Entertainment, 22 = People & Blogs")
    ap.add_argument("--privacy", default="public", choices=["public", "unlisted", "private"])
    ap.add_argument("--account", help="use youtube_token_<account>.json instead of the default channel")
    ap.add_argument("--auth-only", action="store_true")
    ap.add_argument("--set-public")
    args = ap.parse_args()

    yt = get_service(args.account)
    try:
        if args.auth_only:
            print(json.dumps({"ok": True, "channel": channel_name(yt)}))
        elif args.set_public:
            set_public(yt, args.set_public)
        else:
            if not (args.file and args.title and args.description_file):
                ap.error("--file, --title and --description-file are required")
            print(f"channel: {channel_name(yt)}", file=sys.stderr, flush=True)
            upload(yt, args)
    except HttpError as e:
        sys.exit(f"YouTube API error {e.resp.status}: {e.content.decode(errors='replace')}")


if __name__ == "__main__":
    main()
