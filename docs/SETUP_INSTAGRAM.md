# Connect an Instagram account

About 15–20 minutes the first time, ~3 minutes for each extra account. After this, Claude posts Reels at full quality without opening a browser.

> **Never paste a token into the chat with Claude.** Tokens are like passwords. Step 7 saves it with a small program that hides it.

---

## Step 1 — Make the Instagram account Professional
On your phone, logged into the account you want to post to:
1. Profile → **☰ menu** → **Account type and tools** (or **For professionals**).
2. **Switch to professional account** → Continue.
3. Pick any category (e.g. *Video creator* or *Gamer*), then **Creator**.
4. If it offers to connect a Facebook Page, you can **Skip**.

If the menu says *Switch to personal account*, it's already professional — skip this step.

## Step 2 — Become a Meta developer
1. Go to **https://developers.facebook.com** and log in with Facebook.
2. Click **Get started** / **Register** and follow the prompts (it verifies your phone or email).
   - Code not arriving? Tap **resend**, check the number in your Facebook account settings, or try a different number.
3. For "About you", pick **Developer** (or whatever fits) → **Complete registration**.

## Step 3 — Create the app
1. **My Apps** (top-right) → **Create app**.
2. App name: `post-clip` (anything is fine) → your email → Next.
3. Use case: **Manage messaging & content on Instagram** → Next.
4. Business: **I don't want to connect a business portfolio yet** → Next → **Create app**.

## Step 4 — Make your Instagram account a tester
1. In the app, left menu → **App roles** → **Roles**.
2. Find **Instagram Testers** → **Add Instagram Testers** → type the account's username → **Submit**.
3. On a computer, log into **instagram.com as that account** and open **https://www.instagram.com/accounts/manage_access/** → **Tester invites** tab → **Accept**.
   - Invite not showing? Wait a minute and refresh, and double-check you're logged into the right account. If it still isn't there, carry on — some app types don't need it. If Step 6 fails, come back here.

## Step 5 — Set up "Unified login"
1. Left menu → **Use cases** → next to the Instagram use case click **Customize**.
2. Choose **API setup with Unified login** on the left.
3. It may ask for a **Business portfolio** — create one (free, just a name). Then **Create configuration** → pick the template → **Create**.
4. **1. Configure your app** should now show a configuration marked *Selected*. You can ignore the Redirect URL boxes.

## Step 6 — Generate the token
1. Same page → open **2. Generate access tokens**.
2. **Add account** → log in as the Instagram account → allow everything.
   - If it signs you into the wrong account automatically, log out of instagram.com in another tab first.
3. The account appears with its **ID** under the username (a long number starting `1784…`). Note it down.
4. Click **Generate token** on that row → tick *I understand* → **Copy**.

## Step 7 — Save it (safely)
Tell Claude **"ready to save"**. Claude opens a terminal running:
```
python scripts/connect_instagram.py
```
(for an extra account: `python scripts/connect_instagram.py --name <nickname>`)

1. Paste the token when it asks (right-click or Ctrl+V — **it stays invisible, that's normal**) → Enter.
2. Type the ID from Step 6 → Enter.
3. It checks with Instagram and says **Connected @yourname**. Tell Claude **"done"**.

---

## Adding another Instagram account later
Only Steps 1, 4, 6 and 7 — the app and portfolio already exist. In Step 6 use **Add account** again, and in Step 7 give it a nickname with `--name`.

### Good to know
- These tokens don't expire on their own. If you change your Instagram password or remove the app, generate a new one (Step 6) and save it again (Step 7).
- Linking several accounts to one Facebook is normal. The real risk is content: don't post the identical clip on two accounts, and follow each campaign's rules.
