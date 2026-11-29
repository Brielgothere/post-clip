"""Save an Instagram account's access token safely (run this yourself in a terminal).

The token is typed/pasted here, hidden, and never goes through the chat with Claude.

  python connect_instagram.py              # connect your main (default) account
  python connect_instagram.py --name clips2   # connect an extra account called "clips2"
"""
import argparse, getpass, json, os, sys, urllib.error, urllib.parse, urllib.request

CFG = os.path.expanduser("~/.post-clip")


def lookup(token, ig_id):
    host = "https://graph.instagram.com/v21.0" if token.startswith("IG") else "https://graph.facebook.com/v21.0"
    url = f"{host}/{ig_id}?" + urllib.parse.urlencode({"fields": "username", "access_token": token})
    try:
        with urllib.request.urlopen(url, timeout=30) as r:
            return json.loads(r.read().decode()).get("username"), None
    except urllib.error.HTTPError as e:
        try:
            msg = json.loads(e.read().decode())["error"]["message"]
        except Exception:
            msg = f"HTTP {e.code}"
        return None, msg


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--name", help="short nickname for an extra account (letters/numbers). Leave out for your main account.")
    a = ap.parse_args()
    if a.name and not a.name.replace("_", "").replace("-", "").isalnum():
        sys.exit("Use only letters, numbers, - or _ in --name")

    print("\nConnect an Instagram account to post-clip")
    print("-----------------------------------------")
    print("1) Paste the access token from the Meta developer page.")
    print("   (It's hidden while you paste - that's normal. Right-click or Ctrl+V, then press Enter.)")
    token = getpass.getpass("   Token: ").strip()
    if len(token) < 50:
        sys.exit("That doesn't look like a full token (too short). Copy it again and re-run.")

    print("2) Type the account's Instagram ID - the long number shown under the username")
    print("   on the 'Generate access tokens' page (starts with 1784...).")
    ig_id = input("   Instagram ID: ").strip()
    if not ig_id.isdigit():
        sys.exit("The ID should be numbers only. Re-run and try again.")

    print("\nChecking with Instagram...")
    user, err = lookup(token, ig_id)
    if not user:
        sys.exit(f"Instagram said: {err}\nNothing was saved. Check the token and ID belong to the same account.")

    os.makedirs(CFG, exist_ok=True)
    path = os.path.join(CFG, f"instagram_token_{a.name}.txt" if a.name else "instagram_token.txt")
    with open(path, "w", encoding="utf-8") as f:
        f.write(f"{token}\n{ig_id}\n")
    label = f'"{a.name}"' if a.name else "your main account"
    print(f"\nConnected @{user} as {label}. Saved to {path}")
    print("You can close this window and tell Claude: done")


if __name__ == "__main__":
    main()
