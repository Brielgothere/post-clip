"""Post a local video as an Instagram Reel through the Instagram API.

Accounts live in ~/.post-clip/:
  instagram_token.txt          the default account
  instagram_token_<name>.txt   any extra account (use --account <name>)
Each file: line 1 = access token, line 2 = the Instagram account ID.
Create them with connect_instagram.py (never paste tokens into a chat).

  python instagram_upload.py --file clip.mp4 --caption-file caption.txt [--account name]
  python instagram_upload.py --check [--account name]     # test the login, posts nothing

Uploads the file directly (resumable upload), so there's no public URL needed and no 10 MB cap.
Prints the account to stderr and one JSON line {id, url, username} to stdout.
"""
import argparse, json, os, sys, time
import urllib.request, urllib.parse, urllib.error

CFG = os.path.expanduser("~/.post-clip")
API = "https://graph.facebook.com/v21.0"


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def token_path(account=None):
    return os.path.join(CFG, f"instagram_token_{account}.txt" if account else "instagram_token.txt")


def load_token(account=None):
    path = token_path(account)
    if not os.path.exists(path):
        sys.exit(f"No Instagram account connected{' called ' + account if account else ''} "
                 f"(missing {path}). Run connect_instagram.py first.")
    lines = [l.strip() for l in open(path, encoding="utf-8-sig").read().splitlines() if l.strip()]
    return lines[0], (lines[1] if len(lines) > 1 else None)


def call(method, url, params=None, data=None, headers=None):
    if params:
        url += ("&" if "?" in url else "?") + urllib.parse.urlencode(params)
    body = data
    if isinstance(data, dict):
        body = urllib.parse.urlencode(data).encode()
    req = urllib.request.Request(url, data=body, method=method, headers=headers or {})
    try:
        with urllib.request.urlopen(req, timeout=600) as r:
            return json.loads(r.read().decode() or "{}")
    except urllib.error.HTTPError as e:
        sys.exit(f"HTTP {e.code} on {url.split('?')[0]}: {e.read().decode()[:600]}")


def api_for(token):
    # "IG..." tokens come from Instagram login; "EAA..." tokens use the Facebook Graph host.
    return "https://graph.instagram.com/v21.0" if token.startswith("IG") else "https://graph.facebook.com/v21.0"


def whoami(token, ig_id=None):
    if ig_id:
        r = call("GET", f"{API}/{ig_id}", {"fields": "username", "access_token": token})
        return {"username": r.get("username"), "user_id": ig_id}
    return call("GET", f"{API}/me", {"fields": "user_id,username", "access_token": token})


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--file")
    ap.add_argument("--caption-file")
    ap.add_argument("--account", help="post to instagram_token_<account>.txt instead of the default account")
    ap.add_argument("--check", action="store_true", help="only test the login")
    ap.add_argument("--no-feed", action="store_true", help="don't also show the reel on the main grid")
    a = ap.parse_args()

    global API
    token, ig_id = load_token(a.account)
    API = api_for(token)
    info = whoami(token, ig_id)
    ig_id = ig_id or info.get("user_id") or info.get("id")
    log(f"account: @{info.get('username')} id={ig_id}")
    if a.check:
        print(json.dumps({"ok": True, "username": info.get("username"), "id": ig_id}))
        return
    if not (a.file and a.caption_file):
        sys.exit("--file and --caption-file are required")

    caption = open(a.caption_file, encoding="utf-8").read().strip()
    size = os.path.getsize(a.file)

    # 1) create a resumable REELS container
    c = call("POST", f"{API}/{ig_id}/media", data={
        "media_type": "REELS", "upload_type": "resumable", "caption": caption,
        "share_to_feed": "false" if a.no_feed else "true", "access_token": token})
    cid, uri = c["id"], c["uri"]
    log(f"uploading {size/1e6:.1f} MB")

    # 2) upload the bytes
    with open(a.file, "rb") as f:
        r = call("POST", uri, data=f.read(), headers={
            "Authorization": f"OAuth {token}", "offset": "0", "file_size": str(size),
            "Content-Type": "application/octet-stream"})
    if not r.get("success", True):
        sys.exit(f"upload failed: {r}")

    # 3) wait for Instagram to process it (up to 10 min)
    status = ""
    for _ in range(120):
        s = call("GET", f"{API}/{cid}", {"fields": "status_code,status", "access_token": token})
        status = s.get("status_code", "")
        if status == "FINISHED":
            break
        if status in ("ERROR", "EXPIRED"):
            sys.exit(f"processing failed: {s}")
        time.sleep(5)
    else:
        sys.exit(f"timed out waiting for processing (last status {status})")

    # 4) publish
    p = call("POST", f"{API}/{ig_id}/media_publish", data={"creation_id": cid, "access_token": token})
    mid = p["id"]
    link = call("GET", f"{API}/{mid}", {"fields": "permalink", "access_token": token}).get("permalink")
    print(json.dumps({"id": mid, "url": link, "username": info.get("username")}))


if __name__ == "__main__":
    main()
