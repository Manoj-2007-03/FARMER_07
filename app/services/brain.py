"""The Shared 'Brain' connecting both Door 1 (Dial IVR) and Door 2 (WhatsApp Bot)."""

import asyncio
import hashlib
import hmac
import json
import re
import time
from typing import Any

from app.config import get_settings
from app.data.sample_data import GOVERNMENT_SCHEMES, MARKET_PRICES, WEATHER_DATA
from app.database import get_db, next_tracking_id, now_iso
from app.services.agri_knowledge import (
    extract_crop_from_text,
    generate_intelligent_agri_reply,
    try_simple_fast_reply,
)
from app.services.agri_prompt import BILINGUAL_FORMAT_SUFFIX, MASTER_SYSTEM_PROMPT
from app.services.agri_rag import format_rag_prompt_block, retrieve_agri_context
from app.services.disease_risk import assess_weather_disease_risk
from app.services.farmer_profile import (
    extract_and_save_profile_hints,
    format_profile_context,
    get_farmer_profile,
    record_farmer_issue,
)
from app.services.http_pool import get_http_client
from app.services.mandi_intel import (
    MULTILINGUAL_COMMODITY_ALIASES,
    get_mandi_context,
    parse_mandi_query,
    run_mandi_intelligence,
)
from app.services.market_live import (
    LIVE_TN_MARKET_SLUGS,
    fetch_live_agmarknet_prices,
    fetch_live_tn_vegetable_prices,
)
from app.services.perf import inc_counter, record_metric
from app.services.weather_live import DISTRICT_COORDS, fetch_live_weather


DISTRICT_ALIASES: dict[str, list[str]] = {
    "madurai": ["madurai", "மதுரை"],
    "thanjavur": ["thanjavur", "tanjore", "தஞ்சாவூர்", "தஞ்சை"],
    "coimbatore": ["coimbatore", "kovai", "கோயம்புத்தூர்", "கோவை"],
    "salem": ["salem", "சேலம்"],
    "trichy": ["trichy", "tiruchirappalli", "திருச்சி"],
    "chennai": ["chennai", "சென்னை"],
    "tenkasi": ["tenkasi", "thenkasi", "தென்காசி"],
    "tirunelveli": ["tirunelveli", "nellai", "திருநெல்வேலி", "நெல்லை"],
    "erode": ["erode", "ஈரோடு"],
    "dindigul": ["dindigul", "oddanchatram", "திண்டுக்கல்", "ஒட்டன்சத்திரம்"],
    "vellore": ["vellore", "வேலூர்"],
    "thoothukudi": ["thoothukudi", "tuticorin", "தூத்துக்குடி"],
    "kanyakumari": ["kanyakumari", "nagercoil", "கன்னியாகுமரி", "நாகர்கோவில்"],
    "tiruppur": ["tiruppur", "tirupur", "திருப்பூர்"],
    "pollachi": ["pollachi", "பொள்ளாச்சி"],
    "karur": ["karur", "கரூர்"],
    "namakkal": ["namakkal", "நாமக்கல்"],
    "krishnagiri": ["krishnagiri", "hosur", "கிருஷ்ணகிரி"],
    "dharmapuri": ["dharmapuri", "தர்மபுரி"],
    "ramanathapuram": ["ramanathapuram", "ramnad", "ராமநாதபுரம்"],
    "sivaganga": ["sivaganga", "karaikudi", "சிவகங்கை"],
    "virudhunagar": ["virudhunagar", "sivakasi", "விருதுநகர்"],
    "cuddalore": ["cuddalore", "கடலூர்"],
    "villupuram": ["villupuram", "viluppuram", "விழுப்புரம்"],
    "kanchipuram": ["kanchipuram", "kancheepuram", "காஞ்சிபுரம்"],
    "tiruvannamalai": ["tiruvannamalai", "thiruvannamalai", "திருவண்ணாமலை"],
    "nagapattinam": ["nagapattinam", "நாகப்பட்டினம்"],
    "pudukkottai": ["pudukkottai", "புதுக்கோட்டை"],
    "theni": ["theni", "தேனி"],
    "nilgiris": ["nilgiris", "ooty", "udhagamandalam", "நீலகிரி", "ஊட்டி"],
    "ariyalur": ["ariyalur", "அரியலூர்"],
    "perambalur": ["perambalur", "பெரம்பலூர்"],
    "chengalpattu": ["chengalpattu", "செங்கல்பட்டு"],
    "ranipet": ["ranipet", "ராணிப்பேட்டை"],
    "kallakurichi": ["kallakurichi", "கள்ளக்குறிச்சி"],
    "mayiladuthurai": ["mayiladuthurai", "மயிலாடுதுறை"],
    "tirupattur": ["tirupattur", "திருப்பத்தூர்"],
    "tiruvallur": ["tiruvallur", "thiruvallur", "திருவள்ளூர்"],
    "tiruvarur": ["tiruvarur", "thiruvarur", "திருவாரூர்"],
}

CROP_ALIASES = {
    "tomato": ["tomato", "tomoto", "thakkali", "தக்காளி"],
    "paddy": ["paddy", "rice", "nel", "nellu", "nelluku", "நெல்", "அரிசி"],
    "onion": ["onion", "vengayam", "வெங்காயம்"],
    "banana": ["banana", "vazhai", "வாழை"],
    "turmeric": ["turmeric", "manjal", "மஞ்சள்"],
}

_NON_PRICE_HEALTH_OR_GROWTH_HINTS = [
    "yellow", "spot", "leaf", "leaves", "pest", "worm", "fertilizer", "urea", "soil",
    "water", "irrigat", "grow", "growing", "plant", "cultivat", "seed", "disease",
    "மஞ்சள்", "இலை", "பூச்சி", "உரம்", "மண்", "தண்ணீர்", "வளர", "சாகுபடி",
    "podanum", "valarala", "poochi", "uram", "thanni", "enna payir",
]


def _matches_alias(lowered: str, alias: str) -> bool:
    if alias.isascii():
        return bool(re.search(rf"\b{re.escape(alias)}\b", lowered))
    return alias in lowered


def detect_district(text: str, default: str = "madurai") -> str:
    lowered = text.lower()
    for key, aliases in DISTRICT_ALIASES.items():
        if any(_matches_alias(lowered, alias) for alias in aliases):
            return key
    return default


def extract_location_query(text: str, default: str = "madurai") -> str:
    """Extract requested district/town; geocode unknown places instead of silently falling back."""
    lowered = text.lower().strip()
    for key, aliases in DISTRICT_ALIASES.items():
        if any(_matches_alias(lowered, alias) for alias in aliases):
            return key

    # Try extracting place name from natural phrasing like "weather in Pune, Maharashtra" or "Guntur rain"
    m_prep = re.search(
        r"\b(?:weather|rain|forecast|climate|temperature|mazhai)\s+(?:in|at|for|of|near)\s+([a-zA-Z,\s]{2,45})",
        text,
        re.IGNORECASE,
    )
    if m_prep:
        raw_place = m_prep.group(1).split(",")[0]
        candidate = re.sub(r"\b(today|tomorrow|next\s+\d+\s+days|5\s+days|now|please)\b", "", raw_place, flags=re.IGNORECASE).strip(" ?.,!")
        if candidate:
            return candidate

    m_prefix = re.search(r"^\s*([a-zA-Z]{3,25})\s+(?:weather|rain|mazhai|forecast)\b", text, re.IGNORECASE)
    if m_prefix:
        word = m_prefix.group(1).strip().lower()
        if word not in {"today", "tomorrow", "current", "live", "local", "what", "how"}:
            return m_prefix.group(1).strip()

    return default


def detect_crop(text: str, default: str = "tomato") -> str:
    lowered = text.lower()
    for key, aliases in CROP_ALIASES.items():
        if any(_matches_alias(lowered, alias) for alias in aliases):
            return key
    return default


def detect_intent(text: str) -> str:
    lowered = text.lower().strip()
    if any(k in lowered for k in ["fh-2026-", "complaint status", "track complaint", "புகார் எண்", "புகார் நிலை"]):
        return "complaint_status"
    if any(k in lowered for k in [
        "fake", "complaint", "report fake", "cheat", "grievance",
        "pugar", "pukar", "போலி", "புகார்", "பூகார்", "தண்ணீர் வரவில்லை", "தன்னிர் வரவெல்லை",
    ]):
        return "complaint_register"
    if any(k in lowered for k in ["alert", "notify", "subscribe", "அறிவிப்பு", "எச்சரிக்கை"]):
        return "price_alert_subscribe"
    if any(k in lowered for k in ["rain", "weather", "mazhai", "storm", "forecast", "temperature", "மழை", "வானிலை", "புயல்"]):
        return "weather"
    if any(k in lowered for k in [
        "price", "prize", "rate", "mandi", "vilai", "evlo", "koyambedu", "uzhavar sandhai",
        "விலை", "சந்தை", "மார்க்கெட்", "எவ்வளவு", "मंडी", "भाव", "दाम", "ధర", "ಬೆಲೆ", "വില",
    ]):
        return "market_price"
    if any(k in lowered for k in ["compare", "highest", "yesterday", "last week", "last month"]):
        if any(_matches_alias(lowered, a) for aliases in MULTILINGUAL_COMMODITY_ALIASES.values() for a in aliases) or "mandi" in lowered or "market" in lowered:
            return "market_price"
    if "market" in lowered and not any(h in lowered for h in _NON_PRICE_HEALTH_OR_GROWTH_HINTS):
        return "market_price"
    if any(k in lowered for k in [
        "scheme", "kisan", "pm-kisan", "pmfby", "kcc", "credit card", "subsidy", "insurance",
        "திட்டம்", "மானியம்", "காப்பீடு", "கிசான்",
    ]):
        return "scheme"
    tokens = re.findall(r"[\w\u0b80-\u0bff]+", lowered)
    if len(tokens) <= 3 and any(_matches_alias(lowered, alias) for aliases in MULTILINGUAL_COMMODITY_ALIASES.values() for alias in aliases):
        if not any(h in lowered for h in _NON_PRICE_HEALTH_OR_GROWTH_HINTS):
            return "market_price"
    return "ai_advisor"


async def get_weather_response(
    location: str = "madurai",
    crop: str | None = None,
    growth_stage: str | None = None,
) -> dict[str, Any]:
    resolved_loc = extract_location_query(location, default=location)
    w = await fetch_live_weather(resolved_loc)
    reply_ta = f"{w['district_ta']} வானிலை: {w['today_ta']} ஆலோசனை: {w['action_ta']}"
    reply_en = f"{w['district_en']} Weather: {w['today_en']} Action: {w['action_en']}"
    disease_risk = assess_weather_disease_risk(w, crop=crop, growth_stage=growth_stage)
    if disease_risk:
        reply_ta += f"\n\n{disease_risk['message_ta']}"
        reply_en += f"\n\n{disease_risk['message_en']}"
    out: dict[str, Any] = {
        "intent": "weather",
        "district": w["district_en"],
        "live": w.get("live", False),
        "alert_level": w["alert_level"],
        "source": w.get("source", "Live Weather Unavailable"),
        "reply_ta": reply_ta,
        "reply_en": reply_en,
        "data": w,
    }
    if disease_risk:
        out["disease_risk"] = disease_risk
    return out


async def get_market_price_response(crop: str = "tomato", farmer_phone: str = "") -> dict[str, Any]:
    parsed = parse_mandi_query(crop, farmer_phone=farmer_phone)
    lowered = crop.lower()

    # Preserve 18-crop live market overview when user asks for a market's general rates (e.g., "Koyambedu Market price")
    if (
        len(parsed["markets"]) == 1
        and not parsed["commodity"]
        and not parsed["ambiguous_hint"]
        and not parsed["is_compare"]
        and not parsed["is_best"]
        and not parsed["is_historical"]
        and parsed["markets"][0] in LIVE_TN_MARKET_SLUGS
    ):
        market_slug = parsed["markets"][0]
        live_tn = await fetch_live_tn_vegetable_prices(crop, crop_hint=None, market_slug=market_slug)
        if live_tn.get("live") and live_tn.get("mode") == "market_overview":
            timestamp = now_iso()
            today_str = timestamp[:10]
            rows = live_tn["items"]
            lines_ta = [f"• {r['name']}: மொத்த விலை {r['wholesale']}/{r['unit']} | சில்லறை {r['retail']}" for r in rows]
            lines_en = [f"• {r['name']}: Wholesale {r['wholesale']}/{r['unit']} | Retail {r['retail']}" for r in rows]
            return {
                "intent": "market_price",
                "live": True,
                "source": "Live Market Feed",
                "crop": rows[0]["name"],
                "best_market": {"market_en": live_tn["market_en"], "price": rows[0]["wholesale_num"]},
                "updated_at": timestamp,
                "reply_ta": f"இன்றைய {live_tn['market_ta']} நேரடி காய்கறி விலைகள் ({today_str}):\n" + "\n".join(lines_ta),
                "reply_en": f"Live {live_tn['market_en']} prices today ({today_str}, IST):\n" + "\n".join(lines_en),
                "data": live_tn,
            }

    return await run_mandi_intelligence(crop, farmer_phone=farmer_phone)


def get_scheme_response(query: str = "") -> dict[str, Any]:
    lowered = query.lower()
    if any(k in lowered for k in ["insurance", "pmfby", "காப்பீடு", "பயிர் காப்பீடு"]):
        key = "pmfby"
    elif any(k in lowered for k in ["kcc", "credit card", "loan", "கடன்", "கிரெடிட்"]):
        key = "kcc"
    elif any(k in lowered for k in ["drip", "micro", "sprinkler", "pmksy", "சொட்டு நீர்", "நுண்ணீர்"]):
        key = "drip_subsidy"
    else:
        key = "pm_kisan"

    s = GOVERNMENT_SCHEMES[key]
    reply_ta = (
        f"திட்டம்: {s['name_ta']}\n"
        f"பலன்: {s['benefit_ta']}\n"
        f"தகுதி: {s['eligibility_ta']}\n"
        f"விண்ணப்பிக்கும் முறை: {s['how_to_apply_ta']}\n"
        "குறிப்பு: தகுதி மற்றும் ஒப்புதல் அரசு விதிமுறைகள் மற்றும் ஆவண சரிபார்ப்பைப் பொறுத்தது."
    )
    reply_en = (
        f"Scheme: {s['name_en']}\n"
        f"Benefit: {s['benefit_en']}\n"
        f"Eligibility: {s['eligibility_en']}\n"
        f"How to Apply: {s['how_to_apply_en']}\n"
        "Note: Eligibility and approval depend on official portal norms and document verification."
    )
    return {
        "intent": "scheme",
        "scheme_id": key,
        "reply_ta": reply_ta,
        "reply_en": reply_en,
        "data": s,
    }


_BG_TASKS: set[asyncio.Task[Any]] = set()


async def _forward_complaint_to_admin(payload: dict[str, Any]) -> None:
    """Best-effort non-blocking forward of WhatsApp complaints to the Admin Dashboard."""
    settings = get_settings()
    raw_url = (settings.admin_dashboard_webhook_url or "").strip().rstrip("/")
    if not raw_url:
        print("[dashboard-forward] SKIPPED: ADMIN_DASHBOARD_WEBHOOK_URL is empty", flush=True)
        return
    url = raw_url if raw_url.endswith("/api/integrations/whatsapp/complaints") else f"{raw_url}/api/integrations/whatsapp/complaints"

    secret = (settings.admin_dashboard_webhook_secret or "").strip()
    raw = json.dumps(payload, separators=(",", ":"))
    sig = hmac.new(
        secret.encode("utf-8"),
        raw.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    client = get_http_client()
    for attempt in range(3):
        try:
            resp = await client.post(
                url,
                content=raw,
                headers={"Content-Type": "application/json", "X-Webhook-Signature": sig},
                timeout=60.0,
            )
            print(f"[dashboard-forward] {payload.get('complaint_id')} -> {resp.status_code} {resp.text[:200]}", flush=True)
            if resp.status_code < 500:
                return
        except Exception as exc:
            print(f"[dashboard-forward] attempt={attempt + 1} FAILED {payload.get('complaint_id')}: {exc!r}", flush=True)
        if attempt < 2:
            await asyncio.sleep(3.0 * (attempt + 1))

def register_complaint(
    channel: str,
    farmer_phone: str,
    district: str,
    category: str,
    description: str,
) -> dict[str, Any]:
    created_at = now_iso()
    with get_db() as conn:
        tracking_id = next_tracking_id(conn)
        conn.execute(
            """
            INSERT INTO complaints (tracking_id, channel, farmer_phone, district, category, description, status, created_at)
            VALUES (?, ?, ?, ?, ?, ?, 'Registered', ?)
            """,
            (tracking_id, channel, farmer_phone, district, category, description, created_at),
        )
    try:
        loop = asyncio.get_running_loop()
        task = loop.create_task(
            _forward_complaint_to_admin(
                {
                    "complaint_id": tracking_id,
                    "farmer_name": "WhatsApp Farmer",
                    "phone_number": farmer_phone,
                    "category": category,
                    "description": description,
                    "district": district,
                    "village": "Not Specified",
                    "submitted_at": created_at,
                }
            )
        )
        _BG_TASKS.add(task)
        task.add_done_callback(_BG_TASKS.discard)
    except RuntimeError:
        pass
    reply_ta = (
        f"உங்கள் புகார் பதிவு செய்யப்பட்டது. புகார் எண்: {tracking_id}. "
        f"வகை: {category}. எங்கள் குழு 24 மணி நேரத்தில் சரிபார்த்து தொடர்பு கொள்ளும்."
    )
    reply_en = (
        f"Your complaint is registered. Tracking ID: {tracking_id}. "
        f"Category: {category}. Our team will verify and follow up within 24 hours."
    )
    return {
        "intent": "complaint_register",
        "tracking_id": tracking_id,
        "status": "Registered",
        "reply_ta": reply_ta,
        "reply_en": reply_en,
    }


def get_complaint_status(tracking_id: str) -> dict[str, Any]:
    clean_id = tracking_id.strip().upper()
    with get_db() as conn:
        row = conn.execute(
            "SELECT tracking_id, category, district, status, created_at FROM complaints WHERE tracking_id = ?",
            (clean_id,),
        ).fetchone()
    if not row:
        return {
            "intent": "complaint_status",
            "found": False,
            "reply_ta": f"புகார் எண் {clean_id} காணப்படவில்லை. சரியான எண்ணைச் சரிபார்க்கவும்.",
            "reply_en": f"Complaint {clean_id} was not found. Please check the tracking ID.",
        }
    return {
        "intent": "complaint_status",
        "found": True,
        "tracking_id": row["tracking_id"],
        "status": row["status"],
        "reply_ta": f"புகார் எண் {row['tracking_id']} ({row['category']}, {row['district']}) தற்போதைய நிலை: {row['status']}.",
        "reply_en": f"Complaint {row['tracking_id']} ({row['category']}, {row['district']}) current status: {row['status']}.",
    }


def subscribe_price_alert(
    farmer_phone: str,
    district: str,
    crop: str,
    target_price_per_kg: float,
    channel: str = "whatsapp",
) -> dict[str, Any]:
    crop_key = detect_crop(crop)
    district_key = detect_district(district)
    crop_en = MARKET_PRICES[crop_key]["crop_en"]
    crop_ta = MARKET_PRICES[crop_key]["crop_ta"]
    dist_en = WEATHER_DATA.get(district_key, {}).get("district_en") or DISTRICT_COORDS.get(district_key, (0, 0, district_key.title(), district_key))[2]
    dist_ta = WEATHER_DATA.get(district_key, {}).get("district_ta") or DISTRICT_COORDS.get(district_key, (0, 0, district_key.title(), district_key))[3]

    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO price_alert_subscriptions (farmer_phone, district, crop, target_price_per_kg, channel, active, created_at)
            VALUES (?, ?, ?, ?, ?, 1, ?)
            ON CONFLICT(farmer_phone, district, crop) DO UPDATE SET
                target_price_per_kg = excluded.target_price_per_kg,
                active = 1
            """,
            (farmer_phone, dist_en, crop_en, target_price_per_kg, channel, now_iso()),
        )

    reply_ta = f"{dist_ta} பகுதியில் {crop_ta} விலை ₹{target_price_per_kg:.0f}/கிலோ தாண்டும்போது உங்களுக்கு உடனடி தகவல் அனுப்பப்படும்."
    reply_en = f"Price alert active: We will notify you when {crop_en} in {dist_en} crosses ₹{target_price_per_kg:.0f}/kg."
    return {
        "intent": "price_alert_subscribe",
        "crop": crop_en,
        "district": dist_en,
        "target_price_per_kg": target_price_per_kg,
        "reply_ta": reply_ta,
        "reply_en": reply_en,
    }


def _get_farmer_history(farmer_phone: str, limit: int = 3) -> list[dict[str, Any]]:
    """Fetch compact recent conversation turns strictly isolated to this farmer_phone."""
    t0 = time.perf_counter()
    with get_db() as conn:
        rows = conn.execute(
            """
            SELECT intent, user_input, reply_en
            FROM interaction_logs
            WHERE farmer_phone = ?
            ORDER BY id DESC
            LIMIT ?
            """,
            (farmer_phone, limit),
        ).fetchall()
    record_metric("db_query_ms", (time.perf_counter() - t0) * 1000.0)
    return [dict(r) for r in rows]


def _classify_ai_complexity(text: str) -> str:
    lowered = text.lower()
    if any(k in lowered for k in ["yellow", "spot", "curl", "wilt", "pest", "disease", "acre", "what crop", "which crop", "sick", "fever"]):
        return "complex"
    return "fast"


async def _ask_gemini_advisor(
    question: str,
    district: str,
    history: list[dict[str, Any]] | None = None,
    profile: dict[str, Any] | None = None,
) -> dict[str, str] | None:
    settings = get_settings()
    if not settings.gemini_api_key:
        return None

    # Compact context summary: active crop + farmer profile + up to 5 truncated turns
    known_crop = extract_crop_from_text(question) or (profile or {}).get("current_crops")
    history_lines = []
    for turn in reversed(history or []):
        if not known_crop:
            known_crop = extract_crop_from_text(f"{turn['user_input']} {turn['reply_en']}")
        short_reply = turn["reply_en"][:160].replace("\n", " ")
        history_lines.append(f"Farmer: {turn['user_input'][:140]} -> Assistant: {short_reply}")
    history_block = "\n".join(history_lines)

    profile_block = format_profile_context(profile or {})
    rag_snippets = retrieve_agri_context(question, active_crop=str(known_crop or ""), top_k=2)
    rag_block = format_rag_prompt_block(rag_snippets)

    complexity = _classify_ai_complexity(question)
    context_meta = f"Location: {district}." + (f" Active crop: {known_crop}." if known_crop else "")
    prompt = (
        f"{context_meta}\n"
        + (f"Farmer profile: {profile_block}\n" if profile_block else "")
        + (f"{rag_block}\n\n" if rag_block else "")
        + (f"Recent turns:\n{history_block}\n\n" if history_block else "")
        + f"Farmer: {question}\n"
        + BILINGUAL_FORMAT_SUFFIX
    )
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/{settings.gemini_model}:streamGenerateContent"
        f"?alt=sse"
    )
    headers = {"x-goog-api-key": settings.gemini_api_key, "Content-Type": "application/json"}
    body: dict[str, Any] = {
        "system_instruction": {"parts": [{"text": MASTER_SYSTEM_PROMPT}]},
        "contents": [{"parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.3, "maxOutputTokens": 550},
    }
    if complexity == "fast" and "2.5" in settings.gemini_model:
        body["generationConfig"]["thinkingConfig"] = {"thinkingBudget": 0}

    t_start = time.perf_counter()
    first_token_recorded = False
    chunks: list[str] = []
    try:
        client = get_http_client(timeout=12.0)
        async with client.stream("POST", url, headers=headers, json=body) as resp:
            resp.raise_for_status()
            async for line in resp.aiter_lines():
                if not line.startswith("data: "):
                    continue
                raw_json = line[6:].strip()
                if not raw_json or raw_json == "[DONE]":
                    continue
                try:
                    event = json.loads(raw_json)
                    parts = event["candidates"][0]["content"]["parts"]
                    piece = "".join(p.get("text", "") for p in parts)
                    if piece:
                        if not first_token_recorded:
                            record_metric("ai_ttft_ms", (time.perf_counter() - t_start) * 1000.0)
                            first_token_recorded = True
                        chunks.append(piece)
                except Exception:
                    continue
        text = "".join(chunks).strip()
        if not text:
            return None
        record_metric("ai_completion_ms", (time.perf_counter() - t_start) * 1000.0)
        ta_match = re.search(r"TAMIL:\s*(.+?)(?=ENGLISH:|$)", text, re.DOTALL | re.IGNORECASE)
        en_match = re.search(r"ENGLISH:\s*(.+)$", text, re.DOTALL | re.IGNORECASE)
        if ta_match and en_match:
            return {"reply_ta": ta_match.group(1).strip(), "reply_en": en_match.group(1).strip()}
        return {"reply_ta": text, "reply_en": text}
    except Exception:
        return None


def _log_interaction(
    channel: str,
    farmer_phone: str,
    intent: str,
    user_input: str,
    reply_ta: str,
    reply_en: str,
) -> None:
    t0 = time.perf_counter()
    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO interaction_logs (channel, farmer_phone, intent, user_input, reply_ta, reply_en, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (channel, farmer_phone, intent, user_input, reply_ta, reply_en, now_iso()),
        )
    record_metric("db_query_ms", (time.perf_counter() - t0) * 1000.0)


async def handle_query(
    text: str,
    channel: str = "whatsapp",
    farmer_phone: str = "+91-9876543210",
    district: str = "madurai",
) -> dict[str, Any]:
    """Unified query router used by both Dial IVR and WhatsApp Bot."""
    t_total = time.perf_counter()
    inc_counter("requests")
    intent = detect_intent(text)
    if intent == "ai_advisor" and farmer_phone:
        lowered_t = text.lower()
        if (
            len(lowered_t.split()) <= 7
            and not any(h in lowered_t for h in _NON_PRICE_HEALTH_OR_GROWTH_HINTS)
            and any(k in lowered_t for k in ["what about", "how about", "compare", "and in", "என்ன", "ஒப்பிடு"])
            and get_mandi_context(farmer_phone)
        ):
            intent = "market_price"
    detected_loc = extract_location_query(text, default=district)

    if intent == "weather":
        t_ext = time.perf_counter()
        profile = get_farmer_profile(farmer_phone) if farmer_phone else {}
        crop_hint = extract_crop_from_text(text) or profile.get("current_crops")
        result = await get_weather_response(
            detected_loc,
            crop=crop_hint,
            growth_stage=profile.get("cultivation_stage"),
        )
        record_metric("external_api_ms", (time.perf_counter() - t_ext) * 1000.0)
    elif intent == "market_price":
        t_ext = time.perf_counter()
        result = await get_market_price_response(text, farmer_phone=farmer_phone)
        record_metric("external_api_ms", (time.perf_counter() - t_ext) * 1000.0)
    elif intent == "scheme":
        result = get_scheme_response(text)
    elif intent == "complaint_status":
        match = re.search(r"FH-\d{4}-\d{4}", text.upper())
        if match:
            result = get_complaint_status(match.group(0))
        else:
            result = {
                "intent": "complaint_status",
                "reply_ta": "உங்கள் புகார் எண்ணை (எ.கா: FH-2026-0001) பதிவிடவும்.",
                "reply_en": "Please share your tracking ID (e.g., FH-2026-0001) to check status.",
            }
    elif intent == "complaint_register":
        dist_label = (
            WEATHER_DATA[detected_loc]["district_en"]
            if detected_loc in WEATHER_DATA
            else DISTRICT_COORDS.get(detected_loc, (0, 0, detected_loc.title(), detected_loc))[2]
        )
        result = register_complaint(
            channel=channel,
            farmer_phone=farmer_phone,
            district=dist_label,
            category="Fake Seed / Fertilizer" if any(k in text.lower() for k in ["seed", "fertilizer", "விதை", "உரம்"]) else "General Grievance",
            description=text,
        )
    elif intent == "price_alert_subscribe":
        price_match = re.search(r"(\d+)", text)
        target = float(price_match.group(1)) if price_match else 35.0
        result = subscribe_price_alert(
            farmer_phone=farmer_phone,
            district=detected_loc,
            crop=detect_crop(text),
            target_price_per_kg=target,
            channel=channel,
        )
    else:
        # Fast-path for simple greetings & common agricultural definitions (zero AI latency)
        simple_hit = try_simple_fast_reply(text)
        if simple_hit:
            inc_counter("simple_fast_hits")
            result = {
                "intent": "ai_advisor",
                "reply_ta": simple_hit["reply_ta"],
                "reply_en": simple_hit["reply_en"],
            }
        else:
            history = _get_farmer_history(farmer_phone, limit=5)
            profile = extract_and_save_profile_hints(farmer_phone, text, detected_loc)
            gemini_reply = await _ask_gemini_advisor(text, detected_loc, history=history, profile=profile)
            if gemini_reply:
                result = {
                    "intent": "ai_advisor",
                    "reply_ta": gemini_reply["reply_ta"],
                    "reply_en": gemini_reply["reply_en"],
                }
            else:
                agri_reply = generate_intelligent_agri_reply(text, detected_loc, history=history, profile=profile)
                result = {
                    "intent": "ai_advisor",
                    "reply_ta": agri_reply["reply_ta"],
                    "reply_en": agri_reply["reply_en"],
                }
            if any(k in text.lower() for k in ("yellow", "spot", "wilt", "pest", "disease", "rot", "மஞ்சள்", "நோய்", "பூச்சி")):
                record_farmer_issue(farmer_phone, text[:120], result["reply_en"][:200])

    _log_interaction(
        channel=channel,
        farmer_phone=farmer_phone,
        intent=result["intent"],
        user_input=text,
        reply_ta=result["reply_ta"],
        reply_en=result["reply_en"],
    )
    record_metric("total_e2e_ms", (time.perf_counter() - t_total) * 1000.0)
    return result
