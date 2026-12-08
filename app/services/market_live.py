"""Live Tamil Nadu & India Market Price Service.

Priority order (zero fabricated prices):
1. Official Govt of India Agmarknet API (data.gov.in) when DATA_GOV_API_KEY is set.
2. Live public Tamil Nadu district & Koyambedu market tables (vegetablemarketprice.com)
   reporting today's Wholesale & Retail prices per kg across TN hubs.
3. Zero-Fabrication Fallback: never present static demo numbers as live today's rates.
"""

import asyncio
import html
import re
import time
from datetime import datetime, timezone, timedelta
from typing import Any

from app.config import get_settings
from app.database import get_db, now_iso
from app.services.http_pool import get_http_client

_MARKET_TABLE_CACHE: dict[str, tuple[float, list[dict[str, Any]]]] = {}
_MARKET_TTL_SECONDS = 900.0
_IST = timezone(timedelta(hours=5, minutes=30))

AGMARKNET_RESOURCE_ID = "9ef84268-d588-465a-a308-a864a43d0070"

COMMODITY_API_NAMES: dict[str, tuple[str, str, str]] = {
    "tomato": ("Tomato", "தக்காளி", "Tomato"),
    "onion": ("Onion", "வெங்காயம்", "Onion"),
    "paddy": ("Paddy(Dhan)(Common)", "நெல்", "Paddy"),
    "wheat": ("Wheat", "கோதுமை", "Wheat"),
    "maize": ("Maize", "மக்காச்சோளம்", "Maize"),
    "groundnut": ("Groundnut", "நிலக்கடலை", "Groundnut"),
    "cotton": ("Cotton", "பருத்தி", "Cotton"),
    "soybean": ("Soyabean", "சோயாபீன்", "Soybean"),
    "mustard": ("Mustard", "கடுகு", "Mustard"),
    "chickpea": ("Bengal Gram(Gram)(Whole)", "கொண்டைக்கடலை", "Chickpea"),
    "black_gram": ("Black Gram (Urd Beans)(Whole)", "உளுந்து", "Black Gram"),
    "green_gram": ("Green Gram (Moong)(Whole)", "பாசிப்பயறு", "Green Gram"),
    "banana": ("Banana", "வாழை", "Banana"),
    "turmeric": ("Turmeric", "மஞ்சள்", "Turmeric"),
    "potato": ("Potato", "உருளைக்கிழங்கு", "Potato"),
    "chilli": ("Green Chilli", "பச்சை மிளகாய்", "Green Chilli"),
    "brinjal": ("Brinjal", "கத்தரிக்காய்", "Brinjal"),
    "carrot": ("Carrot", "கேரட்", "Carrot"),
    "cabbage": ("Cabbage", "முட்டைக்கோஸ்", "Cabbage"),
    "cauliflower": ("Cauliflower", "காலிஃபிளவர்", "Cauliflower"),
    "garlic": ("Garlic", "பூண்டு", "Garlic"),
    "ginger": ("Ginger(Green)", "இஞ்சி", "Ginger"),
    "coconut": ("Coconut", "தேங்காய்", "Coconut"),
    "lemon": ("Lemon", "எலுமிச்சை", "Lemon"),
    "okra": ("Bhindi(Ladies Finger)", "வெண்டைக்காய்", "Ladies Finger"),
    "drumstick": ("Drumstick", "முருங்கைக்காய்", "Drumstick"),
}

# Backward-compatible TN slugs + All-India live wholesale/retail feed slugs
LIVE_TN_MARKET_SLUGS: dict[str, tuple[str, str, str]] = {
    "koyambedu": ("koyambedu", "Koyambedu Wholesale Market (Chennai)", "சென்னை கோயம்பேடு சந்தை"),
    "chennai": ("chennai", "Chennai (Koyambedu)", "சென்னை (கோயம்பேடு)"),
    "madurai": ("madurai", "Madurai", "மதுரை"),
    "coimbatore": ("coimbatore", "Coimbatore", "கோயம்புத்தூர்"),
    "tenkasi": ("tenkasi", "Tenkasi", "தென்காசி"),
    "salem": ("salem", "Salem", "சேலம்"),
    "trichy": ("tiruchirappalli", "Trichy", "திருச்சி"),
    "tiruchirappalli": ("tiruchirappalli", "Trichy", "திருச்சி"),
    "thanjavur": ("thanjavur", "Thanjavur", "தஞ்சாவூர்"),
    "erode": ("erode", "Erode", "ஈரோடு"),
    "tirunelveli": ("tirunelveli", "Tirunelveli", "திருநெல்வேலி"),
    "dindigul": ("dindigul", "Dindigul", "திண்டுக்கல்"),
    "vellore": ("vellore", "Vellore", "வேலூர்"),
    "thoothukudi": ("thoothukudi", "Thoothukudi", "தூத்துக்குடி"),
    "tamilnadu": ("tamilnadu", "Tamil Nadu Average", "தமிழ்நாடு"),
    # Pan-India live hubs
    "delhi": ("delhi", "Delhi (Azadpur / Wholesale)", "டெல்லி"),
    "mumbai": ("mumbai", "Mumbai (Vashi APMC)", "மும்பை"),
    "pune": ("pune", "Pune (Gultekdi APMC)", "புனே"),
    "hyderabad": ("hyderabad", "Hyderabad (Bowenpally)", "ஹைதராபாத்"),
    "bangalore": ("bangalore", "Bengaluru (Yeshwanthpur)", "பெங்களூரு"),
    "bengaluru": ("bangalore", "Bengaluru (Yeshwanthpur)", "பெங்களூரு"),
    "mysore": ("mysore", "Mysuru", "மைசூர்"),
    "ahmedabad": ("ahmedabad", "Ahmedabad", "அகமதாபாத்"),
    "kolkata": ("kolkata", "Kolkata", "கொல்கத்தா"),
    "jaipur": ("jaipur", "Jaipur", "ஜெய்ப்பூர்"),
    "lucknow": ("lucknow", "Lucknow", "லக்னோ"),
    "indore": ("indore", "Indore", "இந்தூர்"),
    "vijayawada": ("vijayawada", "Vijayawada", "விஜயவாடா"),
    "visakhapatnam": ("visakhapatnam", "Visakhapatnam", "விசாகப்பட்டினம்"),
    "maharashtra": ("maharashtra", "Maharashtra Average", "மகாராஷ்டிரா"),
    "karnataka": ("karnataka", "Karnataka Average", "கர்நாடகா"),
    "andhrapradesh": ("andhrapradesh", "Andhra Pradesh Average", "ஆந்திரப் பிரதேசம்"),
    "telangana": ("telangana", "Telangana Average", "தெலுங்கானா"),
    "kerala": ("kerala", "Kerala Average", "கேரளா"),
    "uttarpradesh": ("uttarpradesh", "Uttar Pradesh Average", "உத்தரப் பிரதேசம்"),
}

LIVE_SLUG_GEO: dict[str, tuple[str, str]] = {
    "koyambedu": ("Chennai", "Tamil Nadu"),
    "chennai": ("Chennai", "Tamil Nadu"),
    "madurai": ("Madurai", "Tamil Nadu"),
    "coimbatore": ("Coimbatore", "Tamil Nadu"),
    "tenkasi": ("Tenkasi", "Tamil Nadu"),
    "salem": ("Salem", "Tamil Nadu"),
    "tiruchirappalli": ("Tiruchirappalli", "Tamil Nadu"),
    "trichy": ("Tiruchirappalli", "Tamil Nadu"),
    "thanjavur": ("Thanjavur", "Tamil Nadu"),
    "erode": ("Erode", "Tamil Nadu"),
    "tirunelveli": ("Tirunelveli", "Tamil Nadu"),
    "dindigul": ("Dindigul", "Tamil Nadu"),
    "vellore": ("Vellore", "Tamil Nadu"),
    "thoothukudi": ("Thoothukudi", "Tamil Nadu"),
    "delhi": ("North Delhi", "NCT of Delhi"),
    "mumbai": ("Mumbai", "Maharashtra"),
    "pune": ("Pune", "Maharashtra"),
    "hyderabad": ("Hyderabad", "Telangana"),
    "bangalore": ("Bengaluru", "Karnataka"),
    "bengaluru": ("Bengaluru", "Karnataka"),
    "mysore": ("Mysuru", "Karnataka"),
    "ahmedabad": ("Ahmedabad", "Gujarat"),
    "kolkata": ("Kolkata", "West Bengal"),
    "jaipur": ("Jaipur", "Rajasthan"),
    "lucknow": ("Lucknow", "Uttar Pradesh"),
    "indore": ("Indore", "Madhya Pradesh"),
    "vijayawada": ("NTR (Krishna)", "Andhra Pradesh"),
    "visakhapatnam": ("Visakhapatnam", "Andhra Pradesh"),
}

_COMPARE_HUBS = ["koyambedu", "madurai", "coimbatore", "tenkasi"]

_VEG_SEARCH_TERMS: dict[str, list[str]] = {
    "tomato": ["tomato"],
    "onion": ["onion small", "onion big", "onion"],
    "banana": ["raw banana", "banana"],
    "potato": ["potato"],
    "chilli": ["green chilli"],
    "brinjal": ["brinjal"],
    "carrot": ["carrot"],
    "beans": ["beans"],
    "ladies finger": ["ladies finger", "bhindi"],
    "okra": ["ladies finger"],
    "drumstick": ["drumstick"],
    "cabbage": ["cabbage"],
    "garlic": ["garlic"],
    "ginger": ["ginger"],
    "lemon": ["lemon"],
    "coconut": ["coconut"],
    "beetroot": ["beetroot"],
    "cauliflower": ["cauliflower"],
}


def _record_verified_prices_to_history(records: list[dict[str, Any]], data_source: str) -> None:
    """Persist verified official/live price observations for historical trend lookups."""
    if not records:
        return
    ts = now_iso()
    try:
        with get_db() as conn:
            for r in records:
                conn.execute(
                    """
                    INSERT INTO mandi_price_history (
                        market_id, market_name, district, state, commodity,
                        variety, grade, arrival_date, min_price, max_price,
                        modal_price, price_unit, arrival_qty, arrival_unit,
                        data_source, fetched_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    ON CONFLICT(market_name, district, state, commodity, variety, arrival_date, data_source)
                    DO UPDATE SET
                        min_price = excluded.min_price,
                        max_price = excluded.max_price,
                        modal_price = excluded.modal_price,
                        fetched_at = excluded.fetched_at
                    """,
                    (
                        r.get("market_id"),
                        r.get("market", "Unknown Market"),
                        r.get("district", ""),
                        r.get("state", ""),
                        r.get("commodity", ""),
                        r.get("variety", "FAQ"),
                        r.get("grade", "FAQ"),
                        r.get("arrival_date", ts[:10]),
                        r.get("min_price"),
                        r.get("max_price"),
                        r.get("modal_price"),
                        r.get("price_unit", "INR/quintal"),
                        r.get("arrival_qty"),
                        r.get("arrival_unit"),
                        data_source,
                        ts,
                    ),
                )
    except Exception:
        pass


def fetch_historical_prices(
    commodity: str,
    market_or_district: str | None = None,
    state_filter: str | None = None,
    days_back: int = 7,
) -> list[dict[str, Any]]:
    """Query verified historical price observations stored in SQLite."""
    cutoff = (datetime.now(_IST) - timedelta(days=days_back)).strftime("%Y-%m-%d")
    with get_db() as conn:
        sql = "SELECT * FROM mandi_price_history WHERE lower(commodity) LIKE ? AND arrival_date >= ?"
        params: list[Any] = [f"%{commodity.lower()}%", cutoff]
        if market_or_district:
            sql += " AND (lower(market_name) LIKE ? OR lower(district) LIKE ?)"
            pat = f"%{market_or_district.lower()}%"
            params.extend([pat, pat])
        if state_filter:
            sql += " AND lower(state) LIKE ?"
            params.append(f"%{state_filter.lower()}%")
        sql += " ORDER BY arrival_date DESC, id DESC LIMIT 30"
        rows = conn.execute(sql, params).fetchall()
    return [dict(r) for r in rows]


async def fetch_live_agmarknet_prices(
    crop_key: str,
    district_filter: str | None = None,
    state_filter: str | None = None,
    market_filter: str | None = None,
    arrival_date_filter: str | None = None,
    variety_filter: str | None = None,
    limit: int = 20,
) -> dict[str, Any]:
    """Fetch verified wholesale mandi prices from Govt of India Agmarknet API."""
    settings = get_settings()
    commodity_api, crop_ta, crop_en = COMMODITY_API_NAMES.get(
        crop_key,
        (crop_key.title(), crop_key.title(), crop_key.title()),
    )
    if not settings.data_gov_api_key:
        return {
            "live": False,
            "reason": "no_api_key",
            "crop_ta": crop_ta,
            "crop_en": crop_en,
            "records": [],
        }

    url = f"https://api.data.gov.in/resource/{AGMARKNET_RESOURCE_ID}"
    params: dict[str, str | int] = {
        "api-key": settings.data_gov_api_key,
        "format": "json",
        "limit": limit,
        "filters[commodity]": commodity_api,
    }
    if state_filter:
        params["filters[state]"] = state_filter.title()
    if district_filter:
        params["filters[district]"] = district_filter.title()
    if market_filter:
        params["filters[market]"] = market_filter.title()
    if arrival_date_filter:
        params["filters[arrival_date]"] = arrival_date_filter
    if variety_filter:
        params["filters[variety]"] = variety_filter

    try:
        client = get_http_client(timeout=8.0)
        resp = await client.get(url, params=params)
        resp.raise_for_status()
        records = resp.json().get("records") or []

        # Only broaden if no specific market/district/date was requested
        if not records and not market_filter and not district_filter and not arrival_date_filter and state_filter:
            params.pop("filters[state]", None)
            resp = await client.get(url, params=params)
            resp.raise_for_status()
            records = resp.json().get("records") or []

        parsed: list[dict[str, Any]] = []
        history_rows: list[dict[str, Any]] = []
        for rec in records[:limit]:
            modal_q = float(rec.get("modal_price") or 0)
            min_q = float(rec.get("min_price") or 0)
            max_q = float(rec.get("max_price") or 0)
            if modal_q <= 0:
                continue
            item = {
                "market": rec.get("market", "Unknown Market"),
                "district": rec.get("district", ""),
                "state": rec.get("state", ""),
                "commodity": rec.get("commodity", crop_en),
                "variety": rec.get("variety", "FAQ"),
                "grade": rec.get("grade", "FAQ"),
                "arrival_date": rec.get("arrival_date", ""),
                "arrival_qty": rec.get("arrival_qty"),
                "arrival_unit": rec.get("arrival_unit", "Tonnes") if rec.get("arrival_qty") else None,
                "modal_per_kg": round(modal_q / 100.0, 2),
                "min_per_kg": round(min_q / 100.0, 2),
                "max_per_kg": round(max_q / 100.0, 2),
                "min_per_quintal": int(min_q),
                "max_per_quintal": int(max_q),
                "modal_per_quintal": int(modal_q),
                "unit": "quintal",
                "source": "AGMARKNET (data.gov.in)",
            }
            parsed.append(item)
            history_rows.append(
                {
                    "market": item["market"],
                    "district": item["district"],
                    "state": item["state"],
                    "commodity": crop_en,
                    "variety": item["variety"],
                    "grade": item["grade"],
                    "arrival_date": item["arrival_date"],
                    "min_price": min_q,
                    "max_price": max_q,
                    "modal_price": modal_q,
                    "price_unit": "INR/quintal",
                    "arrival_qty": item["arrival_qty"],
                    "arrival_unit": item["arrival_unit"],
                }
            )

        _record_verified_prices_to_history(history_rows, "AGMARKNET (data.gov.in)")
        return {
            "live": len(parsed) > 0,
            "reason": "ok" if parsed else "no_records",
            "crop_ta": crop_ta,
            "crop_en": crop_en,
            "records": parsed,
        }
    except Exception:
        return {
            "live": False,
            "reason": "api_error",
            "crop_ta": crop_ta,
            "crop_en": crop_en,
            "records": [],
        }


def _parse_veg_table(page_html: str) -> list[dict[str, Any]]:
    rows = re.findall(r"<tr[^>]*>\s*<td[^>]*>.*?</tr>", page_html, re.S)
    items: list[dict[str, Any]] = []
    for row in rows:
        cols = [
            html.unescape(re.sub(r"<[^>]+>", "", c)).strip()
            for c in re.findall(r"<t[dh][^>]*>(.*?)</t[dh]>", row, re.S)
        ]
        # Format: ['', 'Tomato (தக்காளி)', '₹30', '₹33 - 39', '1kg']
        if len(cols) >= 5 and cols[1] and "₹" in cols[2]:
            wholesale_num_m = re.search(r"(\d+(?:\.\d+)?)", cols[2])
            if not wholesale_num_m:
                continue
            items.append(
                {
                    "name": cols[1],
                    "wholesale": cols[2],
                    "wholesale_num": float(wholesale_num_m.group(1)),
                    "retail": cols[3],
                    "unit": cols[4] or "1kg",
                }
            )
    return items


async def _fetch_single_tn_market_table(slug: str) -> list[dict[str, Any]]:
    cached = _MARKET_TABLE_CACHE.get(slug)
    if cached and (time.monotonic() - cached[0]) < _MARKET_TTL_SECONDS:
        return cached[1]

    url = f"https://vegetablemarketprice.com/market/{slug}/today"
    try:
        client = get_http_client(timeout=8.0)
        resp = await client.get(url, headers={"User-Agent": "Mozilla/5.0"}, follow_redirects=True)
        resp.raise_for_status()
        parsed = _parse_veg_table(resp.text)
        if parsed:
            _MARKET_TABLE_CACHE[slug] = (time.monotonic(), parsed)
        return parsed
    except Exception:
        return []


async def fetch_live_tn_vegetable_prices(
    query_text: str,
    crop_hint: str | None = None,
    market_slug: str | None = None,
) -> dict[str, Any]:
    """Fetch live today's wholesale & retail vegetable prices for TN districts / Koyambedu."""
    lowered = query_text.lower()

    # Check if user asked for a specific vegetable item even if not in top 5 crops
    specific_terms: list[str] = []
    for k, terms in _VEG_SEARCH_TERMS.items():
        if k in lowered:
            specific_terms = terms
            break
    if not specific_terms and crop_hint and crop_hint in _VEG_SEARCH_TERMS:
        specific_terms = _VEG_SEARCH_TERMS[crop_hint]

    # Case 1: Specific market overview (e.g. "Koyambedu Market prize", "Tenkasi vegetable price")
    if market_slug and market_slug in LIVE_TN_MARKET_SLUGS:
        slug, market_en, market_ta = LIVE_TN_MARKET_SLUGS[market_slug]
        rows = await _fetch_single_tn_market_table(slug)
        if not rows:
            return {"live": False, "mode": "market_overview", "market_en": market_en, "items": []}

        if specific_terms and any(t in lowered for t in _VEG_SEARCH_TERMS) or (
            crop_hint and any(alias in lowered for alias in ["tomato", "thakkali", "தக்காளி", "onion", "vengayam", "வெங்காயம்", "banana", "vazhai", "வாழை"])
        ):
            matched = [
                r for r in rows if any(term in r["name"].lower() for term in specific_terms)
            ]
            selected = matched[:5] if matched else rows[:6]
        else:
            # Top 18 important Tamil Nadu staple crops & vegetables
            priority = [
                "onion big", "onion small", "tomato", "potato", "green chilli",
                "brinjal (", "ladies finger", "drumsticks", "carrot", "cabbage",
                "cauliflower", "french beans", "beetroot", "bitter gourd",
                "raw banana", "coconut", "garlic", "ginger",
            ]
            selected: list[dict[str, Any]] = []
            seen_names: set[str] = set()
            for p in priority:
                match = next((r for r in rows if p in r["name"].lower() and r["name"] not in seen_names), None)
                if match:
                    selected.append(match)
                    seen_names.add(match["name"])
            for r in rows:
                if len(selected) >= 18:
                    break
                if r["name"] not in seen_names:
                    selected.append(r)
                    seen_names.add(r["name"])

        return {
            "live": True,
            "mode": "market_overview",
            "market_en": market_en,
            "market_ta": market_ta,
            "items": selected[:18],
        }

    # Case 2: Specific crop across major Tamil Nadu hubs
    if specific_terms:
        tables = await asyncio.gather(*(_fetch_single_tn_market_table(h) for h in _COMPARE_HUBS))
        hub_rows: list[dict[str, Any]] = []
        for hub_slug, rows in zip(_COMPARE_HUBS, tables):
            _, hub_en, hub_ta = LIVE_TN_MARKET_SLUGS[hub_slug]
            match = next((r for r in rows if any(term in r["name"].lower() for term in specific_terms)), None)
            if match:
                hub_rows.append(
                    {
                        "market_en": hub_en,
                        "market_ta": hub_ta,
                        "item_name": match["name"],
                        "wholesale": match["wholesale"],
                        "wholesale_num": match["wholesale_num"],
                        "retail": match["retail"],
                        "unit": match["unit"],
                    }
                )
        return {
            "live": len(hub_rows) > 0,
            "mode": "crop_compare",
            "items": hub_rows,
        }

    return {"live": False, "mode": "none", "items": []}


async def fetch_live_city_commodity_records(
    crop_key: str,
    market_slugs: list[str],
) -> list[dict[str, Any]]:
    """Concurrently fetch verified live wholesale rates for a crop across specific Indian market slugs."""
    terms = _VEG_SEARCH_TERMS.get(crop_key)
    if not terms:
        return []

    valid_slugs = [s for s in market_slugs if s in LIVE_TN_MARKET_SLUGS]
    if not valid_slugs:
        return []

    tables = await asyncio.gather(*(_fetch_single_tn_market_table(LIVE_TN_MARKET_SLUGS[s][0]) for s in valid_slugs))
    today_ist = datetime.now(_IST).strftime("%Y-%m-%d")
    results: list[dict[str, Any]] = []
    history_rows: list[dict[str, Any]] = []

    for slug_key, rows in zip(valid_slugs, tables):
        canonical_slug, market_en, market_ta = LIVE_TN_MARKET_SLUGS[slug_key]
        district, state = LIVE_SLUG_GEO.get(canonical_slug, (market_en.split("(")[0].strip(), "India"))
        match = next((r for r in rows if any(t in r["name"].lower() for t in terms)), None)
        if not match:
            continue
        wholesale_kg = float(match["wholesale_num"])
        retail_range = match["retail"]
        unit_label = match.get("unit") or "1kg"
        if "kg" not in unit_label.lower():
            continue  # Skip unexpected/unclear unit instead of guessing conversion
        rec = {
            "market": market_en,
            "market_ta": market_ta,
            "slug": canonical_slug,
            "district": district,
            "state": state,
            "commodity": crop_key.title(),
            "item_name": match["name"],
            "variety": "FAQ / Local",
            "arrival_date": today_ist,
            "wholesale_per_kg": wholesale_kg,
            "wholesale_per_quintal_calc": int(round(wholesale_kg * 100)),
            "retail_range": retail_range,
            "unit": unit_label,
            "source": "Live State/City Wholesale Feed (vegetablemarketprice.com)",
        }
        results.append(rec)
        history_rows.append(
            {
                "market": market_en,
                "district": district,
                "state": state,
                "commodity": crop_key.title(),
                "variety": "FAQ",
                "grade": "FAQ",
                "arrival_date": today_ist,
                "min_price": wholesale_kg,
                "max_price": wholesale_kg,
                "modal_price": wholesale_kg,
                "price_unit": "INR/kg",
                "arrival_qty": None,
                "arrival_unit": None,
            }
        )

    _record_verified_prices_to_history(history_rows, "Live Wholesale Feed")
    return results
