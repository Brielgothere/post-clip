# Connect a YouTube channel

About 10 minutes, done once. After this, Claude uploads Shorts at full quality without opening a browser.

You'll need the Google account that owns (or manages) the YouTube channel you post Shorts to.

---

## Step 1 — Create a Google Cloud project
1. Go to **https://console.cloud.google.com** and sign in with the Google account that owns your Shorts channel.
2. If it asks you to agree to terms, pick your country and agree.
3. At the top-left, click the **project picker** (it may say "Select a project") → **New project**.
4. Name it `post-clip` → **Create**. Wait a few seconds, then make sure `post-clip` is selected in the project picker.

## Step 2 — Turn on the YouTube API
1. In the search bar at the top, type **YouTube Data API v3** and click it.
2. Click **Enable**.

## Step 3 — Set up the login screen (OAuth consent)
1. Left menu (☰) → **APIs & Services** → **OAuth consent screen**. (Newer layout: **Google Auth Platform** → **Branding** / **Get started**.)
2. **App name:** `post-clip`. **Support email:** your email. → Next.
3. **Audience:** choose **External** → Next.
4. **Contact email:** your email → Next → tick agree → **Create**.
5. Go to **Audience** (left menu). Under **Test users** click **Add users** and add the Gmail address of the account that owns the YouTube channel → Save.
6. On the same Audience page, click **Publish app** → Confirm. (This stops the login expiring every 7 days. Google says the app is "unverified" — that's fine, only you use it.)

> **"Use for an AI-powered agent"** checkbox, if you see one: leave it unticked.

## Step 4 — Create the app key and download it
1. Left menu → **Clients** (or **APIs & Services → Credentials → Create credentials → OAuth client ID**).
2. **Create client** → Application type: **Desktop app** → Name: `post-clip` → **Create**.
3. Click **Download JSON** (the ⬇ icon next to the new client).
4. Move that file to the `.post-clip` folder in your user folder and rename it to exactly `client_secret.json`:
   - Windows: `C:\Users\<you>\.post-clip\client_secret.json`
   - Mac: `/Users/<you>/.post-clip/client_secret.json`

   Tips: create the `.post-clip` folder if it doesn't exist. On Windows, if file extensions are hidden, the file may end up as `client_secret.json.json` — turn on **View → File name extensions** in File Explorer to check. (Claude can also move and rename it for you — just tell it where the download went.)

## Step 5 — Log in once
Tell Claude **"done"**. Claude runs:
```
python scripts/youtube_upload.py --auth-only
```
A browser opens:
1. Pick the Google account, then **the channel** you post Shorts to (if you have several).
2. "Google hasn't verified this app" → **Advanced** → **Go to post-clip (unsafe)**. (It's your own app.)
3. Tick **all** the permission boxes → **Continue**.
4. The page says the flow is complete — close it. Claude will show the channel name. Check it's the right one.

### A second YouTube channel?
Repeat only Step 5 with a nickname: `python scripts/youtube_upload.py --auth-only --account <nickname>`. If that channel belongs to a different Google account, first add that Gmail as another **Test user** (Step 3.5).

---

### Good to know
- YouTube allows about **6 API uploads per day** per project. Past that, Claude falls back to uploading in your browser.
- If a video comes back **private** even though you asked for public, your project hasn't passed YouTube's API audit. Claude can flip it to public for you; the audit form (https://support.google.com/youtube/contact/yt_api_form) removes that step for good.
