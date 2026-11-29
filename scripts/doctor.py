"""Check what post-clip needs and which accounts are connected. Posts nothing.

  python doctor.py          # human-readable report
  python doctor.py --json   # machine-readable (used by Claude)
"""
import glob, importlib.util, json, os, shutil, subprocess, sys

CFG = os.path.expanduser("~/.post-clip")
HERE = os.path.dirname(os.path.abspath(__file__))


def check_ig(account):
    cmd = [sys.executable, os.path.join(HERE, "instagram_upload.py"), "--check"] + (["--account", account] if account else [])
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=60)
    if r.returncode == 0:
        return {"ok": True, "username": json.loads(r.stdout.strip().splitlines()[-1]).get("username")}
    return {"ok": False, "error": (r.stderr or r.stdout).strip()[-300:]}


def check_yt(account):
    # Only checks a saved login; never opens a browser.
    try:
        from google.oauth2.credentials import Credentials
        from google.auth.transport.requests import Request
        from googleapiclient.discovery import build
    except ImportError:
        return {"ok": False, "error": "python packages missing"}
    path = os.path.join(CFG, f"youtube_token_{account}.json" if account else "youtube_token.json")
    try:
        creds = Credentials.from_authorized_user_file(path)
        if not creds.valid and creds.refresh_token:
            creds.refresh(Request())
        yt = build("youtube", "v3", credentials=creds)
        items = yt.channels().list(part="snippet", mine=True).execute().get("items", [])
        return {"ok": True, "channel": items[0]["snippet"]["title"] if items else None}
    except Exception as e:
        return {"ok": False, "error": str(e)[:300]}


def acct_name(path, prefix, ext):
    base = os.path.basename(path)[len(prefix):-len(ext)]
    return base[1:] if base.startswith("_") else None


def main():
    as_json = "--json" in sys.argv
    tools = {
        "python": sys.version.split()[0],
        "google_packages": all(importlib.util.find_spec(m) for m in ("googleapiclient", "google_auth_oauthlib")),
        "ffmpeg": bool(shutil.which("ffmpeg")),
        "whisper": bool(shutil.which("whisper")),
        "youtube_client_secret": os.path.exists(os.path.join(CFG, "client_secret.json")),
    }
    yt = {}
    for p in sorted(glob.glob(os.path.join(CFG, "youtube_token*.json"))):
        name = acct_name(p, "youtube_token", ".json")
        yt[name or "default"] = check_yt(name)
    ig = {}
    for p in sorted(glob.glob(os.path.join(CFG, "instagram_token*.txt"))):
        name = acct_name(p, "instagram_token", ".txt")
        ig[name or "default"] = check_ig(name)

    if as_json:
        print(json.dumps({"tools": tools, "youtube": yt, "instagram": ig}, indent=2))
        return

    tick = lambda b: "OK " if b else "-- "
    print("\npost-clip check\n---------------")
    print(f"{tick(True)}Python {tools['python']}")
    print(f"{tick(tools['google_packages'])}YouTube Python packages" + ("" if tools["google_packages"] else "   -> python -m pip install -r requirements.txt"))
    print(f"{tick(tools['ffmpeg'])}ffmpeg" + ("" if tools["ffmpeg"] else "   -> needed to look at clips (see README)"))
    print(f"{tick(tools['whisper'])}whisper" + ("" if tools["whisper"] else "   -> optional, for writing descriptions from the audio"))
    print(f"{tick(tools['youtube_client_secret'])}YouTube app file (client_secret.json)" + ("" if tools["youtube_client_secret"] else "   -> see docs/SETUP_YOUTUBE.md"))
    print("\nYouTube channels:" + ("" if yt else "  none connected yet"))
    for k, v in yt.items():
        print(f"  {tick(v['ok'])}{k}: {v.get('channel') or v.get('error')}")
    print("Instagram accounts:" + ("" if ig else "  none connected yet"))
    for k, v in ig.items():
        print(f"  {tick(v['ok'])}{k}: @{v['username']}" if v["ok"] else f"  {tick(False)}{k}: {v['error']}")
    print()


if __name__ == "__main__":
    main()
