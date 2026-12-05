"""Post a clip to TikTok through TikTok Studio in a dedicated Chrome window.

No file picker and no size limit: the clip is handed to the page by path.
The window uses its own Chrome profile in ~/.post-clip/tiktok-chrome[-<account>],
so you log into TikTok there once and it stays logged in.

  py tiktok_studio.py --login [--account name]     # one-time: log in (window closes by itself)
  py tiktok_studio.py --check [--account name]     # show which TikTok account is logged in
  py tiktok_studio.py --file clip.mp4 --caption-file cap.txt [--dry-run] [--account name]

--dry-run does everything except clicking Post (window stays open until you close it).
Last stdout line is JSON: {"url": ..., "account": ...} (or {"dry_run": true, ...}).
"""
import argparse
import json
import os
import re
import sys
import time

try:
    from playwright.sync_api import sync_playwright, TimeoutError as PWTimeout
except ImportError:
    sys.exit("Playwright is missing. Run: py -m pip install playwright")

try:
    sys.stderr.reconfigure(encoding="utf-8")
    sys.stdout.reconfigure(encoding="utf-8")
except Exception:
    pass

HOME = os.path.join(os.path.expanduser("~"), ".post-clip")
UPLOAD_URL = "https://www.tiktok.com/tiktokstudio/upload?from=webapp"
CONTENT_URL = "https://www.tiktok.com/tiktokstudio/content"
VID_RE = re.compile(r"/video/(\d+)")


def log(*a):
    print(*a, file=sys.stderr, flush=True)


def profile_dir(account):
    return os.path.join(HOME, "tiktok-chrome" + (f"-{account}" if account else ""))


def launch(p, account):
    os.makedirs(HOME, exist_ok=True)
    kw = dict(
        user_data_dir=profile_dir(account),
        headless=False,
        viewport=None,
        args=["--start-maximized", "--disable-blink-features=AutomationControlled"],
        ignore_default_args=["--enable-automation"],
    )
    try:
        return p.chromium.launch_persistent_context(channel="chrome", **kw)
    except Exception as e:
        log(f"(Chrome failed to start: {e}; trying Playwright's Chromium)")
        return p.chromium.launch_persistent_context(**kw)


def logged_in(ctx):
    return any(c["name"] == "sessionid" and c["value"] for c in ctx.cookies("https://www.tiktok.com"))


def whoami(page):
    """@username of the logged-in account (tiktok.com/profile redirects to /@name), or None."""
    try:
        page.goto("https://www.tiktok.com/profile", wait_until="domcontentloaded", timeout=60000)
    except PWTimeout:
        pass
    for _ in range(45):
        m = re.search(r"tiktok\.com/@([^/?#]+)", page.url)
        if m:
            return m.group(1)
        page.wait_for_timeout(1000)
    return None


def need_login(account):
    return "Not logged in. Run: py tiktok_studio.py --login" + (f" --account {account}" if account else "")


def do_login(account):
    with sync_playwright() as p:
        ctx = launch(p, account)
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        if not logged_in(ctx):
            page.goto("https://www.tiktok.com/login", wait_until="domcontentloaded")
            log("Log into TikTok in the window that opened. It closes by itself once you're in (30 min max).")
            deadline = time.time() + 1800
            while not logged_in(ctx):
                if time.time() > deadline:
                    sys.exit("Timed out waiting for login.")
                try:
                    page.wait_for_timeout(2000)
                except Exception:
                    sys.exit("Window was closed before logging in.")
            page.wait_for_timeout(4000)
        user = whoami(page)
        ctx.close()
    print(json.dumps({"logged_in": True, "account": user}))


def do_check(account):
    with sync_playwright() as p:
        ctx = launch(p, account)
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        if not logged_in(ctx):
            ctx.close()
            sys.exit(need_login(account))
        user = whoami(page)
        ctx.close()
    print(json.dumps({"logged_in": True, "account": user}))


def norm(s):
    return re.sub(r"\s+", " ", s.replace("​", "").replace("﻿", "")).strip()


def find_editor(page, wait_s=60):
    sels = ['div.public-DraftEditor-content[contenteditable="true"]',
            '[data-e2e="caption_container"] [contenteditable="true"]',
            'div[contenteditable="true"]']
    deadline = time.time() + wait_s
    while time.time() < deadline:
        for sel in sels:
            loc = page.locator(sel).first
            try:
                if loc.count() and loc.is_visible():
                    return loc
            except Exception:
                pass
        page.wait_for_timeout(1000)
    return None


def dismiss_popups(page):
    """Close first-run tours and info dialogs that cover the form."""
    for _ in range(4):
        closed = False
        for name in [r"^\s*(Got it|Skip|Skip tour|Close|Not now|Dismiss|OK|Done)\s*$"]:
            for role in ("button", "link"):
                loc = page.get_by_role(role, name=re.compile(name, re.I))
                for i in range(min(loc.count(), 5)):
                    try:
                        el = loc.nth(i)
                        if el.is_visible():
                            el.click(timeout=2000)
                            closed = True
                            page.wait_for_timeout(500)
                    except Exception:
                        pass
        try:
            page.keyboard.press("Escape")
        except Exception:
            pass
        # last resort: remove the react-joyride tour overlay if it's still there
        try:
            n = page.evaluate("""() => { const p = document.getElementById('react-joyride-portal');
                const els = document.querySelectorAll('.react-joyride__overlay, .__floater, #react-joyride-step-0');
                els.forEach(e => e.remove()); if (p) p.remove(); return els.length + (p ? 1 : 0); }""")
            closed = closed or bool(n)
        except Exception:
            pass
        if not closed:
            break
        page.wait_for_timeout(500)


def type_caption(page, editor, caption):
    dismiss_popups(page)
    editor.click()
    page.keyboard.press("Control+A")
    page.keyboard.press("Backspace")
    page.wait_for_timeout(400)
    lines = caption.strip("\n").split("\n")
    for i, line in enumerate(lines):
        words = line.split(" ")
        for j, w in enumerate(words):
            if w:
                page.keyboard.type(w, delay=12)
            if w.startswith(("#", "@")) and len(w) > 1:
                # let the suggestion popup open, then close it with a space + Escape
                page.wait_for_timeout(700)
                page.keyboard.type(" ")
                page.keyboard.press("Escape")
            elif j < len(words) - 1:
                page.keyboard.type(" ")
        if i < len(lines) - 1:
            page.keyboard.press("Enter")
    page.wait_for_timeout(600)


def post_button(page):
    b = page.locator('button[data-e2e="post_video_button"]')
    if b.count():
        return b.first
    return page.get_by_role("button", name=re.compile(r"^\s*Post\s*$")).first


def wait_upload_done(page, timeout_s=900):
    deadline = time.time() + timeout_s
    last = 0
    while time.time() < deadline:
        try:
            b = post_button(page)
            ok = (b.is_visible() and b.is_enabled() and b.get_attribute("aria-disabled") != "true"
                  and b.get_attribute("data-disabled") != "true")
            body = page.inner_text("body")
            uploading = re.search(r"Uploading|\b\d{1,2}%", body) and "Uploaded" not in body
            if ok and not uploading:
                return b
        except Exception:
            pass
        if time.time() - last > 30:
            log("…still uploading/processing")
            last = time.time()
        page.wait_for_timeout(2000)
    raise SystemExit("Upload didn't finish in time.")


def visibility_text(page):
    try:
        body = page.inner_text("body")
    except Exception:
        return None
    m = re.search(r"Who can (?:watch|view|see) this (?:video|post)\s*\n+\s*([^\n]+)", body)
    return m.group(1).strip() if m else None


def video_ids(page):
    hrefs = page.eval_on_selector_all('a[href*="/video/"]', "els => els.map(e => e.href)")
    return [VID_RE.search(h).group(1) for h in hrefs if VID_RE.search(h)]


def profile_ids(page, user):
    try:
        page.goto(f"https://www.tiktok.com/@{user}", wait_until="domcontentloaded", timeout=45000)
        page.wait_for_timeout(5000)
        return video_ids(page)
    except Exception:
        return []


def do_upload(a):
    path = os.path.abspath(a.file)
    if not os.path.isfile(path):
        sys.exit(f"Clip not found: {path}")
    caption = open(a.caption_file, encoding="utf-8-sig").read()
    if len(caption) > 4000:
        sys.exit("Caption is over TikTok's 4,000 character limit.")

    with sync_playwright() as p:
        ctx = launch(p, a.account)
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        if not logged_in(ctx):
            ctx.close()
            sys.exit(need_login(a.account))
        user = whoami(page)
        log(f"account: @{user}")
        if a.expect and user and user.lower() != a.expect.lstrip("@").lower():
            ctx.close()
            sys.exit(f"Logged in as @{user}, expected @{a.expect}. Not posting.")
        before = set(profile_ids(page, user)) if (user and not a.dry_run) else set()

        page.goto(UPLOAD_URL, wait_until="domcontentloaded")
        inp = page.locator('input[type="file"]').first
        inp.wait_for(state="attached", timeout=60000)
        log(f"uploading {os.path.basename(path)} ({os.path.getsize(path)/1e6:.1f} MB)")
        inp.set_input_files(path)

        editor = find_editor(page)
        if editor is None:
            ctx.close()
            sys.exit("Couldn't find the caption box in TikTok Studio.")
        page.wait_for_timeout(2500)  # TikTok fills in the file name after a moment
        type_caption(page, editor, caption)

        got, want = norm(editor.inner_text()), norm(caption)
        caption_ok = got == want
        if caption_ok:
            log("caption: matches")
        else:
            log("WARNING caption differs\n  page: " + got + "\n  file: " + want)

        vis = visibility_text(page)
        log(f"who can watch: {vis}")
        vis_ok = bool(vis) and ("everyone" in vis.lower())

        btn = wait_upload_done(page)
        dismiss_popups(page)
        log("upload finished")

        if a.dry_run:
            log("DRY RUN: not clicking Post. Close the window when you're done looking.")
            try:
                page.wait_for_event("close", timeout=0)
            except Exception:
                pass
            try:
                ctx.close()
            except Exception:
                pass
            print(json.dumps({"dry_run": True, "account": user, "caption_ok": caption_ok, "visibility": vis}))
            return

        if not (caption_ok and vis_ok) and not a.force:
            page.wait_for_timeout(1500)
            ctx.close()
            sys.exit("Not posting: caption or visibility check failed (see above). Rerun with --force to override.")

        btn.click()
        log("clicked Post")
        for _ in range(20):
            page.wait_for_timeout(2000)
            if "/upload" not in page.url:
                break
            pn = page.get_by_role("button", name=re.compile(r"^\s*Post now\s*$", re.I))
            if pn.count() and pn.first.is_visible():
                body = page.inner_text("body")
                if re.search(r"violat|restrict|not eligible|ineligible", body, re.I):
                    ctx.close()
                    sys.exit("TikTok's content check flagged a problem. Not posting; check TikTok Studio.")
                pn.first.click()
                log("clicked Post now")

        url = None
        for _ in range(12):
            new = [i for i in profile_ids(page, user) if i not in before]
            if new:
                url = f"https://www.tiktok.com/@{user}/video/{new[0]}"
                break
            page.wait_for_timeout(10000)
        ctx.close()
    if not url:
        sys.exit("Post was submitted, but the new video didn't show on the profile yet. Check TikTok Studio → Posts.")
    print(json.dumps({"url": url, "account": user}))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--file")
    ap.add_argument("--caption-file")
    ap.add_argument("--account", help="nickname for another TikTok account (separate Chrome profile)")
    ap.add_argument("--expect", help="@username that must be logged in, else abort")
    ap.add_argument("--login", action="store_true")
    ap.add_argument("--check", action="store_true")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--force", action="store_true", help="post even if the caption/visibility check fails")
    a = ap.parse_args()
    if a.login:
        return do_login(a.account)
    if a.check:
        return do_check(a.account)
    if not (a.file and a.caption_file):
        ap.error("--file and --caption-file are required (or use --login / --check)")
    do_upload(a)


if __name__ == "__main__":
    main()
