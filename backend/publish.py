"""Posting to social platforms. Telegram works now. The others need each
platform's developer approval, so they are placeholders you can fill in later."""
import os

import httpx

PLATFORMS = {
    "telegram": "Telegram channel",
    "youtube": "YouTube",
    "instagram": "Instagram",
    "facebook": "Facebook page",
    "x": "X (Twitter)",
}

NOT_CONNECTED = (
    "Not connected yet. Download the image/video from this page and post it by hand. "
    "Direct posting needs this platform's developer approval."
)


def _telegram(text: str, title: str, image_path: str):
    token = os.getenv("TELEGRAM_BOT_TOKEN", "")
    chat = os.getenv("TELEGRAM_CHAT_ID", "")
    if not token or not chat:
        return False, "Add TELEGRAM_BOT_TOKEN and TELEGRAM_CHAT_ID to .env"
    base = f"https://api.telegram.org/bot{token}"
    try:
        with httpx.Client(timeout=60) as c:
            if image_path and os.path.exists(image_path):
                with open(image_path, "rb") as f:
                    r = c.post(base + "/sendPhoto",
                               data={"chat_id": chat, "caption": (title or "")[:1000]},
                               files={"photo": f})
                if not r.is_success:
                    return False, "Telegram rejected the image: " + r.text[:200]
            r = c.post(base + "/sendMessage",
                       data={"chat_id": chat, "text": text[:4000],
                             "disable_web_page_preview": "true"})
        if r.is_success:
            return True, "Posted"
        return False, "Telegram rejected the message: " + r.text[:200]
    except Exception:
        return False, "Could not reach Telegram (network error)"


def publish(platforms, text, title, image_path):
    results = []
    for p in platforms:
        if p == "telegram":
            ok, msg = _telegram(text, title, image_path)
        else:
            ok, msg = False, NOT_CONNECTED
        results.append({"platform": PLATFORMS.get(p, p), "ok": ok, "message": msg})
    return results
