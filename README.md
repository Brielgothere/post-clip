# post-clip — a Claude Code skill

Post your clips to **YouTube Shorts**, **Instagram Reels** and **TikTok** just by asking Claude:

> "post `C:\clips\funny.mp4` to YouTube and Instagram, title: *He did NOT see that coming 😭*, requirements are in `brief.txt`"

Claude watches the clip, writes the description, adds the campaign's hashtags, shows you everything for one **yes**, then uploads at full quality through the official YouTube and Instagram APIs — no browser, no 10 MB limit, no crop issues. It can also help submit the links to **Whop Content Rewards** campaigns, and it handles several accounts per platform.

---

## What you need
- **Claude Code** (desktop app or terminal) — https://claude.com/claude-code
- **Python 3.10+** — Windows: install from the Microsoft Store or python.org (tick "Add to PATH"). Mac: `brew install python`.
- **Git** — Windows: `winget install Git.Git`. Mac: comes with Xcode tools.
- A YouTube channel and/or a professional Instagram account.

## Install (2 minutes)

**Windows (PowerShell):**
```powershell
git clone https://github.com/Brielgothere/post-clip "$env:USERPROFILE\.claude\skills\post-clip"
py -m pip install -r "$env:USERPROFILE\.claude\skills\post-clip\requirements.txt"
```

**Mac / Linux:**
```bash
git clone https://github.com/Brielgothere/post-clip ~/.claude/skills/post-clip
python3 -m pip install -r ~/.claude/skills/post-clip/requirements.txt
```

Then restart Claude Code (or start a new session).

## Connect your accounts (Claude walks you through it)

Open Claude Code and say:

> **set up post-clip**

Claude checks what's installed, then guides you one step at a time to connect YouTube and Instagram. Send it **screenshots** whenever you're unsure what to click. It takes about 10 minutes for YouTube and 15–20 for Instagram, once.

Prefer to read it yourself? The guides are in [`docs/SETUP_YOUTUBE.md`](docs/SETUP_YOUTUBE.md) and [`docs/SETUP_INSTAGRAM.md`](docs/SETUP_INSTAGRAM.md).

**TikTok:** say **"connect TikTok"**. A Chrome window opens, you log into TikTok once, and from then on Claude posts there by itself (needs Google Chrome installed).

Adding a second account later: **"connect another Instagram account"** (or YouTube).

> 🔒 **Never paste tokens or passwords into the chat.** When it's time to save an Instagram token, Claude opens a small program that hides what you paste. Your logins are stored only on your computer in `~/.post-clip/` — never in this folder and never uploaded anywhere.

## Using it
- "post this clip on YouTube and Instagram" (give the path, title, and campaign brief if there is one)
- "post clips 1–5 on Instagram using captions.md — match each clip to its caption"
- "post this on my second Instagram" (after connecting it with a nickname)
- "post this on TikTok too"
- "check my post-clip accounts"

Claude always shows you the exact title, caption, hashtags and target accounts first, and waits for your **yes** before anything goes public.

## Optional extras
- **ffmpeg** (lets Claude look at frames of your clip): Windows `winget install Gyan.FFmpeg` · Mac `brew install ffmpeg`
- **whisper** (lets Claude hear what's said, for better descriptions): `py -m pip install openai-whisper` (Mac: `pip3 install openai-whisper`)
- **Claude in Chrome** extension — only needed for Whop Content Rewards and the browser fallback.

## Update
```powershell
git -C "$env:USERPROFILE\.claude\skills\post-clip" pull
```
(Mac: `git -C ~/.claude/skills/post-clip pull`)

## Troubleshooting
Run the checker — it shows what's missing and which accounts work:
```powershell
py "$env:USERPROFILE\.claude\skills\post-clip\scripts\doctor.py"
```
Or just ask Claude: "check my post-clip setup".

| Problem | Fix |
|---|---|
| YouTube video uploaded as **private** | Your Google project hasn't passed YouTube's API audit — Claude can flip it public. See the end of the YouTube guide. |
| `quotaExceeded` | YouTube allows ~6 API uploads a day. Wait until tomorrow or let Claude use the browser. |
| Instagram "missing permissions" | That token belongs to a different account. Generate a token for this account (Instagram guide, step 6). |
| Login to YouTube keeps expiring weekly | Publish the OAuth consent screen (YouTube guide, step 3.6). |
