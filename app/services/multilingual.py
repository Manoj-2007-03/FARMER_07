"""Multilingual state management, language intent detection, and translation helpers."""

import asyncio
import json
import re
from typing import Any

import httpx

from app.config import get_settings
from app.database import get_db, now_iso
from app.services.http_pool import get_http_client

_TRANSLATION_CACHE: dict[tuple[str, str], str] = {}

SUPPORTED_LANGUAGES: dict[str, str] = {
    "ta": "Tamil (தமிழ்)",
    "en": "English",
    "te": "Telugu (తెలుగు)",
    "kn": "Kannada (ಕನ್ನಡ)",
    "ml": "Malayalam (മലയാളം)",
    "hi": "Hindi (हिन्दी)",
    "mr": "Marathi (मराठी)",
    "bn": "Bengali (বাংলা)",
    "gu": "Gujarati (ગુજરાતી)",
    "pa": "Punjabi (ਪੰਜਾਬੀ)",
    "or": "Odia (ଓଡ଼ିଆ)",
}

INTERACTIVE_LANG_MAP: dict[str, str] = {
    "translate_english": "en",
    "translate_telugu": "te",
    "translate_kannada": "kn",
    "translate_malayalam": "ml",
    "translate_hindi": "hi",
    "translate_marathi": "mr",
    "translate_bengali": "bn",
    "translate_gujarati": "gu",
    "translate_punjabi": "pa",
    "translate_odia": "or",
}

_LANG_TRIGGERS: dict[str, list[str]] = {
    "en": [
        "english", "in english", "translate to english", "translate into english",
        "english version", "ஆங்கிலம்", "ஆங்கிலத்தில்", "english la",
    ],
    "te": [
        "telugu", "తెలుగు", "in telugu", "translate to telugu", "translate into telugu",
        "telugu version", "தெலுங்கு", "தெலுங்கில்", "telugu la",
    ],
    "kn": [
        "kannada", "kanada", "ಕನ್ನಡ", "in kannada", "translate to kannada", "translate into kannada",
        "kannada version", "கன்னடம்", "கன்னடத்தில்", "kannada la",
    ],
    "ml": [
        "malayalam", "മലയാളം", "in malayalam", "translate to malayalam", "translate into malayalam",
        "malayalam version", "மலையாளம்", "மலையாளத்தில்", "malayalam la",
    ],
    "hi": [
        "hindi", "हिन्दी", "हिंदी", "in hindi", "translate to hindi", "translate into hindi",
        "hindi version", "இந்தி", "இந்தியில்", "hindi la",
    ],
    "mr": [
        "marathi", "मराठी", "in marathi", "translate to marathi", "translate into marathi",
        "marathi version", "மராத்தி", "மராத்தியில்", "marathi la",
    ],
    "bn": [
        "bengali", "bangla", "বাংলা", "in bengali", "translate to bengali", "translate into bengali",
        "bengali version", "வங்காளம்", "பெங்காலி", "bengali la",
    ],
    "gu": [
        "gujarati", "ગુજરાતી", "in gujarati", "translate to gujarati", "translate into gujarati",
        "gujarati version", "குஜராத்தி", "குஜராத்தியில்", "gujarati la",
    ],
    "pa": [
        "punjabi", "ਪੰਜਾਬੀ", "in punjabi", "translate to punjabi", "translate into punjabi",
        "punjabi version", "பஞ்சாபி", "பஞ்சாபியில்", "punjabi la",
    ],
    "or": [
        "odia", "oriya", "ଓଡ଼ିଆ", "in odia", "translate to odia", "translate into odia",
        "odia version", "ஒடியா", "ஒடியாவில்", "odia la",
    ],
    "ta": [
        "tamil", "தமிழ்", "in tamil", "translate to tamil", "தமிழில்", "tamil la",
    ],
}

_PERSISTENT_HINTS = [
    "from now on", "always", "default", "every reply", "all replies",
    "இனி", "இனிமேல்", "எப்போதும்", "ini", "inimel",
]


def parse_language_request(text: str) -> dict[str, Any]:
    """Detect whether the farmer is asking to convert the previous reply or set preference."""
    raw = text.strip()
    lowered = raw.lower()

    # Exact short commands or numbered choices: "1", "English", "తెలుగు", etc.
    matched_lang: str | None = None
    for lang, triggers in _LANG_TRIGGERS.items():
        if lowered in triggers or raw in triggers:
            matched_lang = lang
            break

    # Natural phrasing like "Can you explain this in English?", "Kannada version please", "இதை தெலுங்கில் மாற்றுங்கள்"
    if not matched_lang and len(lowered.split()) <= 10:
        conv_verbs = [
            "translate", "convert", "explain", "version", "show", "reply", "respond",
            "change", "switch", "language", "sollunga", "sollu", "maatrungal", "maathu",
            "சொல்லுங்கள்", "சொல்லு", "மாற்றுங்கள்", "மாத்து", "மொழி", "in ", "into ",
        ]
        if any(v in lowered for v in conv_verbs):
            for lang, triggers in _LANG_TRIGGERS.items():
                # Skip digit triggers in multi-word natural text
                word_triggers = [t for t in triggers if not t.startswith(("1", "2", "3", "4"))]
                if any(t in lowered for t in word_triggers):
                    matched_lang = lang
                    break

    if not matched_lang:
        return {"is_language_request": False, "target_lang": None, "persistent": False}

    is_persistent = any(h in lowered for h in _PERSISTENT_HINTS)
    return {
        "is_language_request": True,
        "target_lang": matched_lang,
        "persistent": is_persistent,
    }


def get_farmer_language_state(farmer_phone: str) -> dict[str, Any]:
    """Load isolated language preference and original last reply for one farmer."""
    with get_db() as conn:
        row = conn.execute(
            "SELECT farmer_phone, preferred_lang, last_payload_type, last_payload_json, last_user_text, last_bot_msg_id "
            "FROM farmer_language_state WHERE farmer_phone = ?",
            (farmer_phone,),
        ).fetchone()
    if not row:
        return {
            "farmer_phone": farmer_phone,
            "preferred_lang": "ta",
            "last_payload_type": None,
            "last_payload": None,
            "last_user_text": "",
            "last_bot_msg_id": "",
        }
    payload = None
    if row["last_payload_json"]:
        try:
            payload = json.loads(row["last_payload_json"])
        except Exception:
            payload = None
    return {
        "farmer_phone": row["farmer_phone"],
        "preferred_lang": row["preferred_lang"] or "ta",
        "last_payload_type": row["last_payload_type"],
        "last_payload": payload,
        "last_user_text": row["last_user_text"] or "",
        "last_bot_msg_id": row["last_bot_msg_id"] or "",
    }


def save_last_reply_for_farmer(
    farmer_phone: str,
    payload_type: str,
    payload: dict[str, Any],
    user_text: str,
    bot_msg_id: str = "",
) -> None:
    """Save the original bot response so multiple language conversions stay faithful."""
    serialized = json.dumps(payload, ensure_ascii=False, default=str)
    ts = now_iso()
    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO farmer_language_state (farmer_phone, preferred_lang, last_payload_type, last_payload_json, last_user_text, last_bot_msg_id, updated_at)
            VALUES (?, 'ta', ?, ?, ?, ?, ?)
            ON CONFLICT(farmer_phone) DO UPDATE SET
                last_payload_type = excluded.last_payload_type,
                last_payload_json = excluded.last_payload_json,
                last_user_text = excluded.last_user_text,
                last_bot_msg_id = excluded.last_bot_msg_id,
                updated_at = excluded.updated_at
            """,
            (farmer_phone, payload_type, serialized, user_text, bot_msg_id, ts),
        )


def update_farmer_bot_msg_id(farmer_phone: str, bot_msg_id: str) -> None:
    if not bot_msg_id:
        return
    with get_db() as conn:
        conn.execute(
            "UPDATE farmer_language_state SET last_bot_msg_id = ?, updated_at = ? WHERE farmer_phone = ?",
            (bot_msg_id, now_iso(), farmer_phone),
        )


def set_farmer_preferred_lang(farmer_phone: str, lang: str) -> None:
    if lang not in SUPPORTED_LANGUAGES:
        return
    ts = now_iso()
    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO farmer_language_state (farmer_phone, preferred_lang, updated_at)
            VALUES (?, ?, ?)
            ON CONFLICT(farmer_phone) DO UPDATE SET
                preferred_lang = excluded.preferred_lang,
                updated_at = excluded.updated_at
            """,
            (farmer_phone, lang, ts),
        )


async def _translate_via_gemini(text: str, target_lang: str) -> str | None:
    settings = get_settings()
    if not settings.gemini_api_key:
        return None
    lang_name = SUPPORTED_LANGUAGES.get(target_lang, target_lang)
    prompt = (
        f"Translate the following formatted agricultural WhatsApp message accurately into natural, farmer-friendly {lang_name}.\n"
        "STRICT RULES:\n"
        "- Preserve ALL emojis, bullet points (•), numbered steps, line spacing, and ━━━━━━━━━━━━━━ dividers.\n"
        "- Preserve WhatsApp single-asterisk *bold* and _italic_ markers (never use **double asterisks**).\n"
        "- Keep ALL numbers, prices (₹), percentages, dates, tracking IDs, and URLs completely unchanged.\n"
        "- Output ONLY the translated message.\n\n"
        f"{text}"
    )
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/{settings.gemini_model}:generateContent"
        f"?key={settings.gemini_api_key}"
    )
    try:
        client = get_http_client(timeout=12.0)
        resp = await client.post(url, json={"contents": [{"parts": [{"text": prompt}]}]})
        resp.raise_for_status()
        return resp.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
    except Exception:
        return None


async def _translate_chunk_mymemory(chunk: str, target_lang: str, client: httpx.AsyncClient) -> str:
    """Translate a single line/chunk (<450 chars) from English into target_lang via MyMemory."""
    stripped = chunk.strip()
    if not stripped or set(stripped) <= {"━", "-", " "}:
        return chunk

    # Preserve leading emoji/bullet/number prefix cleanly
    prefix_match = re.match(r"^((?:[•\-]|\d+\.|[^\w\s₹`/*])\s*)+", chunk)
    prefix = prefix_match.group(0) if prefix_match else ""
    body = chunk[len(prefix):] if prefix else chunk

    # Strip WhatsApp formatting tokens temporarily if the line is wrapped in *...*
    is_bold = body.startswith("*") and body.endswith("*") and body.count("*") == 2
    inner = body[1:-1] if is_bold else body
    if not inner.strip() or not re.search(r"[A-Za-z]", inner):
        return chunk

    cache_key = (target_lang, inner)
    if cache_key in _TRANSLATION_CACHE:
        translated = _TRANSLATION_CACHE[cache_key]
        return f"{prefix}*{translated}*" if is_bold else f"{prefix}{translated}"

    try:
        resp = await client.get(
            "https://api.mymemory.translated.net/get",
            params={"q": inner[:450], "langpair": f"en|{target_lang}"},
        )
        resp.raise_for_status()
        translated = resp.json().get("responseData", {}).get("translatedText") or inner
        translated = translated.strip()
        if len(_TRANSLATION_CACHE) < 3000:
            _TRANSLATION_CACHE[cache_key] = translated
        if is_bold:
            translated = f"*{translated}*"
        return f"{prefix}{translated}"
    except Exception:
        return chunk


async def translate_formatted_message(english_card: str, target_lang: str) -> str:
    """Translate a formatted English WhatsApp card into the requested Indian language."""
    if target_lang == "en":
        return english_card

    gemini_out = await _translate_via_gemini(english_card, target_lang)
    if gemini_out:
        return gemini_out

    lines = english_card.splitlines()
    sem = asyncio.Semaphore(12)
    client = get_http_client(timeout=12.0)

    async def _bounded(line: str) -> str:
        async with sem:
            return await _translate_chunk_mymemory(line, target_lang, client)

    translated_lines = await asyncio.gather(*(_bounded(line) for line in lines))
    return "\n".join(translated_lines)
