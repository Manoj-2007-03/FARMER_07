"""India-Wide Verified Agricultural Mandi Price Intelligence Engine.

Handles:
- Multilingual commodity & market extraction across 11 Indian languages + spelling variations
- Ambiguous crop clarification (e.g., generic "dal" / "gram" / "beans")
- Exact mandi identification & disambiguation via National Mandi Directory
- Multi-source verified retrieval (AGMARKNET data.gov.in + Live State/City Feeds + Verified History)
- Multi-market comparison, Best Market identification, Historical lookup, and Follow-up context
- Zero-fabrication & strict freshness/unit/conflict rules.
"""

import re
from datetime import datetime, timedelta, timezone
from typing import Any

from app.data.mandi_directory import search_verified_mandis, seed_mandi_directory
from app.database import get_db, now_iso
from app.services.market_live import (
    COMMODITY_API_NAMES,
    LIVE_TN_MARKET_SLUGS,
    fetch_historical_prices,
    fetch_live_agmarknet_prices,
    fetch_live_city_commodity_records,
)

_IST = timezone(timedelta(hours=5, minutes=30))

UNAVAILABLE_TAMIL_MSG = (
    "மன்னிக்கவும். இந்த சந்தைக்கான சமீபத்திய சரிபார்க்கப்பட்ட விலைத் தகவல் தற்போது கிடைக்கவில்லை."
)

# Multilingual commodity aliases across 11 languages + spelling variations
MULTILINGUAL_COMMODITY_ALIASES: dict[str, list[str]] = {
    "tomato": [
        "tomato", "tomoto", "tamatar", "thakkali", "takali",
        "தக்காளி", "టమాటో", "ಟೊಮೆಟೊ", "തക്കാളി", "टमाटर", "टोमॅटो", "টমেটো", "ટામેટા", "ਟਮਾਟਰ", "ଟମାଟୋ",
    ],
    "onion": [
        "onion", "onions", "pyaj", "pyaz", "kanda", "vengayam", "eerulli", "ullipayalu",
        "வெங்காயம்", "ఉల్లిపాయ", "ಈರುಳ್ಳಿ", "ഉള്ളി", "प्याज", "कांदा", "পেঁয়াজ", "ડુંગળી", "ਪਿਆਜ਼", "ପିଆଜ",
    ],
    "paddy": [
        "paddy", "dhan", "rice", "nel", "nellu", "nelluku", "vadlu", "bhatta",
        "நெல்", "அரிசி", "వరి", "ಭತ್ತ", "നെല്ല്", "धान", "भात", "ধান", "ડાંગર", "ਝੋਨਾ", "ଧାନ",
    ],
    "wheat": [
        "wheat", "gehu", "gehun", "gothumai", "godhuma",
        "கோதுமை", "గోధుమ", "ಗೋಧಿ", "ഗോതമ്പ്", "गेहूं", "गहू", "গম", "ઘઉં", "ਕਣਕ", "ଗହମ",
    ],
    "potato": [
        "potato", "potatoes", "alu", "aloo", "batata", "urulaikizhangu", "urulai",
        "உருளைக்கிழங்கு", "బంగాళదుంప", "ಆಲೂಗಡ್ಡೆ", "ഉരുളക്കിഴങ്ങ്", "आलू", "बटाटा", "আলু", "બટાકા", "ਆਲੂ", "ଆଳୁ",
    ],
    "soybean": [
        "soybean", "soyabean", "soya", "soya bean",
        "சோயாபீன்", "సోయాబీన్", "ಸೋಯಾಬೀನ್", "सोयाबीन", "সয়াবিন", "સોયાબીન", "ਸੋਇਆਬੀਨ", "ସୋୟାବିନ୍",
    ],
    "maize": [
        "maize", "corn", "makka", "makkacholam", "bhutta",
        "மக்காச்சோளம்", "మొక్కజొన్న", "ಮೆಕ್ಕೆಜೋಳ", "मक्का", "मका", "ভুট্টা", "મકાઈ", "ਮੱਕੀ", "ମକା",
    ],
    "groundnut": [
        "groundnut", "peanut", "moongfali", "nilakkadalai", "kadalai", "shengdana",
        "நிலக்கடலை", "వేరుశనగ", "ಕಡಲೆಕಾಯಿ", "നിലക്കടല", "मूंगफली", "भुईमूग", "চিনাবাদাম", "મગફળી", "ਮੂੰਗਫਲੀ", "ଚିନାବାଦାମ",
    ],
    "cotton": [
        "cotton", "kapas", "paruthi", "paththi",
        "பருத்தி", "పత్తి", "ಹತ್ತಿ", "പരുത്തി", "कपास", "कापूस", "তুলা", "કપાસ", "ਨਰਮਾ", "କପା",
    ],
    "mustard": [
        "mustard", "sarson", "kadugu", "rai",
        "கடுகு", "ఆవాలు", "ಸಾಸಿವೆ", "കടുക്", "सरसों", "मोहरी", "সরিষা", "રાઈ", "ਸਰ੍ਹੋਂ", "ସୋରିଷ",
    ],
    "chickpea": [
        "chickpea", "chana", "bengal gram", "kondaikadalai", "harbara",
        "கொண்டைக்கடலை", "శనగలు", "ಕಡಲೆ", "चना", "हरभरा", "ছোলা", "ચણા", "ਛੋਲੇ", "ବୁଟ",
    ],
    "black_gram": [
        "black gram", "urad", "ulundhu", "ulundu", "minumulu",
        "உளுந்து", "మినుములు", "ಉದ್ದು", "ഉഴുന്ന്", "उड़द", "उडीद", "মাসকলাই", "અડદ", "ਮਾਂਹ", "ବିରି",
    ],
    "green_gram": [
        "green gram", "moong", "pasipayaru", "pachai payaru", "pesalu",
        "பாசிப்பயறு", "பச்சைப்பயறு", "పెసలు", "ಹೆಸರು", "ചെറുപയർ", "मूंग", "मूग", "মুগ", "મગ", "ਮੂੰਗੀ", "ମୁଗ",
    ],
    "banana": [
        "banana", "plantain", "vazhai", "vazhaipazham", "kela",
        "வாழை", "வாழைப்பழம்", "అరటి", "ಬಾಳೆ", "വാഴപ്പഴം", "केला", "केळी", "কলা", "કેળા", "ਕੇਲਾ", "କଦଳୀ",
    ],
    "turmeric": [
        "turmeric", "haldi", "manjal", "pasupu", "arishina",
        "மஞ்சள்", "పసుపు", "ಅರಿಶಿನ", "മഞ്ഞൾ", "हल्दी", "हळद", "হলুদ", "હળદર", "ਹਲਦੀ", "ହଳଦୀ",
    ],
    "chilli": [
        "chilli", "chili", "mirchi", "milagai", "pachai milagai", "green chilli",
        "மிளகாய்", "பச்சை மிளகாய்", "మిర్చి", "ಮೆಣಸಿನಕಾಯಿ", "മുളക്", "मिर्च", "मिरची", "মরিচ", "મરચાં", "ਮਿਰਚ", "ଲଙ୍କା",
    ],
    "brinjal": ["brinjal", "eggplant", "baingan", "kathirikai", "கத்தரிக்காய்", "వంకాయ", "बैंगन"],
    "carrot": ["carrot", "gajar", "கேரட்", "గాజర్", "गाजर"],
    "cabbage": ["cabbage", "patta gobhi", "muttaikose", "முட்டைக்கோஸ்", "पत्ता गोभी"],
    "cauliflower": ["cauliflower", "phool gobhi", "காலிஃபிளவர்", "फूलगोभी"],
    "garlic": ["garlic", "lahsun", "poondu", "பூண்டு", "వెల్లుల్లి", "लहसुन"],
    "ginger": ["ginger", "adrak", "inji", "இஞ்சி", "అల్లం", "अदरक"],
    "coconut": ["coconut", "nariyal", "thengai", "தேங்காய்", "కొబ్బరి", "नारियल"],
    "lemon": ["lemon", "nimbu", "elumichai", "எலுமிச்சை", "నిమ్మకాయ", "नींबू"],
    "okra": ["okra", "bhindi", "ladies finger", "vendakkai", "வெண்டைக்காய்", "బెండకాయ", "भिंडी"],
    "drumstick": ["drumstick", "murungai", "murungaikai", "முருங்கைக்காய்", "మునగకాయ"],
}

AMBIGUOUS_CROP_TERMS: dict[str, str] = {
    "dal": "Chickpea (Chana), Black Gram (Urad), Green Gram (Moong), or Toor Dal",
    "gram": "Bengal Gram (Chickpea), Black Gram (Urad), or Green Gram (Moong)",
    "beans": "French Beans, Cluster Beans, or Broad Beans",
    "பருப்பு": "துவரம் பருப்பு, உளுந்து, பாசிப்பயறு, அல்லது கடலைப் பருப்பு",
}

INDIAN_STATES: dict[str, list[str]] = {
    "Tamil Nadu": ["tamil nadu", "tamilnadu", "tn", "தமிழ்நாடு"],
    "Maharashtra": ["maharashtra", "mh", "மகாராஷ்டிரா", "महाराष्ट्र"],
    "Karnataka": ["karnataka", "ka", "கர்நாடகா", "ಕರ್ನಾಟಕ"],
    "Andhra Pradesh": ["andhra pradesh", "andhra", "ap", "ஆந்திரா", "ఆంధ్రప్రదేశ్"],
    "Telangana": ["telangana", "ts", "தெலுங்கானா", "తెలంగాణ"],
    "Kerala": ["kerala", "kl", "கேரளா", "കേരളം"],
    "Madhya Pradesh": ["madhya pradesh", "mp", "मध्य प्रदेश"],
    "NCT of Delhi": ["delhi", "new delhi", "டெல்லி", "दिल्ली"],
    "Uttar Pradesh": ["uttar pradesh", "up", "उत्तर प्रदेश"],
    "Gujarat": ["gujarat", "gj", "ગુજરાત"],
    "Rajasthan": ["rajasthan", "rj", "राजस्थान"],
    "West Bengal": ["west bengal", "wb", "পশ্চিমবঙ্গ"],
    "Punjab": ["punjab", "pb", "ਪੰਜਾਬ"],
    "Odisha": ["odisha", "orissa", "ଓଡ଼ିଶା"],
}

# Market & spelling variation aliases mapped to live slugs or canonical mandi query
MARKET_SPELLING_ALIASES: dict[str, list[str]] = {
    "koyambedu": ["koyambedu", "koyambed", "koyembedu", "கோயம்பேடு"],
    "chennai": ["chennai", "madras", "சென்னை"],
    "coimbatore": ["coimbatore", "kovai", "coimbator", "கோயம்புத்தூர்", "கோவை"],
    "madurai": ["madurai", "mattuthavani", "மதுரை"],
    "thanjavur": ["thanjavur", "tanjore", "தஞ்சாவூர்", "தஞ்சை"],
    "trichy": ["trichy", "tiruchirappalli", "tiruchy", "திருச்சி"],
    "salem": ["salem", "சேலம்"],
    "erode": ["erode", "ஈரோடு"],
    "tirunelveli": ["tirunelveli", "nellai", "திருநெல்வேலி", "நெல்லை"],
    "dindigul": ["dindigul", "oddanchatram", "திண்டுக்கல்", "ஒட்டன்சத்திரம்"],
    "tenkasi": ["tenkasi", "thenkasi", "தென்காசி"],
    "delhi": ["delhi", "azadpur", "new delhi", "டெல்லி", "दिल्ली"],
    "indore": ["indore", "इंदौर"],
    "mumbai": ["mumbai", "vashi", "bombay", "मुंबई"],
    "pune": ["pune", "poona", "gultekdi", "पुणे"],
    "bangalore": ["bangalore", "bengaluru", "yeshwanthpur", "ಬೆಂಗಳೂರು"],
    "hyderabad": ["hyderabad", "bowenpally", "హైదరాబాద్"],
    "vijayawada": ["vijayawada", "విజయవాడ"],
    "visakhapatnam": ["visakhapatnam", "vizag", "విశాఖపట్నం"],
    "ahmedabad": ["ahmedabad", "amdavad", "અમદાવાદ"],
    "kolkata": ["kolkata", "calcutta", "কলকাতা"],
    "jaipur": ["jaipur", "muhana", "जयपुर"],
    "lucknow": ["lucknow", "लखनऊ"],
}


def _match_token(lowered: str, alias: str) -> bool:
    if alias.isascii():
        return bool(re.search(rf"\b{re.escape(alias)}\b", lowered))
    return alias in lowered


def get_mandi_context(farmer_phone: str) -> dict[str, Any]:
    with get_db() as conn:
        row = conn.execute(
            "SELECT * FROM mandi_query_context WHERE farmer_phone = ?",
            (farmer_phone,),
        ).fetchone()
    return dict(row) if row else {}


def save_mandi_context(
    farmer_phone: str,
    commodity: str | None = None,
    market_name: str | None = None,
    district: str | None = None,
    state: str | None = None,
    variety: str | None = None,
) -> None:
    if not farmer_phone:
        return
    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO mandi_query_context (farmer_phone, commodity, market_name, district, state, variety, updated_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(farmer_phone) DO UPDATE SET
                commodity = COALESCE(excluded.commodity, mandi_query_context.commodity),
                market_name = COALESCE(excluded.market_name, mandi_query_context.market_name),
                district = COALESCE(excluded.district, mandi_query_context.district),
                state = COALESCE(excluded.state, mandi_query_context.state),
                variety = COALESCE(excluded.variety, mandi_query_context.variety),
                updated_at = excluded.updated_at
            """,
            (farmer_phone, commodity, market_name, district, state, variety, now_iso()),
        )


def parse_mandi_query(text: str, farmer_phone: str = "") -> dict[str, Any]:
    """Extract all 9 market-query parameters + follow-up context from natural language."""
    lowered = text.lower().strip()
    ctx = get_mandi_context(farmer_phone) if farmer_phone else {}

    # 1. Commodity detection
    commodity: str | None = None
    for key, aliases in MULTILINGUAL_COMMODITY_ALIASES.items():
        if any(_match_token(lowered, a) for a in aliases):
            commodity = key
            break

    ambiguous_hint: str | None = None
    if not commodity:
        for term, options in AMBIGUOUS_CROP_TERMS.items():
            if _match_token(lowered, term):
                ambiguous_hint = options
                break

    # 2. State detection
    state: str | None = None
    for st_name, aliases in INDIAN_STATES.items():
        if any(_match_token(lowered, a) for a in aliases):
            state = st_name
            break

    # 3. Market / district extraction (supports multiple markets for comparisons)
    markets: list[str] = []
    for m_key, aliases in MARKET_SPELLING_ALIASES.items():
        if any(_match_token(lowered, a) for a in aliases):
            if m_key not in markets:
                markets.append(m_key)

    # Also check for unknown/custom market phrase after "in <place>" or "<place> mandi"
    unknown_market_phrase: str | None = None
    if not markets and not state:
        m_in = re.search(r"\b(?:in|at|from|of)\s+([a-zA-Z\s]{3,30}?)(?:\s+mandi|\s+market|\s*\?|$)", text, re.IGNORECASE)
        if m_in:
            cand = m_in.group(1).strip()
            if cand.lower() not in {"india", "today", "yesterday", "last week"}:
                unknown_market_phrase = cand

    # 4. Query mode (compare, best_market, historical, single)
    is_compare = (
        len(markets) >= 2
        or any(k in lowered for k in ["compare", "comparison", "vs", "versus", "ஒப்பிடு", "तुलना"])
    )
    is_best = any(
        k in lowered
        for k in ["highest", "best market", "best mandi", "top price", "max price", "அதிக விலை", "சிறந்த சந்தை", "सबसे ज्यादा"]
    )
    days_back = 0
    requested_date_label = "today"
    if any(k in lowered for k in ["yesterday", "நேற்று", "कल"]):
        days_back = 2
        requested_date_label = (datetime.now(_IST) - timedelta(days=1)).strftime("%Y-%m-%d")
    elif any(k in lowered for k in ["last week", "past week", "7 day", "கடந்த வாரம்", "पिछले हफ्ते"]):
        days_back = 7
        requested_date_label = "last 7 days"
    elif any(k in lowered for k in ["last month", "30 day", "30-day", "trend", "கடந்த மாதம்", "पिछले महीने"]):
        days_back = 30
        requested_date_label = "last 30 days"
    is_historical = days_back > 0

    # 5. Variety / Grade / Unit
    variety = None
    for v in ["hybrid", "local", "desi", "nadu", "ponni", "samba", "faq", "small", "big"]:
        if _match_token(lowered, v):
            variety = v.title()
            break

    requested_unit = "quintal" if any(k in lowered for k in ["quintal", "குவிண்டால்", "क्विंटल"]) else "kg"

    # 6. Intelligent follow-up context inheritance
    used_followup = False
    if not commodity and not ambiguous_hint and ctx.get("commodity"):
        # Follow-up like "Compare it with Coimbatore" or "What about Coimbatore?"
        commodity = ctx["commodity"]
        used_followup = True

    if not markets and not state and not unknown_market_phrase and not is_best and ctx.get("market_name"):
        # Follow-up like "What about onion?" after "Tomato price in Koyambedu?"
        ctx_mkt = ctx["market_name"].lower()
        for m_key, aliases in MARKET_SPELLING_ALIASES.items():
            if m_key in ctx_mkt or any(a in ctx_mkt for a in aliases):
                markets = [m_key]
                used_followup = True
                break

    if is_compare and len(markets) == 1 and ctx.get("market_name"):
        # "Compare it with Coimbatore" -> add previous market
        ctx_mkt = ctx["market_name"].lower()
        for m_key, aliases in MARKET_SPELLING_ALIASES.items():
            if m_key in ctx_mkt or any(a in ctx_mkt for a in aliases):
                if m_key not in markets:
                    markets.insert(0, m_key)
                break

    return {
        "commodity": commodity,
        "ambiguous_hint": ambiguous_hint,
        "markets": markets,
        "unknown_market_phrase": unknown_market_phrase,
        "state": state,
        "variety": variety,
        "requested_unit": requested_unit,
        "is_compare": is_compare,
        "is_best": is_best,
        "is_historical": is_historical,
        "days_back": days_back,
        "requested_date_label": requested_date_label,
        "used_followup": used_followup,
    }


def _check_source_conflicts(records: list[dict[str, Any]]) -> bool:
    """Detect if two sources report significantly different modal prices (>20%) for same market/date."""
    if len(records) < 2:
        return False
    sources = {r.get("source", "") for r in records}
    if len(sources) < 2:
        return False
    prices = [float(r.get("modal_per_kg") or r.get("wholesale_per_kg") or 0) for r in records if (r.get("modal_per_kg") or r.get("wholesale_per_kg"))]
    if len(prices) < 2:
        return False
    return (max(prices) - min(prices)) / max(min(prices), 1.0) > 0.20


async def run_mandi_intelligence(
    text: str,
    farmer_phone: str = "",
) -> dict[str, Any]:
    """Execute full verified India-wide mandi price intelligence workflow."""
    seed_mandi_directory()
    parsed = parse_mandi_query(text, farmer_phone=farmer_phone)
    timestamp = now_iso()
    today_ist = datetime.now(_IST).strftime("%Y-%m-%d")

    # 1. Ambiguous crop clarification
    if parsed["ambiguous_hint"]:
        opts = parsed["ambiguous_hint"]
        return {
            "intent": "market_price",
            "live": False,
            "mode": "clarification",
            "source": "Query Disambiguation",
            "updated_at": timestamp,
            "reply_ta": f"தயவுசெய்து சரியான பயிரை குறிப்பிடவும்: {opts}.",
            "reply_en": f"Please clarify which specific crop you mean: {opts}.",
            "data": {"mode": "clarification", "options": opts},
        }

    commodity = parsed["commodity"] or "tomato"
    _, crop_ta, crop_en = COMMODITY_API_NAMES.get(commodity, (commodity.title(), commodity.title(), commodity.title()))

    # 2. Unknown / unverified market check
    if parsed["unknown_market_phrase"]:
        dir_hits = search_verified_mandis(parsed["unknown_market_phrase"], state_filter=parsed["state"])
        if not dir_hits:
            return {
                "intent": "market_price",
                "live": False,
                "mode": "market_not_found",
                "source": "Verified Mandi Directory",
                "crop": crop_en,
                "updated_at": timestamp,
                "reply_ta": (
                    f"{UNAVAILABLE_TAMIL_MSG}\n"
                    f"'{parsed['unknown_market_phrase']}' என்ற சந்தை சரிபார்க்கப்பட்ட தேசிய பட்டியலில் இல்லை. "
                    "காய்கறி/விளைபொருள் விலை அறிய கோயம்பேடு, மதுரை, கோயம்புத்தூர், தஞ்சாவூர், டெல்லி, இந்தூர் போன்ற சந்தைகளைக் கேட்கவும்."
                ),
                "reply_en": (
                    f"Market '{parsed['unknown_market_phrase']}' could not be identified in the verified AGMARKNET/State directory. "
                    "Try a verified market such as Koyambedu (Chennai), Coimbatore, Madurai, Thanjavur, Delhi (Azadpur), Pune, or Indore."
                ),
                "data": {"mode": "market_not_found"},
            }
        # Found in directory! Use its district/state
        first_hit = dir_hits[0]
        if first_hit.get("live_feed_slug"):
            parsed["markets"] = [first_hit["live_feed_slug"]]

    # 3. Historical Price Search
    if parsed["is_historical"]:
        target_mkt = parsed["markets"][0] if parsed["markets"] else None
        hist = fetch_historical_prices(
            commodity=crop_en,
            market_or_district=target_mkt,
            state_filter=parsed["state"],
            days_back=parsed["days_back"],
        )
        if not hist:
            return {
                "intent": "market_price",
                "live": False,
                "mode": "historical_unavailable",
                "source": "Verified Price History",
                "crop": crop_en,
                "updated_at": timestamp,
                "reply_ta": (
                    f"{UNAVAILABLE_TAMIL_MSG}\n"
                    f"{crop_ta} ({parsed['requested_date_label']}) வரலாற்று விலை பதிவுகள் தற்போது உள்ளூர் தரவுத்தளத்தில் இல்லை. "
                    "agmarknet.gov.in அல்லது data.gov.in-ல் பார்க்கவும்."
                ),
                "reply_en": (
                    f"Verified historical records for {crop_en} ({parsed['requested_date_label']}) are not available in the connected dataset. "
                    "We never fabricate historical prices. Check agmarknet.gov.in for archive reports."
                ),
                "data": {"mode": "historical_unavailable", "records": []},
            }
        return {
            "intent": "market_price",
            "live": True,
            "mode": "historical",
            "source": hist[0]["data_source"],
            "crop": crop_en,
            "updated_at": timestamp,
            "reply_ta": f"{crop_ta} வரலாற்று விலை பதிவுகள் ({parsed['requested_date_label']}): {len(hist)} பதிவுகள் கிடைத்தன.",
            "reply_en": f"Historical {crop_en} records ({parsed['requested_date_label']}): {len(hist)} verified record(s) found.",
            "data": {"mode": "historical", "crop_en": crop_en, "crop_ta": crop_ta, "range": parsed["requested_date_label"], "records": hist},
        }

    # 4. Multi-Market Comparison OR Best Market Identification
    if parsed["is_compare"] or parsed["is_best"]:
        if parsed["is_compare"] and len(parsed["markets"]) >= 2:
            target_slugs = parsed["markets"]
        elif parsed["state"] == "Tamil Nadu" or not parsed["state"]:
            target_slugs = ["koyambedu", "coimbatore", "madurai", "salem", "tiruchirappalli", "erode", "tirunelveli", "dindigul"]
        else:
            # All-India major reporting hubs
            target_slugs = ["delhi", "mumbai", "pune", "bangalore", "hyderabad", "indore", "koyambedu", "ahmedabad"]

        # Fetch concurrently from AGMARKNET (if key set) + Live Wholesale Feed
        agm_task = fetch_live_agmarknet_prices(commodity, state_filter=parsed["state"], limit=25)
        city_records = await fetch_live_city_commodity_records(commodity, target_slugs)
        agm_res = await agm_task

        combined: list[dict[str, Any]] = []
        if agm_res.get("live"):
            for r in agm_res["records"]:
                combined.append({
                    "market": f"{r['market']} ({r['district']})",
                    "district": r["district"],
                    "state": r["state"],
                    "arrival_date": r["arrival_date"],
                    "min_per_kg": r["min_per_kg"],
                    "max_per_kg": r["max_per_kg"],
                    "modal_per_kg": r["modal_per_kg"],
                    "min_per_quintal": r["min_per_quintal"],
                    "max_per_quintal": r["max_per_quintal"],
                    "modal_per_quintal": r["modal_per_quintal"],
                    "source": r["source"],
                })
        for r in city_records:
            combined.append({
                "market": r["market"],
                "district": r["district"],
                "state": r["state"],
                "arrival_date": r["arrival_date"],
                "min_per_kg": r["wholesale_per_kg"],
                "max_per_kg": r["wholesale_per_kg"],
                "modal_per_kg": r["wholesale_per_kg"],
                "min_per_quintal": r["wholesale_per_quintal_calc"],
                "max_per_quintal": r["wholesale_per_quintal_calc"],
                "modal_per_quintal": r["wholesale_per_quintal_calc"],
                "retail_range": r["retail_range"],
                "unit": r["unit"],
                "source": r["source"],
            })

        if not combined:
            return {
                "intent": "market_price",
                "live": False,
                "mode": "unavailable",
                "source": "Zero-Fabrication Guard",
                "crop": crop_en,
                "updated_at": timestamp,
                "reply_ta": UNAVAILABLE_TAMIL_MSG,
                "reply_en": f"Verified market price records for {crop_en} across the requested markets are currently unavailable.",
                "data": {"mode": "unavailable"},
            }

        best = max(combined, key=lambda x: x["modal_per_kg"])
        mode = "best_market" if parsed["is_best"] else "compare"
        if farmer_phone:
            save_mandi_context(farmer_phone, commodity=commodity, market_name=best["market"], district=best["district"], state=best["state"])

        return {
            "intent": "market_price",
            "live": True,
            "mode": mode,
            "source": combined[0]["source"],
            "crop": crop_en,
            "best_market": {"market_en": best["market"], "price": best["modal_per_kg"], "arrival_date": best["arrival_date"]},
            "updated_at": timestamp,
            "reply_ta": f"{crop_ta} சந்தை ஒப்பீடு ({len(combined)} சரிபார்க்கப்பட்ட சந்தைகள்): அதிகபட்ச விலை {best['market']} - ₹{best['modal_per_kg']}/கிலோ ({best['arrival_date']}).",
            "reply_en": (
                f"{crop_en} comparison across {len(combined)} verified market records: "
                f"Highest reported price among the verified records checked: {best['market']} at ₹{best['modal_per_kg']}/kg ({best['arrival_date']})."
            ),
            "data": {
                "mode": mode,
                "crop_en": crop_en,
                "crop_ta": crop_ta,
                "records_checked": len(combined),
                "records": combined,
                "best": best,
            },
        }

    # 5. Single Market / Commodity Lookup
    requested_slug = parsed["markets"][0] if parsed["markets"] else None
    dist_filter = None
    market_filter = None
    if requested_slug == "koyambedu":
        dist_filter = "Chennai"
        market_filter = "Koyambedu"
    elif requested_slug:
        dist_filter = requested_slug.title()

    agm_res = await fetch_live_agmarknet_prices(
        commodity,
        district_filter=dist_filter,
        state_filter=parsed["state"],
        market_filter=market_filter,
        variety_filter=parsed["variety"],
    )

    city_recs: list[dict[str, Any]] = []
    if requested_slug and requested_slug in LIVE_TN_MARKET_SLUGS:
        city_recs = await fetch_live_city_commodity_records(commodity, [requested_slug])
    elif not requested_slug and not parsed["state"]:
        # Default major hubs check
        city_recs = await fetch_live_city_commodity_records(commodity, ["koyambedu", "coimbatore", "madurai"])

    # Disambiguation note if user asked generic "Chennai" (multiple markets in Chennai)
    disambig_note_en = ""
    disambig_note_ta = ""
    if requested_slug == "chennai":
        chennai_mandis = search_verified_mandis("Chennai", state_filter="Tamil Nadu", limit=5)
        if len(chennai_mandis) > 1:
            names = ", ".join(m["official_name"] for m in chennai_mandis[:3])
            disambig_note_en = f"Chennai verified markets: {names}. Showing live report for Koyambedu Wholesale Market."
            disambig_note_ta = f"சென்னை சந்தைகள்: {names}. கோயம்பேடு மொத்த சந்தையின் நேரடி விலை கீழே:"

    # Check if both AGMARKNET and Live City Feed returned records with conflict
    if agm_res.get("live") and city_recs:
        merged_check = agm_res["records"][:1] + city_recs[:1]
        if _check_source_conflicts(merged_check):
            r_agm = agm_res["records"][0]
            r_city = city_recs[0]
            if farmer_phone:
                save_mandi_context(farmer_phone, commodity=commodity, market_name=r_agm["market"], district=r_agm["district"], state=r_agm["state"])
            return {
                "intent": "market_price",
                "live": True,
                "mode": "conflict_sources",
                "source": "AGMARKNET + Live Wholesale Feed",
                "crop": crop_en,
                "updated_at": timestamp,
                "reply_ta": (
                    f"{crop_ta} - இரு வேறு அதிகாரப்பூர்வ தரவுகள்:\n"
                    f"1) AGMARKNET ({r_agm['arrival_date']}): {r_agm['market']} - ₹{r_agm['modal_per_quintal']}/குவிண்டால் (₹{r_agm['modal_per_kg']}/கிலோ)\n"
                    f"2) நேரடி சந்தை ({r_city['arrival_date']}): {r_city['market']} - ₹{r_city['wholesale_per_kg']}/கிலோ"
                ),
                "reply_en": (
                    f"{crop_en} - Multiple verified sources reported different prices (shown separately):\n"
                    f"1) AGMARKNET ({r_agm['arrival_date']}): {r_agm['market']} - ₹{r_agm['modal_per_quintal']}/quintal (Calculated: ₹{r_agm['modal_per_kg']}/kg)\n"
                    f"2) Live Wholesale Feed ({r_city['arrival_date']}): {r_city['market']} - ₹{r_city['wholesale_per_kg']}/kg"
                ),
                "data": {"mode": "conflict_sources", "agmarknet": r_agm, "live_feed": r_city},
            }

    if agm_res.get("live"):
        rec = agm_res["records"][0]
        if farmer_phone:
            save_mandi_context(farmer_phone, commodity=commodity, market_name=rec["market"], district=rec["district"], state=rec["state"])
        is_stale = bool(rec["arrival_date"] and rec["arrival_date"] != today_ist)
        return {
            "intent": "market_price",
            "live": True,
            "mode": "agmarknet_single",
            "source": "AGMARKNET (data.gov.in)",
            "crop": crop_en,
            "best_market": {"market_en": rec["market"], "price": rec["modal_per_kg"], "arrival_date": rec["arrival_date"]},
            "updated_at": timestamp,
            "reply_ta": f"{rec['market']} ({rec['district']}, {rec['state']}) - {crop_ta}: ₹{rec['modal_per_quintal']}/குவிண்டால் (கணக்கீடு: ₹{rec['modal_per_kg']}/கிலோ), தேதி: {rec['arrival_date']}.",
            "reply_en": f"{rec['market']} ({rec['district']}, {rec['state']}) - {crop_en}: Modal ₹{rec['modal_per_quintal']}/quintal (Calculated: ₹{rec['modal_per_kg']}/kg), Arrival Date: {rec['arrival_date']}.",
            "data": {
                "mode": "agmarknet_single",
                "crop_en": crop_en,
                "crop_ta": crop_ta,
                "record": rec,
                "records": agm_res["records"],
                "is_stale": is_stale,
                "disambig_note_en": disambig_note_en,
                "disambig_note_ta": disambig_note_ta,
            },
        }

    if city_recs:
        rec = city_recs[0]
        if farmer_phone:
            save_mandi_context(farmer_phone, commodity=commodity, market_name=rec["market"], district=rec["district"], state=rec["state"])
        return {
            "intent": "market_price",
            "live": True,
            "mode": "live_wholesale_single",
            "source": rec["source"],
            "crop": crop_en,
            "best_market": {"market_en": rec["market"], "price": rec["wholesale_per_kg"], "arrival_date": rec["arrival_date"]},
            "updated_at": timestamp,
            "reply_ta": (
                f"{disambig_note_ta + ' ' if disambig_note_ta else ''}"
                f"{rec['market']} ({rec['district']}, {rec['state']}) - {crop_ta}: "
                f"மொத்த விலை ₹{rec['wholesale_per_kg']}/கிலோ (கணக்கீடு: ₹{rec['wholesale_per_quintal_calc']}/குவிண்டால்), "
                f"சில்லறை: {rec['retail_range']}, தேதி: {rec['arrival_date']}."
            ),
            "reply_en": (
                f"{disambig_note_en + ' ' if disambig_note_en else ''}"
                f"{rec['market']} ({rec['district']}, {rec['state']}) - {crop_en}: "
                f"Wholesale ₹{rec['wholesale_per_kg']}/kg (Calculated: ₹{rec['wholesale_per_quintal_calc']}/quintal), "
                f"Retail: {rec['retail_range']}, Date: {rec['arrival_date']}."
            ),
            "data": {
                "mode": "live_wholesale_single",
                "crop_en": crop_en,
                "crop_ta": crop_ta,
                "record": rec,
                "records": city_recs,
                "disambig_note_en": disambig_note_en,
                "disambig_note_ta": disambig_note_ta,
            },
        }

    # Zero-Fabrication Fallback (exact required Tamil message)
    return {
        "intent": "market_price",
        "live": False,
        "mode": "unavailable",
        "source": "Zero-Fabrication Guard",
        "crop": crop_en,
        "updated_at": timestamp,
        "reply_ta": (
            f"{UNAVAILABLE_TAMIL_MSG}\n"
            f"({crop_ta} - {requested_slug.title() if requested_slug else (parsed['state'] or 'தேர்ந்தெடுக்கப்பட்ட சந்தை')})\n"
            "அதிகாரப்பூர்வ போர்ட்டல்கள்: agmarknet.gov.in, enam.gov.in, data.gov.in."
        ),
        "reply_en": (
            f"Verified live price records for {crop_en}"
            f"{' in ' + requested_slug.title() if requested_slug else ''} are currently unavailable from the connected official feeds. "
            "No estimated prices are generated. Check agmarknet.gov.in or enam.gov.in."
        ),
        "data": {"mode": "unavailable"},
    }
