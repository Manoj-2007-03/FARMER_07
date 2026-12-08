"""Stateful Button- & List-Driven WhatsApp Agricultural Service Engine.

Integrates:
- Smart Universal 2-3 Page Pagination (38 TN Districts in 2 pages: 1-19, 20-38; crops, villages, schemes, etc.)
- Structured Tamil-First Final Response Formatting with multi-message splitting
- 8-step COMPLAIN registration (FAS2026XXXX) synced to SQLite + MongoDB Admin Dashboard
- 8 independent FEATURES workflows reusing existing live weather, mandi, crop manual, soil & vision services
"""

import asyncio
import json
import re
import time
from typing import Any

from app.data.crop_manuals import CROP_MANUALS
from app.data.sample_data import GOVERNMENT_SCHEMES
from app.data.soil_knowledge import SOIL_PROFILES
from app.data.tn_locations import DISTRICTS_CATALOG, MARKET_CROPS, get_district_by_key
from app.database import get_db, now_iso
from app.services.brain import _forward_complaint_to_admin
from app.services.farmer_profile import get_farmer_profile
from app.services.http_pool import get_http_client
from app.services.mandi_intel import run_mandi_intelligence
from app.services.market_live import fetch_live_city_commodity_records
from app.services.multilingual import set_farmer_preferred_lang
from app.services.weather_live import fetch_live_weather
from app.services.whatsapp_client import send_whatsapp_buttons, send_whatsapp_list, send_whatsapp_text
from app.services.whatsapp_paginator import resolve_numbered_or_named_choice, send_universal_menu
from app.services.whatsapp_response_builder import (
    build_final_response,
    format_complaint_final,
    format_crop_topic_response,
    format_scheme_response,
    split_long_whatsapp_messages,
)

DEFAULT_COMPLAINT_CATEGORIES = [
    {"id": "cat_disease", "en": "Crop Disease / Infection", "ta": "பயிர் நோய் / தொற்று"},
    {"id": "cat_pest", "en": "Pest Attack", "ta": "பூச்சி தாக்குதல்"},
    {"id": "cat_fertilizer", "en": "Fertilizer / Nutrient", "ta": "உரம் / சத்து குறைபாடு"},
    {"id": "cat_seed", "en": "Seed Quality Issues", "ta": "விதை தரம் பிரச்சினை"},
    {"id": "cat_irrigation", "en": "Irrigation / Water", "ta": "பாசனம் / தண்ணீர் பிரச்சினை"},
    {"id": "cat_market", "en": "Market / Selling", "ta": "சந்தை / விற்பனை பிரச்சினை"},
    {"id": "cat_scheme", "en": "Schemes / Subsidy", "ta": "அரசு திட்டம் / மானியம்"},
    {"id": "cat_other", "en": "Other / Custom", "ta": "மற்றவை / தனிப்பயன் புகார்"},
]

DEFAULT_FEATURES = [
    {"id": "feat_1", "en": "Plant Disease Analysis", "ta": "பயிர் நோய் பகுப்பாய்வு"},
    {"id": "feat_2", "en": "Crop Encyclopedia", "ta": "பயிர் களஞ்சியம்"},
    {"id": "feat_3", "en": "Market Price & Predict", "ta": "சந்தை விலை & கணிப்பு"},
    {"id": "feat_4", "en": "Weather Forecast", "ta": "வானிலை முன்னறிவிப்பு"},
    {"id": "feat_5", "en": "Farmer Community", "ta": "விவசாயிகள் சமூகம்"},
    {"id": "feat_6", "en": "Govt Schemes & Subsidy", "ta": "அரசு திட்டங்கள் & மானியம்"},
    {"id": "feat_7", "en": "IoT Soil Analysis", "ta": "IoT மண் பரிசோதனை"},
    {"id": "feat_8", "en": "Fuel Price Info", "ta": "எரிபொருள் விலை தகவல்"},
]

_CONFIG_CACHE: tuple[float, dict[str, Any]] | None = None
_GREETING_WORDS = {"hi", "hello", "start", "menu", "main menu", "start again", "vanakkam", "வணக்கம்", "மெனு"}


async def _get_bot_config() -> dict[str, Any]:
    global _CONFIG_CACHE
    now_m = time.monotonic()
    if _CONFIG_CACHE and (now_m - _CONFIG_CACHE[0]) < 60.0:
        return _CONFIG_CACHE[1]
    fallback = {"categories": DEFAULT_COMPLAINT_CATEGORIES, "features": DEFAULT_FEATURES}
    try:
        client = get_http_client(timeout=1.5)
        admin_base = get_settings().admin_dashboard_webhook_url.split("/api/")[0].rstrip("/")
        resp = await client.get(f"{admin_base}/api/bot-config", timeout=8.0)
        if resp.is_success:
            data = resp.json()
            cats = [c for c in (data.get("categories") or []) if c.get("enabled", True)]
            feats = [f for f in (data.get("features") or []) if f.get("enabled", True)]
            cfg = {"categories": cats or DEFAULT_COMPLAINT_CATEGORIES, "features": feats or DEFAULT_FEATURES}
            _CONFIG_CACHE = (now_m, cfg)
            return cfg
    except Exception:
        pass
    _CONFIG_CACHE = (now_m, fallback)
    return fallback


# ---------- Session Persistence ----------

def get_session(farmer_phone: str) -> dict[str, Any]:
    with get_db() as conn:
        row = conn.execute("SELECT * FROM whatsapp_sessions WHERE farmer_phone = ?", (farmer_phone,)).fetchone()
    if not row:
        return {"farmer_phone": farmer_phone, "lang": "ta", "current_flow": "idle", "current_step": "idle", "state": {}, "history": []}
    return {
        "farmer_phone": farmer_phone,
        "lang": row["lang"] or "ta",
        "current_flow": row["current_flow"] or "idle",
        "current_step": row["current_step"] or "idle",
        "state": json.loads(row["state_json"] or "{}"),
        "history": json.loads(row["history_json"] or "[]"),
    }


def save_session(farmer_phone: str, lang: str, flow: str, step: str, state: dict[str, Any], history: list[dict[str, Any]] | None = None) -> None:
    hist = history if history is not None else []
    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO whatsapp_sessions (farmer_phone, lang, current_flow, current_step, state_json, history_json, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(farmer_phone) DO UPDATE SET
                lang = excluded.lang,
                current_flow = excluded.current_flow,
                current_step = excluded.current_step,
                state_json = excluded.state_json,
                history_json = excluded.history_json,
                updated_at = excluded.updated_at
            """,
            (farmer_phone, lang, flow, step, json.dumps(state), json.dumps(hist[-10:]), now_iso()),
        )


def _push_history(session: dict[str, Any]) -> list[dict[str, Any]]:
    hist = list(session.get("history") or [])
    if session.get("current_flow") and session.get("current_step"):
        hist.append({"flow": session["current_flow"], "step": session["current_step"], "state": dict(session.get("state") or {})})
    return hist[-10:]


def _t(lang: str, en: str, ta: str) -> str:
    return ta if lang == "ta" else en


def is_greeting_or_menu_command(text: str) -> bool:
    clean = re.sub(r"[^a-zA-Z\u0b80-\u0bff\s]", "", text.lower()).strip()
    return clean in _GREETING_WORDS


# ---------- Universal Menu Helpers ----------

async def _send_menu_step(
    sender: str,
    lang: str,
    flow: str,
    step: str,
    state: dict[str, Any],
    history: list[dict[str, Any]],
    items: list[dict[str, Any]],
    page: int,
    title_en: str,
    title_ta: str,
    btn_en: str,
    btn_ta: str,
    include_back: bool = True,
) -> dict[str, Any]:
    next_state = {**state, "page": page, "menu_items": items}
    save_session(sender, lang, flow, step, next_state, history)
    pg_res = await send_universal_menu(
        sender=sender,
        lang=lang,
        items=items,
        page=page,
        title_en=title_en,
        title_ta=title_ta,
        button_label_en=btn_en,
        button_label_ta=btn_ta,
        include_back=include_back,
        include_main=True,
    )
    return pg_res


async def send_language_welcome(sender: str) -> dict[str, Any]:
    sess = get_session(sender)
    save_session(sender, sess["lang"], "menu", "lang_select", {}, [])
    body = (
        "🌾 *உழவர் உதவி தளம் / Farmer Assistance Platform*\n\n"
        "உங்கள் விருப்பமான மொழியைத் தேர்வு செய்யவும்.\n"
        "Please select your preferred language."
    )
    res = await send_whatsapp_buttons(
        sender,
        body_text=body,
        buttons=[
            {"id": "menu_lang_ta", "title": "தமிழ் (Tamil)"},
            {"id": "menu_lang_en", "title": "English"},
        ],
    )
    return {"type": "menu_lang_select", "delivery": res}


async def send_main_menu(sender: str, lang: str) -> dict[str, Any]:
    save_session(sender, lang, "menu", "main", {}, [])
    body = _t(
        lang,
        "Welcome to Farmer Assistance Platform!\n\nYour Digital Agricultural Assistant.\n\nPlease choose what you need.",
        "உழவர் உதவி தளத்திற்கு நல்வரவு!\n\nஉங்கள் டிஜிட்டல் வேளாண் உதவியாளர்.\n\nஉங்களுக்குத் தேவையானதைத் தேர்வு செய்யவும்.",
    )
    res = await send_whatsapp_buttons(
        sender,
        body_text=body,
        buttons=[
            {"id": "nav_complain", "title": _t(lang, "COMPLAIN", "புகார் (COMPLAIN)")},
            {"id": "nav_features", "title": _t(lang, "FEATURES", "சேவைகள் (FEATURES)")},
            {"id": "nav_lang", "title": _t(lang, "Language", "மொழி (Lang)")},
        ],
    )
    return {"type": "main_menu", "lang": lang, "delivery": res}


async def send_paginated_districts(
    sender: str,
    lang: str,
    flow: str,
    step: str,
    state: dict[str, Any],
    history: list[dict[str, Any]],
    page: int = 0,
    prompt_en: str = "Select your District (38 Districts)",
    prompt_ta: str = "உங்கள் மாவட்டத்தைத் தேர்வு செய்யவும் (38 மாவட்டங்கள்)",
) -> dict[str, Any]:
    items = [{"id": f"dist_{d['key']}", "en": d["name_en"], "ta": d["name_ta"]} for d in DISTRICTS_CATALOG]
    res = await _send_menu_step(
        sender, lang, flow, step, state, history, items, page,
        prompt_en, prompt_ta, "Select District", "மாவட்டம் தேர்வு",
    )
    return {"type": "district_list", **res}


async def send_paginated_villages(
    sender: str,
    lang: str,
    flow: str,
    step: str,
    state: dict[str, Any],
    history: list[dict[str, Any]],
    page: int = 0,
) -> dict[str, Any]:
    dist = get_district_by_key(state.get("district_key", ""))
    villages = dist["villages"] if dist else []
    items = [{"id": f"vil_{v['en']}", "en": v["en"], "ta": v["ta"]} for v in villages]
    items.append({"id": "vil_Other", "en": "Other Village", "ta": "மற்ற கிராமம்"})
    res = await _send_menu_step(
        sender, lang, flow, step, state, history, items, page,
        "Please select your Village.", "உங்கள் கிராமத்தைத் தேர்வு செய்யவும்.",
        "Select Village", "கிராமம் தேர்வு",
    )
    return {"type": "village_list", **res}


# ---------- COMPLAIN 8-Step Flow ----------

async def start_complain_flow(sender: str, lang: str, history: list[dict[str, Any]], page: int = 0) -> dict[str, Any]:
    cfg = await _get_bot_config()
    items = [{"id": c["id"], "en": c["en"], "ta": c["ta"]} for c in cfg["categories"]]
    res = await _send_menu_step(
        sender, lang, "complain", "category", {}, history, items, page,
        "Please select the type of complaint.", "தயவுசெய்து புகாரின் வகையைத் தேர்வு செய்யவும்.",
        "Complaint Type", "புகார் வகை",
    )
    return {"type": "complain_category", **res}


async def _send_complain_details_step(sender: str, lang: str, state: dict[str, Any], history: list[dict[str, Any]]) -> dict[str, Any]:
    cat_id = state.get("category_id", "cat_other")
    detail_map = {
        "cat_disease": [
            {"id": "det_leaf", "en": "Leaf Spots / Yellowing", "ta": "இலை புள்ளி / மஞ்சள் நிறம்"},
            {"id": "det_wilt", "en": "Plant Wilting / Rot", "ta": "செடி வாடல் / அழுகல்"},
            {"id": "det_spread", "en": "Fast Field Spread", "ta": "வயலில் வேகமாகப் பரவுகிறது"},
        ],
        "cat_pest": [
            {"id": "det_worm", "en": "Caterpillar / Worm", "ta": "புழு / கம்பளிப்பூச்சி"},
            {"id": "det_suck", "en": "Whitefly / Aphids", "ta": "வெள்ளை ஈ / சாறு உறிஞ்சி"},
            {"id": "det_hopper", "en": "BPH / Stem Borer", "ta": "புகையான் / தண்டு துளைப்பான்"},
        ],
        "cat_fertilizer": [
            {"id": "det_short", "en": "Fertilizer Stock Shortage", "ta": "உரம் தட்டுப்பாடு"},
            {"id": "det_fake", "en": "Suspected Fake Fertilizer", "ta": "போலி உரம் சந்தேகம்"},
            {"id": "det_overprice", "en": "Overpricing at Shop", "ta": "அதிக விலைக்கு விற்பனை"},
        ],
        "cat_seed": [
            {"id": "det_germ", "en": "Poor Seed Germination", "ta": "விதை முளைப்புத்திறன் குறைவு"},
            {"id": "det_fakeseed", "en": "Fake / Adulterated Seed", "ta": "போலி / கலப்பட விதை"},
        ],
        "cat_irrigation": [
            {"id": "det_canal", "en": "Canal Water Not Reached", "ta": "கால்வாய் நீர் வரவில்லை"},
            {"id": "det_motor", "en": "Pump / Power Disruption", "ta": "மின்சாரம் / மோட்டார் பிரச்சினை"},
            {"id": "det_drain", "en": "Drainage / Waterlogging", "ta": "வடிகால் / நீர் தேக்கம்"},
        ],
        "cat_market": [
            {"id": "det_lowprice", "en": "Unfair Low Price Offer", "ta": "நியாயமற்ற குறைந்த விலை"},
            {"id": "det_procure", "en": "DPC / Procurement Delay", "ta": "கொள்முதல் நிலையம் தாமதம்"},
        ],
        "cat_scheme": [
            {"id": "det_pmkisan", "en": "PM-KISAN Installment Issue", "ta": "PM-KISAN தவணை பிரச்சினை"},
            {"id": "det_ins", "en": "Crop Insurance Claim Delay", "ta": "பயிர் காப்பீடு இழப்பீடு தாமதம்"},
            {"id": "det_subsidy", "en": "Drip / Equipment Subsidy", "ta": "சொட்டுநீர் / கருவி மானியம்"},
        ],
    }
    items = list(detail_map.get(cat_id, [
        {"id": "det_urgent", "en": "Urgent Field Issue", "ta": "அவசர வயல் பிரச்சினை"},
    ]))
    items.append({"id": "det_custom", "en": "Type / Voice Description", "ta": "உரை / குரல் மூலம் தெரிவிக்க"})
    res = await _send_menu_step(
        sender, lang, "complain", "details", state, history, items, 0,
        "Please select additional details.", "உங்கள் புகார் குறித்த கூடுதல் விவரத்தைத் தேர்வு செய்யவும்.",
        "Select Details", "விவரம் தேர்வு",
    )
    return {"type": "complain_details", **res}


async def _send_complain_confirm(sender: str, lang: str, state: dict[str, Any], history: list[dict[str, Any]]) -> dict[str, Any]:
    save_session(sender, lang, "complain", "confirm", state, history)
    summary = _t(
        lang,
        f"📋 *Complaint Summary*\n\n"
        f"• *Category:* {state.get('category_label')}\n"
        f"• *District:* {state.get('district_label')}\n"
        f"• *Village:* {state.get('village')}\n"
        f"• *Details:* {state.get('details')}\n\n"
        f"Please confirm to register your complaint.",
        f"📋 *புகார் சுருக்கம்*\n\n"
        f"• *வகை:* {state.get('category_label')}\n"
        f"• *மாவட்டம்:* {state.get('district_label')}\n"
        f"• *கிராமம்:* {state.get('village')}\n"
        f"• *விவரம்:* {state.get('details')}\n\n"
        f"புகாரைப் பதிவு செய்ய உறுதிப்படுத்தவும்.",
    )
    res = await send_whatsapp_buttons(
        sender,
        body_text=summary,
        buttons=[
            {"id": "cmp_confirm", "title": _t(lang, "Confirm", "உறுதி செய்")},
            {"id": "cmp_edit", "title": _t(lang, "Edit", "திருத்து")},
            {"id": "nav_main", "title": _t(lang, "Main Menu", "முகப்பு மெனு")},
        ],
    )
    return {"type": "complain_confirm", "delivery": res}


def _next_fas_complaint_id(conn) -> str:
    row = conn.execute("SELECT COUNT(*) FROM complaints").fetchone()
    seq = int(row[0]) + 1 if row else 1
    return f"FAS2026{seq:04d}"


async def _finalize_complaint(sender: str, lang: str, state: dict[str, Any]) -> dict[str, Any]:
    created_at = now_iso()
    cat_map = {
        "cat_disease": "Crop Disease",
        "cat_pest": "Crop Disease",
        "cat_fertilizer": "Fertilizer Shortage",
        "cat_seed": "Fake Seed / Fertilizer",
        "cat_irrigation": "Irrigation",
        "cat_market": "Other",
        "cat_scheme": "Government Schemes",
        "cat_other": "Other",
    }
    category_canonical = cat_map.get(state.get("category_id", "cat_other"), "Other")
    district = state.get("district_en", "Madurai")
    village = state.get("village", "Not Specified")
    desc = f"{state.get('category_label', 'Grievance')}: {state.get('details', '')} (Village: {village})"

    with get_db() as conn:
        complaint_id = _next_fas_complaint_id(conn)
        conn.execute(
            """
            INSERT INTO complaints (tracking_id, channel, farmer_phone, district, category, description, status, created_at)
            VALUES (?, 'whatsapp_menu', ?, ?, ?, ?, 'Registered', ?)
            """,
            (complaint_id, sender, district, category_canonical, desc, created_at),
        )

    asyncio.create_task(
        _forward_complaint_to_admin(
            {
                "complaint_id": complaint_id,
                "farmer_name": "WhatsApp Farmer",
                "phone_number": sender,
                "category": category_canonical,
                "description": desc,
                "district": district,
                "village": village,
                "submitted_at": created_at,
            }
        )
    )

    save_session(sender, lang, "menu", "idle", {}, [])
    msg = format_complaint_final(
        lang=lang,
        complaint_id=complaint_id,
        category=state.get("category_label") or category_canonical,
        district=state.get("district_label") or district,
        village=village,
        description=state.get("details") or desc,
    )
    res = await send_whatsapp_buttons(
        sender,
        body_text=msg[:1024] if len(msg) <= 1024 else msg[:1020] + "...",
        buttons=[
            {"id": "nav_main", "title": _t(lang, "Main Menu", "முகப்பு மெனு")},
            {"id": "nav_complain", "title": _t(lang, "New Complaint", "புதிய புகார்")},
        ],
    )
    return {"type": "complaint_registered", "complaint_id": complaint_id, "delivery": res}


# ---------- FEATURES Menu & 8 Workflows ----------

async def send_features_menu(sender: str, lang: str, history: list[dict[str, Any]], page: int = 0) -> dict[str, Any]:
    cfg = await _get_bot_config()
    items = [{"id": f["id"], "en": f["en"], "ta": f["ta"]} for f in cfg["features"]]
    res = await _send_menu_step(
        sender, lang, "features", "menu", {}, history, items, page,
        "Select an agricultural service:", "வேளாண் சேவையைத் தேர்வு செய்யவும்:",
        "Features Menu", "சேவைகள் மெனு",
    )
    return {"type": "features_menu", **res}


async def _send_final_structured_reply(sender: str, lang: str, text: str) -> dict[str, Any]:
    chunks = split_long_whatsapp_messages(text)
    for chunk in chunks[:-1]:
        await send_whatsapp_text(sender, chunk)
    return await send_whatsapp_buttons(
        sender,
        body_text=chunks[-1][:1024] if len(chunks[-1]) <= 1024 else chunks[-1],
        buttons=[
            {"id": "nav_back", "title": _t(lang, "Back", "பின்செல்")},
            {"id": "nav_main", "title": _t(lang, "Main Menu", "முகப்பு மெனு")},
            {"id": "nav_start_again", "title": _t(lang, "Start Again", "மீண்டும் தொடங்கு")},
        ],
    ) if len(chunks[-1]) <= 1024 else await _send_split_with_nav(sender, lang, chunks[-1])


async def _send_split_with_nav(sender: str, lang: str, body: str) -> dict[str, Any]:
    await send_whatsapp_text(sender, body)
    return await send_whatsapp_buttons(
        sender,
        body_text=_t(lang, "📌 *Navigation:*", "📌 *வழிசெலுத்தல்:*"),
        buttons=[
            {"id": "nav_back", "title": _t(lang, "Back", "பின்செல்")},
            {"id": "nav_main", "title": _t(lang, "Main Menu", "முகப்பு மெனு")},
            {"id": "nav_start_again", "title": _t(lang, "Start Again", "மீண்டும் தொடங்கு")},
        ],
    )


async def _handle_feature_entry(sender: str, lang: str, feat_id: str, history: list[dict[str, Any]]) -> dict[str, Any]:
    if feat_id == "feat_1":
        save_session(sender, lang, "feat_1", "menu", {}, history)
        res = await send_whatsapp_buttons(
            sender,
            body_text=_t(lang, "🌿 *Plant Disease Analysis*\n\nWhat would you like to analyse?", "🌿 *பயிர் நோய் பகுப்பாய்வு*\n\nஎதைப் பரிசோதிக்க விரும்புகிறீர்கள்?"),
            buttons=[
                {"id": "f1_photo", "title": _t(lang, "Upload Plant Photo", "புகைப்படம் அனுப்பு")},
                {"id": "f1_describe", "title": _t(lang, "Describe Problem", "பிரச்சினை எழுது")},
                {"id": "f1_prev", "title": _t(lang, "Previous Analysis", "முந்தைய ஆய்வு")},
            ],
        )
        return {"type": "feat_1_menu", "delivery": res}

    if feat_id == "feat_2":
        cat_ta_map = {
            "Cereals": "தானியங்கள்",
            "Pulses": "பயறு வகைகள்",
            "Oilseeds": "எண்ணெய் வித்துக்கள்",
            "Commercial": "வணிகப் பயிர்கள்",
            "Vegetables": "காய்கறிகள்",
            "Fruits": "பழங்கள்",
        }
        cats = sorted({m["category"] for m in CROP_MANUALS.values()})
        items = [{"id": f"f2cat_{c}", "en": c, "ta": cat_ta_map.get(c, c)} for c in cats]
        res = await _send_menu_step(
            sender, lang, "feat_2", "category", {}, history, items, 0,
            "📚 Crop Encyclopedia — Select Category:", "📚 பயிர் களஞ்சியம் — வகையைத் தேர்வு செய்யவும்:",
            "Crop Categories", "பயிர் வகைகள்",
        )
        return {"type": "feat_2_cat", **res}

    if feat_id == "feat_3":
        items = [{"id": f"f3crop_{c['key']}", "en": c["name_en"], "ta": c["name_ta"]} for c in MARKET_CROPS]
        res = await _send_menu_step(
            sender, lang, "feat_3", "crop", {}, history, items, 0,
            "💰 Market Price — Step 1: Select Crop.", "💰 சந்தை விலை — படி 1: பயிரைத் தேர்வு செய்யவும்.",
            "Select Crop", "பயிர் தேர்வு",
        )
        return {"type": "feat_3_crop", **res}

    if feat_id == "feat_4":
        save_session(sender, lang, "feat_4", "menu", {}, history)
        res = await send_whatsapp_buttons(
            sender,
            body_text=_t(lang, "🌦️ *Weather Forecast*\n\nSelect your location method:", "🌦️ *வானிலை முன்னறிவிப்பு*\n\nஉங்கள் இடத்தைத் தேர்வு செய்யவும்:"),
            buttons=[
                {"id": "f4_gps", "title": _t(lang, "Current Location", "தற்போதைய இடம்")},
                {"id": "f4_dist", "title": _t(lang, "Select District", "மாவட்டம் தேர்வு")},
                {"id": "nav_main", "title": _t(lang, "Main Menu", "முகப்பு மெனு")},
            ],
        )
        return {"type": "feat_4_menu", "delivery": res}

    if feat_id == "feat_5":
        items = [
            {"id": "f5_discuss", "en": "Farmer Discussions", "ta": "விவசாயிகள் கலந்துரையாடல்"},
            {"id": "f5_expert", "en": "Ask Agri Expert", "ta": "வேளாண் நிபுணரிடம் கேளுங்கள்"},
            {"id": "f5_share", "en": "Share Experience", "ta": "அனுபவம் பகிரவும்"},
            {"id": "f5_updates", "en": "Community Updates", "ta": "சமூக தகவல்கள்"},
        ]
        res = await _send_menu_step(
            sender, lang, "feat_5", "menu", {}, history, items, 0,
            "👥 Farmer Community — Select service:", "👥 விவசாயிகள் சமூகம் — சேவையைத் தேர்வு செய்யவும்:",
            "Community", "சமூகம்",
        )
        return {"type": "feat_5_menu", **res}

    if feat_id == "feat_6":
        items = [
            {"id": "f6_pm_kisan", "en": "PM-KISAN (Central)", "ta": "பிஎம்-கிசான் (PM-KISAN)"},
            {"id": "f6_pmfby", "en": "Crop Insurance (PMFBY)", "ta": "பயிர் காப்பீடு (PMFBY)"},
            {"id": "f6_kcc", "en": "Kisan Credit Card (KCC)", "ta": "கிசான் கிரெடிட் கார்டு (KCC)"},
            {"id": "f6_drip_subsidy", "en": "TN Drip Subsidy (PMKSY)", "ta": "தமிழ்நாடு சொட்டுநீர் மானியம்"},
            {"id": "f6_docs", "en": "Required Documents", "ta": "தேவையான ஆவணங்கள்"},
        ]
        res = await _send_menu_step(
            sender, lang, "feat_6", "menu", {}, history, items, 0,
            "🏛️ Government Schemes & Subsidies:", "🏛️ அரசு திட்டங்கள் & மானியங்கள்:",
            "Select Scheme", "திட்டம் தேர்வு",
        )
        return {"type": "feat_6_menu", **res}

    if feat_id == "feat_7":
        items = [
            {"id": "f7_sensor", "en": "Connect Soil Sensor", "ta": "மண் சென்சார் இணைப்பு"},
            {"id": "f7_report", "en": "View Soil Report", "ta": "மண் அறிக்கை பார்"},
            {"id": "f7_params", "en": "Analyse Soil Params", "ta": "மண் அளவு பகுப்பாய்வு"},
            {"id": "f7_rec", "en": "Crop Recommendation", "ta": "பயிர் பரிந்துரை"},
        ]
        res = await _send_menu_step(
            sender, lang, "feat_7", "menu", {}, history, items, 0,
            "🧪 IoT Soil Analysis — Choose option:", "🧪 IoT மண் பரிசோதனை — விருப்பத்தைத் தேர்வு செய்யவும்:",
            "Soil Options", "மண் விருப்பம்",
        )
        return {"type": "feat_7_menu", **res}

    # Feature 8: Fuel Price Information
    save_session(sender, lang, "feat_8", "fuel_type", {}, history)
    res = await send_whatsapp_buttons(
        sender,
        body_text=_t(lang, "⛽ *Fuel Price Information*\n\nSelect Fuel Type:", "⛽ *எரிபொருள் விலை தகவல்*\n\nஎரிபொருள் வகையைத் தேர்வு செய்யவும்:"),
        buttons=[
            {"id": "f8_petrol", "title": _t(lang, "Petrol", "பெட்ரோல் (Petrol)")},
            {"id": "f8_diesel", "title": _t(lang, "Diesel", "டீசல் (Diesel)")},
            {"id": "nav_main", "title": _t(lang, "Main Menu", "முகப்பு மெனு")},
        ],
    )
    return {"type": "feat_8_menu", "delivery": res}


# ---------- Main Event Dispatcher ----------

async def handle_interactive_action(sender: str, action_id: str) -> dict[str, Any]:
    sess = get_session(sender)
    lang = sess["lang"]
    flow = sess["current_flow"]
    step = sess["current_step"]
    state = dict(sess["state"])
    history = _push_history(sess)

    if action_id in {"menu_lang_ta", "menu_lang_en"}:
        lang = "ta" if action_id == "menu_lang_ta" else "en"
        set_farmer_preferred_lang(sender, lang)
        return await send_main_menu(sender, lang)

    if action_id == "nav_lang":
        return await send_language_welcome(sender)

    if action_id in {"nav_main", "nav_start_again"}:
        return await send_main_menu(sender, lang)

    if action_id == "nav_back":
        prev_stack = list(sess.get("history") or [])
        if not prev_stack:
            return await send_main_menu(sender, lang)
        prev = prev_stack.pop()
        p_flow, p_step, p_state = prev["flow"], prev["step"], prev["state"]
        if p_flow == "menu":
            return await send_main_menu(sender, lang)
        if p_flow == "features" and p_step == "menu":
            return await send_features_menu(sender, lang, prev_stack, page=p_state.get("page", 0))
        if p_flow == "complain":
            if p_step == "category":
                return await start_complain_flow(sender, lang, prev_stack, page=p_state.get("page", 0))
            if p_step == "district":
                return await send_paginated_districts(sender, lang, "complain", "district", p_state, prev_stack, page=p_state.get("page", 0))
            if p_step == "village":
                return await send_paginated_villages(sender, lang, "complain", "village", p_state, prev_stack, page=p_state.get("page", 0))
        if p_flow.startswith("feat_"):
            return await _handle_feature_entry(sender, lang, p_flow, prev_stack)
        return await send_main_menu(sender, lang)

    if action_id == "nav_complain":
        return await start_complain_flow(sender, lang, history)
    if action_id == "nav_features":
        return await send_features_menu(sender, lang, history)

    # Universal Pagination Next/Prev
    if action_id.startswith("page_next_") or action_id.startswith("page_prev_"):
        pg = int(action_id.rsplit("_", 1)[1])
        menu_items = state.get("menu_items") or []
        if step == "district":
            return await send_paginated_districts(sender, lang, flow, step, state, sess["history"], page=pg)
        if step == "village":
            return await send_paginated_villages(sender, lang, flow, step, state, sess["history"], page=pg)
        if flow == "complain" and step == "category":
            return await start_complain_flow(sender, lang, sess["history"], page=pg)
        if flow == "features" and step == "menu":
            return await send_features_menu(sender, lang, sess["history"], page=pg)
        if menu_items:
            res = await _send_menu_step(
                sender, lang, flow, step, state, sess["history"], menu_items, pg,
                "Select an option:", "விருப்பத்தைத் தேர்வு செய்யவும்:", "Select", "தேர்வு",
            )
            return {"type": f"{flow}_{step}_page", **res}

    # ---------- COMPLAIN FLOW ----------
    if flow == "complain":
        if step == "category" and action_id.startswith("cat_"):
            cfg = await _get_bot_config()
            cat = next((c for c in cfg["categories"] if c["id"] == action_id), None)
            state["category_id"] = action_id
            state["category_label"] = (cat["ta"] if lang == "ta" else cat["en"]) if cat else action_id
            return await send_paginated_districts(sender, lang, "complain", "district", state, history, page=0)

        if step == "district" and action_id.startswith("dist_"):
            d_key = action_id.replace("dist_", "", 1)
            dist = get_district_by_key(d_key)
            state["district_key"] = d_key
            state["district_en"] = dist["name_en"] if dist else d_key.title()
            state["district_label"] = (dist["name_ta"] if lang == "ta" else dist["name_en"]) if dist else d_key.title()
            return await send_paginated_villages(sender, lang, "complain", "village", state, history, page=0)

        if step == "village" and action_id.startswith("vil_"):
            v_key = action_id.replace("vil_", "", 1)
            if v_key == "Other":
                save_session(sender, lang, "complain", "village_text", state, history)
                await send_whatsapp_text(sender, _t(lang, "Please type your Village name:", "தயவுசெய்து உங்கள் கிராமத்தின் பெயரை எழுதவும்:"))
                return {"type": "complain_village_text"}
            matched_v = next((it for it in (state.get("menu_items") or []) if it["id"] == action_id), None)
            state["village"] = (matched_v["ta"] if lang == "ta" else matched_v["en"]) if matched_v else v_key
            return await _send_complain_details_step(sender, lang, state, history)

        if step == "details":
            if action_id == "det_custom":
                save_session(sender, lang, "complain", "details_text", state, history)
                await send_whatsapp_text(sender, _t(lang, "Please type or send a voice note describing your complaint:", "தயவுசெய்து உங்கள் புகாரை எழுதவும் அல்லது குரல் செய்தியாக அனுப்பவும்:"))
                return {"type": "complain_details_text"}
            matched_d = next((it for it in (state.get("menu_items") or []) if it["id"] == action_id), None)
            state["details"] = (matched_d["ta"] if lang == "ta" else matched_d["en"]) if matched_d else action_id.replace("det_", "").replace("_", " ").title()
            return await _send_complain_confirm(sender, lang, state, history)

        if step == "confirm":
            if action_id == "cmp_confirm":
                return await _finalize_complaint(sender, lang, state)
            if action_id == "cmp_edit":
                return await start_complain_flow(sender, lang, [])

    # ---------- FEATURES MENU ----------
    if action_id.startswith("feat_"):
        return await _handle_feature_entry(sender, lang, action_id, history)

    if flow == "feat_1":
        if action_id == "f1_photo":
            save_session(sender, lang, "feat_1", "awaiting_photo", state, history)
            res = await _send_final_structured_reply(sender, lang, _t(lang, "📸 *Upload Plant Photo*\n\nSend a clear close-up photo of the affected leaf or plant.", "📸 *பயிர் புகைப்படம் அனுப்பவும்*\n\nபாதிக்கப்பட்ட இலை அல்லது செடியின் தெளிவான புகைப்படத்தை அனுப்பவும்."))
            return {"type": "feat_1_awaiting_photo", "delivery": res}
        if action_id == "f1_describe":
            save_session(sender, lang, "feat_1", "awaiting_desc", state, history)
            res = await _send_final_structured_reply(sender, lang, _t(lang, "✍️ *Describe Plant Problem*\n\nType the crop name and visible symptoms.", "✍️ *பயிர் பிரச்சினையை எழுதவும்*\n\nபயிர் பெயர் மற்றும் இலை/தண்டில் காணப்படும் அறிகுறிகளை எழுதவும்."))
            return {"type": "feat_1_awaiting_desc", "delivery": res}
        if action_id == "f1_prev":
            with get_db() as conn:
                rows = conn.execute("SELECT crop_name, disease_name, confidence, created_at FROM plant_diagnoses WHERE farmer_phone = ? ORDER BY id DESC LIMIT 3", (sender,)).fetchall()
            if not rows:
                msg = _t(lang, "🌿 *Previous Plant Analyses*\n\n• No previous analyses found for your number.", "🌿 *முந்தைய பயிர் ஆய்வுகள்*\n\n• உங்கள் எண்ணில் முந்தைய ஆய்வுகள் எதுவும் இல்லை.")
            else:
                lines = [f"• *{r['crop_name']}* — {r['disease_name']} ({r['confidence']}) [{r['created_at'][:10]}]" for r in rows]
                msg = _t(lang, "🌿 *Previous Plant Analyses*\n\n", "🌿 *முந்தைய பயிர் ஆய்வுகள்*\n\n") + "\n".join(lines)
            res = await _send_final_structured_reply(sender, lang, msg)
            return {"type": "feat_1_prev", "delivery": res}

    if flow == "feat_2":
        if action_id.startswith("f2cat_"):
            cat_name = action_id.replace("f2cat_", "", 1)
            crops = [(k, m) for k, m in CROP_MANUALS.items() if m["category"] == cat_name]
            items = [{"id": f"f2crop_{k}", "en": m["name_en"], "ta": m["name_ta"]} for k, m in crops]
            res = await _send_menu_step(
                sender, lang, "feat_2", "crop", {"category": cat_name}, history, items, 0,
                f"Select crop in {cat_name}:", f"{cat_name} பிரிவில் பயிரைத் தேர்வு செய்யவும்:",
                "Select Crop", "பயிர் தேர்வு",
            )
            return {"type": "feat_2_crop", **res}

        if action_id.startswith("f2crop_"):
            crop_slug = action_id.replace("f2crop_", "", 1)
            state["crop_slug"] = crop_slug
            items = [
                {"id": "f2topic_soil", "en": "Soil Requirements", "ta": "மண் தேவை"},
                {"id": "f2topic_climate", "en": "Suitable Climate", "ta": "தட்பவெப்பநிலை"},
                {"id": "f2topic_seed_selection", "en": "Seed Selection", "ta": "விதை தேர்வு"},
                {"id": "f2topic_land_prep", "en": "Land Preparation", "ta": "நிலம் தயாரிப்பு"},
                {"id": "f2topic_sowing_method", "en": "Sowing Method", "ta": "விதைப்பு முறை"},
                {"id": "f2topic_irrigation", "en": "Irrigation", "ta": "நீர்ப்பாசனம்"},
                {"id": "f2topic_fertilizer", "en": "Fertilizer Schedule", "ta": "உர அட்டவணை"},
                {"id": "f2topic_pest_mgmt", "en": "Pest & Disease", "ta": "பூச்சி & நோய்"},
                {"id": "f2topic_harvest_time", "en": "Harvesting", "ta": "அறுவடை"},
                {"id": "f2topic_yield_range", "en": "Expected Yield", "ta": "எதிர்பார்க்கப்படும் மகசூல்"},
            ]
            res = await _send_menu_step(
                sender, lang, "feat_2", "topic", state, history, items, 0,
                "Select crop information topic:", "தேவையான பயிர் தகவலைத் தேர்வு செய்யவும்:",
                "Select Topic", "தலைப்பு தேர்வு",
            )
            return {"type": "feat_2_topic", **res}

        if action_id.startswith("f2topic_"):
            topic = action_id.replace("f2topic_", "", 1)
            crop_slug = state.get("crop_slug", "paddy")
            manual = CROP_MANUALS.get(crop_slug) or next(iter(CROP_MANUALS.values()))
            matched_t = next((it for it in (state.get("menu_items") or []) if it["id"] == action_id), None)
            topic_lbl = (matched_t["ta"] if lang == "ta" else matched_t["en"]) if matched_t else topic.replace("_", " ").title()
            msg = format_crop_topic_response(manual, topic, topic_lbl, lang=lang)
            res = await _send_final_structured_reply(sender, lang, msg)
            return {"type": "feat_2_result", "delivery": res}

    if flow == "feat_3":
        if action_id.startswith("f3crop_"):
            state["crop_key"] = action_id.replace("f3crop_", "", 1)
            return await send_paginated_districts(sender, lang, "feat_3", "district", state, history, page=0, prompt_en="Step 2: Select District (38 Districts)", prompt_ta="படி 2: மாவட்டத்தைத் தேர்வு செய்யவும் (38 மாவட்டங்கள்)")

        if step == "district" and action_id.startswith("dist_"):
            d_key = action_id.replace("dist_", "", 1)
            dist = get_district_by_key(d_key)
            state["district_key"] = d_key
            state["district_en"] = dist["name_en"] if dist else d_key.title()
            markets = dist["markets"] if dist else [{"id": d_key, "name_en": d_key.title(), "name_ta": d_key.title(), "slug": d_key}]
            items = [{"id": f"f3mkt_{m['slug']}", "en": m["name_en"], "ta": m["name_ta"]} for m in markets]
            res = await _send_menu_step(
                sender, lang, "feat_3", "market", state, history, items, 0,
                f"Step 3: Select Market in {state['district_en']}:", f"படி 3: {state['district_en']} சந்தையைத் தேர்வு செய்யவும்:",
                "Select Market", "சந்தை தேர்வு",
            )
            return {"type": "feat_3_market", **res}

        if step == "market" and action_id.startswith("f3mkt_"):
            state["market_slug"] = action_id.replace("f3mkt_", "", 1)
            items = [
                {"id": "f3info_today", "en": "Today's Market Price", "ta": "இன்றைய சந்தை விலை"},
                {"id": "f3info_compare", "en": "Price Comparison", "ta": "சந்தை விலை ஒப்பீடு"},
                {"id": "f3info_best", "en": "Best Market to Sell", "ta": "விற்க சிறந்த சந்தை"},
                {"id": "f3info_predict", "en": "Future Price Trend", "ta": "எதிர்கால விலை கணிப்பு"},
            ]
            res = await _send_menu_step(
                sender, lang, "feat_3", "info_type", state, history, items, 0,
                "Step 4: Select what you want to know.", "படி 4: தேவையான தகவலைத் தேர்வு செய்யவும்.",
                "Market Info", "சந்தை தகவல்",
            )
            return {"type": "feat_3_info", **res}

        if step == "info_type" and action_id.startswith("f3info_"):
            kind = action_id.replace("f3info_", "", 1)
            crop_k = state.get("crop_key", "tomato")
            mkt_slug = state.get("market_slug", "koyambedu")
            if kind == "today":
                res_m = await run_mandi_intelligence(f"{crop_k} price in {mkt_slug}", farmer_phone=sender)
                msg = res_m["reply_ta"] if lang == "ta" else res_m["reply_en"]
            elif kind == "compare":
                res_m = await run_mandi_intelligence(f"Compare {crop_k} prices in Chennai, Coimbatore and Madurai", farmer_phone=sender)
                msg = res_m["reply_ta"] if lang == "ta" else res_m["reply_en"]
            elif kind == "best":
                res_m = await run_mandi_intelligence(f"Which mandi offers the highest price for {crop_k} in Tamil Nadu?", farmer_phone=sender)
                msg = res_m["reply_ta"] if lang == "ta" else res_m["reply_en"]
            else:
                recs = await fetch_live_city_commodity_records(crop_k, [mkt_slug])
                if recs:
                    r = recs[0]
                    msg = _t(
                        lang,
                        f"📈 *Price Outlook ({r['market']})*\n\n• *Verified Today's Wholesale:* ₹{r['wholesale_per_kg']}/kg ({r['arrival_date']})\n• *Prediction Policy:* No speculative future price is fabricated; monitor daily arrivals on AGMARKNET/e-NAM.",
                        f"📈 *விலை நிலை ({r['market_ta']})*\n\n• *இன்றைய சரிபார்க்கப்பட்ட மொத்த விலை:* ₹{r['wholesale_per_kg']}/கிலோ ({r['arrival_date']})\n• *குறிப்பு:* தவறான எதிர்கால கணிப்பு வழங்கப்படாது; தினசரி வரத்தை AGMARKNET-ல் பார்க்கவும்.",
                    )
                else:
                    msg = _t(lang, "Verified live rate unavailable to compute trend.", "விலை கணிப்புக்கான சரிபார்க்கப்பட்ட தரவு தற்போது இல்லை.")
            res = await _send_final_structured_reply(sender, lang, msg)
            return {"type": "feat_3_result", "delivery": res}

    if flow == "feat_4":
        if action_id == "f4_gps":
            save_session(sender, lang, "feat_4", "awaiting_location", state, history)
            res = await _send_final_structured_reply(sender, lang, _t(lang, "📍 Please share your WhatsApp Location pin (Attachment → Location).", "📍 உங்கள் WhatsApp இருப்பிடத்தை (Location Pin) பகிரவும்."))
            return {"type": "feat_4_gps", "delivery": res}
        if action_id == "f4_dist":
            return await send_paginated_districts(sender, lang, "feat_4", "district", state, history, page=0)
        if step == "district" and action_id.startswith("dist_"):
            d_key = action_id.replace("dist_", "", 1)
            w = await fetch_live_weather(d_key)
            is_ta = lang == "ta"
            msg = build_final_response(
                lang=lang,
                confirmation="வானிலை தகவல் பெறப்பட்டது!" if is_ta else "Live weather report retrieved!",
                details_title="வானிலை விவரங்கள்" if is_ta else "WEATHER DETAILS",
                details=[
                    ("📍", "மாவட்டம்" if is_ta else "District", w["district_ta"] if is_ta else w["district_en"]),
                    ("🌦️", "இன்றைய நிலவரம்" if is_ta else "Forecast", w["today_ta"] if is_ta else w["today_en"]),
                    ("💡", "வேளாண் ஆலோசனை" if is_ta else "Advisory", w["action_ta"] if is_ta else w["action_en"]),
                    ("🔎", "தரவு மூலம்" if is_ta else "Source", w.get("source", "Open-Meteo Live")),
                ],
                status_line="🟢 *நிலை:* நேரடி வானிலை புதுப்பிக்கப்பட்டது" if is_ta else "🟢 *Status:* Live Forecast Active",
                next_steps="மழை மற்றும் காற்று எச்சரிக்கைக்கு ஏற்ப பாசனம் மற்றும் மருந்து தெளிப்பைத் திட்டமிடவும்." if is_ta else "Plan irrigation and spraying based on rain and wind alerts.",
            )
            res = await _send_final_structured_reply(sender, lang, msg)
            return {"type": "feat_4_result", "delivery": res}

    if flow == "feat_5":
        if action_id in {"f5_discuss", "f5_updates"}:
            with get_db() as conn:
                posts = conn.execute("SELECT district, village, content, created_at FROM community_posts ORDER BY id DESC LIMIT 5").fetchall()
            if not posts:
                msg = _t(lang, "👥 *Farmer Community*\n\n• No community posts yet. Select 'Share Experience' to post the first update!", "👥 *விவசாயிகள் சமூகம்*\n\n• சமூகப் பதிவுகள் இன்னும் இல்லை. 'அனுபவம் பகிரவும்' மூலம் முதல் பதிவை இடலாம்!")
            else:
                msg = "👥 *விவசாயிகள் சமூகம்*\n\n" + "\n\n".join(f"• *{p['district']} ({p['village']})*: {p['content']}" for p in posts)
            res = await _send_final_structured_reply(sender, lang, msg)
            return {"type": "feat_5_list", "delivery": res}
        if action_id in {"f5_expert", "f5_share"}:
            save_session(sender, lang, "feat_5", "awaiting_post", {"post_type": action_id}, history)
            res = await _send_final_structured_reply(sender, lang, _t(lang, "✍️ Please type your question or farming experience to share:", "✍️ உங்கள் கேள்வி அல்லது விவசாய அனுபவத்தை எழுதவும்:"))
            return {"type": "feat_5_awaiting_post", "delivery": res}

    if flow == "feat_6" and action_id.startswith("f6_"):
        k = action_id.replace("f6_", "", 1)
        if k == "docs":
            is_ta = lang == "ta"
            msg = build_final_response(
                lang=lang,
                confirmation="அரசு திட்ட ஆவணங்கள் பட்டியல் தயாராக உள்ளது!" if is_ta else "Required documents checklist ready!",
                details_title="தேவையான ஆவணங்கள்" if is_ta else "REQUIRED DOCUMENTS",
                details=[
                    ("🪪", "அடையாள சான்று" if is_ta else "Identity", "ஆதார் அட்டை" if is_ta else "Aadhaar Card"),
                    ("📜", "நில ஆவணம்" if is_ta else "Land Record", "பட்டா / சிட்டா / அடங்கல்" if is_ta else "Patta / Chitta / Adangal"),
                    ("🏦", "வங்கி விவரம்" if is_ta else "Bank", "ஆதார் இணைக்கப்பட்ட வங்கி கணக்குப் புத்தகம்" if is_ta else "Aadhaar-seeded Bank Passbook"),
                ],
                status_line="🟢 *நிலை:* சரிபார்க்கப்பட்ட பொது ஆவணப் பட்டியல்" if is_ta else "🟢 *Status:* Verified Checklist",
                next_steps="விண்ணப்பிக்கும் முன் அனைத்து ஆவணங்களின் நகல்களையும் தயாராக வைத்திருக்கவும்." if is_ta else "Keep copies of all documents ready before applying.",
            )
        else:
            msg = format_scheme_response(k, lang=lang)
        res = await _send_final_structured_reply(sender, lang, msg)
        return {"type": "feat_6_result", "delivery": res}

    if flow == "feat_7" and action_id.startswith("f7_"):
        prof = get_farmer_profile(sender)
        if action_id == "f7_sensor":
            msg = _t(
                lang,
                "🔌 *IoT Soil Sensor*\n\n• No live sensor device is paired with your number yet.\n• We never display fabricated sensor readings.\n• Type your soil type or pH/NPK values for crop recommendations.",
                "🔌 *IoT மண் சென்சார்*\n\n• உங்கள் எண்ணுடன் நேரடி சென்சார் இன்னும் இணைக்கப்படவில்லை.\n• தவறான சென்சார் அளவுகள் காட்டப்படாது.\n• உங்கள் மண் வகை அல்லது pH அளவை எழுதினால் பயிர் பரிந்துரை வழங்கப்படும்.",
            )
        elif action_id == "f7_report":
            soil_k = (prof.get("soil_type") or "red").split()[0].lower()
            s_info = SOIL_PROFILES.get(soil_k, SOIL_PROFILES["red"])
            msg = _t(
                lang,
                f"🧪 *Soil Profile ({s_info['name_en']})*\n\n• *Ideal pH:* {s_info['ph']}\n• *Suitable Crops:* {', '.join(s_info['crops'][:5])}",
                f"🧪 *மண் தகவல் ({s_info['name_ta']})*\n\n• *ஏற்ற pH:* {s_info['ph']}\n• *ஏற்ற பயிர்கள்:* {', '.join(s_info['crops'][:5])}",
            )
        else:
            save_session(sender, lang, "feat_7", "awaiting_soil_text", state, history)
            msg = _t(lang, "✍️ Enter your soil type, pH, or NPK values (e.g., 'Low nitrogen red soil'):", "✍️ உங்கள் மண் வகை, pH அல்லது NPK அளவை எழுதவும் (எ.கா: 'செம்மண்'):")
        res = await _send_final_structured_reply(sender, lang, msg)
        return {"type": "feat_7_result", "delivery": res}

    if flow == "feat_8":
        if action_id in {"f8_petrol", "f8_diesel"}:
            state["fuel_type"] = "Petrol" if action_id == "f8_petrol" else "Diesel"
            return await send_paginated_districts(sender, lang, "feat_8", "district", state, history, page=0)
        if step == "district" and action_id.startswith("dist_"):
            d_key = action_id.replace("dist_", "", 1)
            dist = get_district_by_key(d_key)
            is_ta = lang == "ta"
            d_name = (dist["name_ta"] if is_ta else dist["name_en"]) if dist else d_key.title()
            fuel = ("பெட்ரோல்" if is_ta else "Petrol") if state.get("fuel_type") == "Petrol" else ("டீசல்" if is_ta else "Diesel")
            msg = build_final_response(
                lang=lang,
                confirmation="எரிபொருள் விலை வழிகாட்டுதல் தயாராக உள்ளது!" if is_ta else "Fuel price guidance retrieved!",
                details_title="எரிபொருள் தகவல்" if is_ta else "FUEL PRICE INFO",
                details=[
                    ("⛽", "எரிபொருள் வகை" if is_ta else "Fuel Type", fuel),
                    ("📍", "மாவட்டம்" if is_ta else "District", d_name),
                    ("ℹ️", "தகவல்" if is_ta else "Notice", "தினசரி பம்ப் விலைகள் எண்ணெய் நிறுவனங்களைப் பொறுத்து மாறுபடும்; நேரடி API இணைக்கப்படாததால் மதிப்பிடப்பட்ட விலை காட்டப்படாது." if is_ta else "Pump prices vary daily by OMC; estimated values are not shown."),
                ],
                status_line="🟡 *நிலை:* அதிகாரப்பூர்வ செயலி சரிபார்ப்பு தேவை" if is_ta else "🟡 *Status:* Check Official OMC App",
                next_steps=f"அதிகாரப்பூர்வ IndianOil One / MyHPCL செயலியில் இன்றைய {d_name} விலையைப் பார்க்கவும்." if is_ta else f"Check today's exact {d_name} rate on the IndianOil One / MyHPCL app.",
            )
            res = await _send_final_structured_reply(sender, lang, msg)
            return {"type": "feat_8_result", "delivery": res}

    return await send_main_menu(sender, lang)


async def handle_menu_text_input(sender: str, text: str) -> dict[str, Any] | None:
    """Handle greetings, numbered universal pagination replies, or guided text steps."""
    if is_greeting_or_menu_command(text):
        return await send_language_welcome(sender)

    sess = get_session(sender)
    lang = sess["lang"]
    flow = sess["current_flow"]
    step = sess["current_step"]
    state = dict(sess["state"])

    # Guided free-text steps
    if flow == "complain" and step == "village_text":
        state["village"] = text.strip()[:60]
        return await _send_complain_details_step(sender, lang, state, _push_history(sess))

    if flow == "complain" and step == "details_text":
        state["details"] = text.strip()[:300]
        return await _send_complain_confirm(sender, lang, state, _push_history(sess))

    if flow == "feat_5" and step == "awaiting_post":
        prof = get_farmer_profile(sender)
        with get_db() as conn:
            conn.execute(
                "INSERT INTO community_posts (farmer_phone, district, village, post_type, content, created_at) VALUES (?, ?, ?, ?, ?, ?)",
                (sender, prof.get("district") or "Tamil Nadu", prof.get("village") or "General", state.get("post_type", "discussion"), text.strip()[:400], now_iso()),
            )
        save_session(sender, lang, "menu", "idle", {}, [])
        res = await _send_final_structured_reply(sender, lang, _t(lang, "✅ Thank you! Your community post has been saved.", "✅ நன்றி! உங்கள் சமூகப் பதிவு சேமிக்கப்பட்டது."))
        return {"type": "feat_5_posted", "delivery": res}

    if flow == "feat_1" and step == "awaiting_desc":
        save_session(sender, lang, "menu", "idle", {}, [])
        return None

    if flow == "feat_7" and step == "awaiting_soil_text":
        save_session(sender, lang, "menu", "idle", {}, [])
        return None

    # Universal numbered/named selection when farmer is inside a paginated menu
    menu_items = state.get("menu_items")
    if menu_items and flow not in {"idle", "menu"}:
        matched = resolve_numbered_or_named_choice(text, menu_items)
        if matched:
            return await handle_interactive_action(sender, matched["id"])
        if text.strip().isdigit():
            await send_whatsapp_text(
                sender,
                _t(
                    lang,
                    f"⚠️ Please enter a valid number between 1 and {len(menu_items)}.",
                    f"⚠️ தயவுசெய்து 1 முதல் {len(menu_items)} வரை உள்ள சரியான எண்ணை அனுப்பவும்.",
                ),
            )
            return {"type": "invalid_menu_number"}

    return None
