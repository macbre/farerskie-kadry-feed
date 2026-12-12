# py-facebook-feed
[![Update RSS feeds](https://github.com/macbre/farerskie-kadry-feed/actions/workflows/update-rss.yml/badge.svg)](https://github.com/macbre/farerskie-kadry-feed/actions/workflows/update-rss.yml)

## Install

```
python3 -m venv env. env/bin/activate
. env/bin/activate
pip install -r requirements.txt
python main.py
```

## Access token

The easiest way to get the Facebook Page / Instagram Feed is via Graph API. The hard part is getting the token. Instead, you can create a **System User token** in [Meta Business Suite](https://business.facebook.com/settings) - it doesn't expire.
 
1. **Put the assets in a Business Portfolio**. In Business Settings (https://business.facebook.com/settings), add your Page under Accounts → Pages, and your Instagram account under Accounts → Instagram accounts. The Instagram account must be a professional (Business or Creator) account linked to the page.
2. **Connect your app**. Under Accounts → Apps, add your app (the one whose ID is FB_APP_ID). It still needs the Page and Instagram use cases from the previous step.
3. **Create a system user**. Go to Users → System users → Add, with the Admin role.
4. **Give it the assets**. Click Assign assets, then grant the page and the Instagram account with full control, or at least content access.
5. **Generate the token**. Click Generate new token. Pick your app, set expiration to Never, and tick pages_show_list, pages_read_engagement, instagram_basic and business_management.
6. Put that token in .env as `FB_TOKEN`.

* [Access token debug tool](https://developers.facebook.com/tools/debug/accesstoken/)
