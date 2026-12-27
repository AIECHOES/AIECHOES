"""Writes the post, poster lines and video slides from VERIFIED scheme facts only."""
import json
import os
import re

import httpx

LANGUAGES = {
    "hi": "Hindi (हिन्दी)",
    "en": "English",
    "mai": "Maithili (मैथिली)",
    "bho": "Bhojpuri (भोजपुरी)",
    "mag": "Magahi (मगही)",
    "ur": "Urdu (اردو)",
}
RTL = {"ur"}

DISCLAIMER_EN = (
    "AI ECHOES is an independent information channel, not a government website. "
    "Rules can change; verify on the official department or portal before applying."
)

SYSTEM = (
    "You write public-information content for AI ECHOES, an independent channel that "
    "explains government schemes. Rules: use ONLY the facts in the JSON; never add "
    "amounts, dates, eligibility rules or links that are not there; anything under "
    "not_confirmed must not be stated as fact; never promise approval, payments or "
    "benefits; keep every number and date exactly as given; never claim to be a "
    "government channel. Write for farmers and rural readers: short sentences, "
    "everyday words. Return ONLY valid JSON, no markdown fences."
)


def _facts(s: dict) -> dict:
    return {
        "name": s["name"],
        "status": s["status"],
        "summary": s["summary"],
        "eligibility": s["eligibility"],
        "benefits": s["benefits"],
        "farmer_premium": s["premium"],
        "dates": s["dates"],
        "how_to_apply": s["how_to_apply"],
        "documents": s["documents"],
        "not_confirmed": s["not_confirmed"],
        "apply_link": s["apply_url"],
        "last_checked": s["last_checked"],
    }


def _fallback_en(s: dict) -> dict:
    q = s["quick"]
    return {
        "post_text": s["name"] + "\n\n" + "\n".join(q),
        "poster_title": s["name"][:60],
        "poster_points": q,
        "slides": [{"title": s["name"], "text": s["summary"][:110]}]
        + [{"title": "", "text": line[:110]} for line in q]
        + [{"title": "Check before you apply", "text": "Verify on the official portal: " + s["apply_url"]}],
        "hashtags": ["#PMFBY", "#CropInsurance", "#Bihar", "#Farmers"],
        "disclaimer": DISCLAIMER_EN,
    }


def generate(s: dict, lang: str) -> dict:
    key = os.getenv("ANTHROPIC_API_KEY", "").strip()
    if not key:
        if lang == "en":
            return _fallback_en(s)
        raise ValueError("Add ANTHROPIC_API_KEY to your .env file to write in this language. "
                         "English works without it.")
    name = LANGUAGES.get(lang, "English")
    user = (
        f"Write in {name}.\nReturn a JSON object with these keys:\n"
        "post_text: social media post, max 700 characters, plain text, no hashtags\n"
        "poster_title: max 60 characters\n"
        "poster_points: list of 4 or 5 short lines (max 70 characters each) covering who can apply, "
        "what it gives, what the farmer pays, the last date, where to apply\n"
        "slides: list of 5 or 6 objects {\"title\": ..., \"text\": ...} for a 25-second video "
        "(text max 110 characters); first slide introduces the scheme; last slide tells viewers to verify "
        "on the official portal\n"
        "hashtags: list of 4 to 6 hashtags\n"
        f"disclaimer: one sentence in {name}: AI ECHOES is an independent information channel, not a "
        "government website; rules can change; verify on the official department or portal before applying.\n\n"
        "FACTS:\n" + json.dumps(_facts(s), ensure_ascii=False)
    )
    r = httpx.post(
        "https://api.anthropic.com/v1/messages",
        headers={"x-api-key": key, "anthropic-version": "2023-06-01", "content-type": "application/json"},
        json={"model": os.getenv("ANTHROPIC_MODEL", "claude-sonnet-5-5"), "max_tokens": 2500,
              "system": SYSTEM, "messages": [{"role": "user", "content": user}]},
        timeout=120,
    )
    r.raise_for_status()
    text = "".join(b.get("text", "") for b in r.json()["content"] if b.get("type") == "text")
    text = re.sub(r"^```(?:json)?|```$", "", text.strip(), flags=re.M).strip()
    out = json.loads(text)
    for k in ("post_text", "poster_title", "poster_points", "slides", "hashtags", "disclaimer"):
        if k not in out:
            raise ValueError(f"The AI reply was missing '{k}'. Try again.")
    return out
