"""Separate response-presentation layer for professional multilingual WhatsApp formatting.

Tamil is the default response language, with clean, structured English, Telugu,
Kannada, and Malayalam translation support and a consistent language choice footer.
"""

import re
from typing import Any

from app.services.multilingual import translate_formatted_message

_DIVIDER = "━━━━━━━━━━━━━━"

LANGUAGE_FOOTER = (
    f"{_DIVIDER}\n\n"
    "🌐 *இந்த தகவலை வேறு மொழியில் படிக்க விரும்புகிறீர்களா?*\n\n"
    "1️⃣ English\n"
    "2️⃣ తెలుగు (Telugu)\n"
    "3️⃣ ಕನ್ನಡ (Kannada)\n"
    "4️⃣ മലയാളം (Malayalam)\n\n"
    "💬 *மொழியைத் தேர்வு செய்யுங்கள்.*"
)

_ITEM_EMOJI_MAP = {
    "onion": "🧅",
    "tomato": "🍅",
    "chilli": "🌶️",
    "potato": "🥔",
    "banana": "🍌",
    "brinjal": "🍆",
    "carrot": "🥕",
    "cabbage": "🥬",
    "cauliflower": "🥦",
    "amaranth": "🥬",
    "lemon": "🍋",
    "coconut": "🥥",
    "ginger": "🫚",
    "garlic": "🧄",
    "beans": "🫛",
    "peas": "🫛",
    "ladies finger": "🌱",
    "drumstick": "🌱",
    "gourd": "🥒",
    "cucumber": "🥒",
    "beetroot": "🫒",
}


def sanitize_whatsapp_markdown(text: str) -> str:
    """Enforce WhatsApp markdown rules: *single-asterisk* bold, no # headings, no HTML."""
    if not text:
        return ""
    cleaned = re.sub(r"\*\*(.+?)\*\*", r"*\1*", text)
    cleaned = re.sub(r"^#{1,6}\s*(.+)$", lambda m: f"*{m.group(1).strip()}*", cleaned, flags=re.MULTILINE)
    cleaned = re.sub(r"<[^>]+>", "", cleaned)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()


def _item_emoji(name: str) -> str:
    lowered = name.lower()
    for key, emoji in _ITEM_EMOJI_MAP.items():
        if key in lowered:
            return emoji
    return "🌱"


def _extract_tamil_name(bilingual_name: str) -> str:
    """Extract Tamil label from formats like 'Onion Big (பெரிய வெங்காயம்)'."""
    m = re.search(r"\(([^()]+)\)\s*$", bilingual_name)
    if m and re.search(r"[\u0b80-\u0bff]", m.group(1)):
        return m.group(1).strip()
    return bilingual_name


def _format_market_price(reply: dict[str, Any], lang: str = "ta") -> str:
    is_ta = lang == "ta"
    if not reply.get("live"):
        heading = "🌾 *இன்றைய சந்தை விலை நிலை*" if is_ta else "🌾 *AGRICULTURAL MARKET PRICE STATUS*"
        body = reply.get("reply_ta", "") if is_ta else reply.get("reply_en", "")
        return sanitize_whatsapp_markdown(f"{heading}\n\n{body}")

    data = reply.get("data") or {}
    mode = data.get("mode", "") if isinstance(data, dict) else ""
    date_str = str(reply.get("updated_at") or "")[:10]

    # Case A: Single Verified Mandi Report (AGMARKNET or Live City Wholesale Feed)
    if mode in {"agmarknet_single", "live_wholesale_single"} and data.get("record"):
        rec = data["record"]
        crop_en = str(data.get("crop_en", reply.get("crop", "Crop"))).upper()
        crop_ta = data.get("crop_ta", crop_en)
        emoji = _item_emoji(crop_en)
        arrival_date = rec.get("arrival_date") or date_str
        disambig = data.get("disambig_note_ta" if is_ta else "disambig_note_en") or ""
        stale_note = ""
        if data.get("is_stale"):
            stale_note = (
                f"\n⚠️ *குறிப்பு:* இது சமீபத்திய கிடைக்கக்கூடிய பதிவு ({arrival_date}); இன்றைய நேரடி பதிவு அல்ல."
                if is_ta
                else f"\n⚠️ *Freshness Note:* Latest available verified record ({arrival_date}), not today's live trade."
            )

        if mode == "agmarknet_single":
            price_lines = (
                f"- குறைந்தபட்ச விலை: ₹{rec['min_per_quintal']}/குவிண்டால் (கணக்கீடு: ₹{rec['min_per_kg']}/கிலோ)\n"
                f"- அதிகபட்ச விலை: ₹{rec['max_per_quintal']}/குவிண்டால் (கணக்கீடு: ₹{rec['max_per_kg']}/கிலோ)\n"
                f"- சராசரி (Modal) விலை: ₹{rec['modal_per_quintal']}/குவிண்டால் (கணக்கீடு: ₹{rec['modal_per_kg']}/கிலோ)"
                if is_ta
                else
                f"- Minimum Price: ₹{rec['min_per_quintal']}/quintal (Calculated: ₹{rec['min_per_kg']}/kg)\n"
                f"- Maximum Price: ₹{rec['max_per_quintal']}/quintal (Calculated: ₹{rec['max_per_kg']}/kg)\n"
                f"- Modal Price: ₹{rec['modal_per_quintal']}/quintal (Calculated: ₹{rec['modal_per_kg']}/kg)"
            )
        else:
            price_lines = (
                f"- மொத்த விலை (Wholesale): ₹{rec['wholesale_per_kg']}/கிலோ (கணக்கீடு: ₹{rec['wholesale_per_quintal_calc']}/குவிண்டால்)\n"
                f"- சில்லறை வரம்பு (Retail): {rec['retail_range']}"
                if is_ta
                else
                f"- Wholesale Price: ₹{rec['wholesale_per_kg']}/kg (Calculated: ₹{rec['wholesale_per_quintal_calc']}/quintal)\n"
                f"- Retail Range: {rec['retail_range']}"
            )

        variety_line = f"\n🌱 {'ரகம்' if is_ta else 'Variety'}: {rec['variety']}" if rec.get("variety") else ""
        arrival_line = (
            f"\n\n📦 *{'சந்தை வரத்து' if is_ta else 'Market Arrival'}:* {rec['arrival_qty']} {rec.get('arrival_unit') or 'Tonnes'}"
            if rec.get("arrival_qty")
            else ""
        )
        source_name = rec.get("source") or reply.get("source") or "AGMARKNET"

        if is_ta:
            return sanitize_whatsapp_markdown(
                f"{disambig + chr(10) + chr(10) if disambig else ''}"
                "🌾 *வேளாண் சந்தை விலை அறிக்கை*\n\n"
                f"📍 *சந்தை:* {rec['market']}\n"
                f"🏙️ *மாவட்டம்:* {rec['district']}\n"
                f"📌 *மாநிலம்:* {rec['state']}\n"
                f"📅 *வரத்து தேதி:* {arrival_date}\n\n"
                f"{_DIVIDER}\n\n"
                f"{emoji} *பயிர்: {crop_ta}*{variety_line}\n\n"
                "💰 *விலை விவரம்*\n\n"
                f"{price_lines}{arrival_line}\n\n"
                f"{_DIVIDER}\n\n"
                "📊 *விலை விளக்கம்*\n"
                "Modal விலை என்பது சந்தையில் அதிக அளவு வர்த்தகம் நடைபெற்ற விலையாகும்.\n\n"
                "💡 *விவசாயி தகவல்:*\n"
                "தரம், ஈரப்பதம், மற்றும் வரத்து அளவைப் பொறுத்து விற்பனை விலை மாறுபடலாம்.\n\n"
                f"🔎 *தரவு மூலம்:* {source_name}\n"
                f"📅 *தரவு புதுப்பிப்பு:* {arrival_date}{stale_note}"
            )
        return sanitize_whatsapp_markdown(
            f"{disambig + chr(10) + chr(10) if disambig else ''}"
            "🌾 *AGRICULTURAL MARKET PRICE REPORT*\n\n"
            f"📍 *Market:* {rec['market']}\n"
            f"🏙️ *District:* {rec['district']}\n"
            f"📌 *State:* {rec['state']}\n"
            f"📅 *Arrival Date:* {arrival_date}\n\n"
            f"{_DIVIDER}\n\n"
            f"{emoji} *COMMODITY: {crop_en}*{variety_line}\n\n"
            "💰 *PRICE DETAILS*\n\n"
            f"{price_lines}{arrival_line}\n\n"
            f"{_DIVIDER}\n\n"
            "📊 *PRICE EXPLANATION*\n"
            "The modal price is the reported price at which the largest quantity was traded, where provided by the source.\n\n"
            "💡 *Farmer Information:*\n"
            "Actual farm-gate realization depends on crop grade, moisture, transport cost, and buyer demand.\n\n"
            f"🔎 *Data Source:* {source_name}\n"
            f"📅 *Data Updated:* {arrival_date}{stale_note}"
        )

    # Case B: Multi-Market Comparison & Best Market Identification
    if mode in {"compare", "best_market"} and data.get("records"):
        records = data["records"]
        crop_en = str(data.get("crop_en", "Crop")).upper()
        crop_ta = data.get("crop_ta", crop_en)
        best = data.get("best") or {}
        checked = data.get("records_checked", len(records))
        table_rows = [
            f"| {r['market']} | ₹{r['min_per_kg']}/kg | ₹{r['max_per_kg']}/kg | ₹{r['modal_per_kg']}/kg | {r['arrival_date']} |"
            for r in records[:10]
        ]
        table_block = (
            "| Market | Minimum | Maximum | Modal | Date |\n"
            "|---|---:|---:|---:|---|\n"
            + "\n".join(table_rows)
        )
        if is_ta:
            return sanitize_whatsapp_markdown(
                f"🌾 *{crop_ta} சந்தை விலை ஒப்பீடு*\n\n"
                f"{table_block}\n\n"
                f"🏆 *சரிபார்க்கப்பட்ட {checked} சந்தைகளில் அதிகபட்ச விலை:*\n"
                f"*{best.get('market', '')}* — *₹{best.get('modal_per_kg', '')}/கிலோ* (தேதி: {best.get('arrival_date', date_str)})\n\n"
                "📌 *குறிப்பு:* தரம், போக்குவரத்து செலவு மற்றும் சந்தை தேவையைப் பொறுத்து இறுதி விலை மாறுபடலாம்."
            )
        return sanitize_whatsapp_markdown(
            f"🌾 *{crop_en} MARKET PRICE COMPARISON*\n\n"
            f"{table_block}\n\n"
            f"🏆 *Highest reported price among the verified records checked ({checked} checked):*\n"
            f"*{best.get('market', '')}* — *₹{best.get('modal_per_kg', '')}/kg* (Date: {best.get('arrival_date', date_str)})\n\n"
            "📌 *Important:* Actual sale prices depend on quality, grade, transport costs, and market demand."
        )

    # Case C: Historical Records
    if mode == "historical" and data.get("records"):
        records = data["records"]
        crop_label = data.get("crop_ta") if is_ta else data.get("crop_en")
        lines = [
            f"• {r['arrival_date']} — {r['market_name']}: ₹{r['modal_price']} ({r['price_unit']}) [{r['data_source']}]"
            for r in records[:10]
        ]
        hdr = f"📅 *{crop_label} வரலாற்று விலை பதிவுகள் ({data.get('range', '')})*" if is_ta else f"📅 *{crop_label} HISTORICAL PRICE RECORDS ({data.get('range', '')})*"
        return sanitize_whatsapp_markdown(f"{hdr}\n\n" + "\n".join(lines))

    # Case 1 (Legacy): Official Agmarknet API records
    if isinstance(data, dict) and data.get("records"):
        records = data["records"]
        crop_label = data.get("crop_ta", reply.get("crop", "")) if is_ta else data.get("crop_en", reply.get("crop", "Crop"))
        best = reply.get("best_market") or {}
        blocks = []
        for rec in records:
            emoji = _item_emoji(data.get("crop_en", ""))
            if is_ta:
                blocks.append(
                    f"{emoji} *{rec['market']} ({rec['district']})*\n"
                    f"• மொத்த விலை: *₹{rec['modal_per_kg']}/கிலோ* (₹{rec['modal_per_quintal']}/குவிண்டால்)\n"
                    f"• வரம்பு: ₹{rec['min_per_kg']} - ₹{rec['max_per_kg']}/கிலோ\n"
                    f"• தேதி: {rec['arrival_date']}"
                )
            else:
                blocks.append(
                    f"{emoji} *{rec['market']} ({rec['district']})*\n"
                    f"• Wholesale: *₹{rec['modal_per_kg']}/kg* (₹{rec['modal_per_quintal']}/quintal)\n"
                    f"• Range: ₹{rec['min_per_kg']} - ₹{rec['max_per_kg']}/kg\n"
                    f"• Arrival Date: {rec['arrival_date']}"
                )

        best_block = ""
        if best:
            if is_ta:
                best_block = (
                    f"\n\n{_DIVIDER}\n\n"
                    "🏆 *சிறந்த சந்தை*\n\n"
                    f"• சந்தை: *{best.get('market_en', '')}*\n"
                    f"• பயிர்: *{crop_label}*\n"
                    f"• விலை: *₹{best.get('price', '')}/கிலோ*"
                )
            else:
                best_block = (
                    f"\n\n{_DIVIDER}\n\n"
                    "🏆 *BEST AVAILABLE MARKET*\n\n"
                    f"• Market: *{best.get('market_en', '')}*\n"
                    f"• Commodity: *{crop_label}*\n"
                    f"• Price: *₹{best.get('price', '')}/kg*"
                )

        if is_ta:
            return sanitize_whatsapp_markdown(
                "🌾 *நேரடி AGMARKNET சந்தை விலைகள்*\n\n"
                f"🌱 *பயிர்:* *{crop_label}*\n"
                f"📅 *தேதி:* {date_str}\n\n"
                f"{_DIVIDER}\n\n"
                + "\n\n".join(blocks)
                + best_block
                + "\n\nℹ️ *குறிப்பு:* தரம் மற்றும் வரத்தைப் பொறுத்து சந்தை விலை மாறுபடலாம்."
            )
        return sanitize_whatsapp_markdown(
            "🌾 *LIVE AGMARKNET MANDI PRICES*\n\n"
            f"🌱 *Commodity:* *{crop_label}*\n"
            f"📅 *Date:* {date_str}\n\n"
            f"{_DIVIDER}\n\n"
            + "\n\n".join(blocks)
            + best_block
            + "\n\nℹ️ *Note:* Prices may vary depending on quality, quantity, and market conditions."
        )

    # Case 2: Live TN Market Overview (e.g., Koyambedu)
    if isinstance(data, dict) and data.get("mode") == "market_overview":
        items = data.get("items") or []
        market_name = data.get("market_ta", "தமிழ்நாடு சந்தை") if is_ta else data.get("market_en", "Tamil Nadu Market")
        blocks = []
        for item in items:
            emoji = _item_emoji(item["name"])
            label = _extract_tamil_name(item["name"]) if is_ta else item["name"]
            if is_ta:
                blocks.append(
                    f"{emoji} *{label}*\n"
                    f"• மொத்த விலை: *{item['wholesale']}/கிலோ*\n"
                    f"• சில்லறை விலை: {item['retail']}"
                )
            else:
                blocks.append(
                    f"{emoji} *{label}*\n"
                    f"• Wholesale: *{item['wholesale']}/{item['unit']}*\n"
                    f"• Retail: {item['retail']}"
                )

        if is_ta:
            return sanitize_whatsapp_markdown(
                "🌾 *இன்றைய காய்கறி சந்தை விலைகள்*\n\n"
                f"📍 *சந்தை:* {market_name}\n"
                f"📅 *தேதி:* {date_str} (IST)\n\n"
                f"{_DIVIDER}\n\n"
                + "\n\n".join(blocks)
                + f"\n\n{_DIVIDER}\n\n"
                "ℹ️ *குறிப்பு:* தரம், அளவு மற்றும் சந்தை நிலவரத்தைப் பொறுத்து விலைகள் மாறுபடலாம்."
            )
        return sanitize_whatsapp_markdown(
            "🌾 *TODAY'S VEGETABLE MARKET PRICES*\n\n"
            f"📍 *Market:* {market_name}\n"
            f"📅 *Date:* {date_str} (IST)\n\n"
            f"{_DIVIDER}\n\n"
            + "\n\n".join(blocks)
            + f"\n\n{_DIVIDER}\n\n"
            "ℹ️ *Note:* Prices may vary depending on quality, quantity, and market conditions."
        )

    # Case 3: Crop Comparison across Tamil Nadu hubs
    if isinstance(data, dict) and data.get("mode") == "crop_compare":
        hubs = data.get("items") or []
        raw_crop = hubs[0]["item_name"] if hubs else reply.get("crop", "Crop")
        crop_label = _extract_tamil_name(raw_crop) if is_ta else raw_crop
        best = reply.get("best_market") or {}
        emoji = _item_emoji(raw_crop)
        blocks = []
        for h in hubs:
            if is_ta:
                blocks.append(
                    f"📍 *{h['market_ta']}*\n"
                    f"• மொத்த விலை: *{h['wholesale']}/கிலோ*\n"
                    f"• சில்லறை விலை: {h['retail']}"
                )
            else:
                blocks.append(
                    f"📍 *{h['market_en']}*\n"
                    f"• Wholesale: *{h['wholesale']}/{h['unit']}*\n"
                    f"• Retail: {h['retail']}"
                )

        best_block = ""
        if best:
            best_mkt = best.get("market_en", "")
            if is_ta:
                best_ta = next((h["market_ta"] for h in hubs if h["market_en"] == best_mkt), best_mkt)
                p_val = best.get("price", "")
                p_disp = int(p_val) if isinstance(p_val, float) and p_val.is_integer() else p_val
                best_block = (
                    f"\n\n{_DIVIDER}\n\n"
                    "🏆 *சிறந்த சந்தை*\n\n"
                    f"• சந்தை: *{best_ta}*\n"
                    f"• பயிர்: *{crop_label}*\n"
                    f"• மொத்த விலை: *₹{p_disp}/கிலோ*"
                )
            else:
                p_val = best.get("price", "")
                p_disp = int(p_val) if isinstance(p_val, float) and p_val.is_integer() else p_val
                best_block = (
                    f"\n\n{_DIVIDER}\n\n"
                    "🏆 *BEST AVAILABLE MARKET*\n\n"
                    f"• Market: *{best_mkt}*\n"
                    f"• Commodity: *{crop_label}*\n"
                    f"• Wholesale Price: *₹{p_disp}/kg*"
                )

        if is_ta:
            return sanitize_whatsapp_markdown(
                f"{emoji} *இன்றைய {crop_label} சந்தை விலைகள்*\n\n"
                f"📅 *தேதி:* {date_str} (IST)\n\n"
                f"{_DIVIDER}\n\n"
                + "\n\n".join(blocks)
                + best_block
                + "\n\nℹ️ *குறிப்பு:* தரம் மற்றும் சந்தை நிலவரத்தைப் பொறுத்து விலைகள் மாறுபடலாம்."
            )
        return sanitize_whatsapp_markdown(
            f"{emoji} *TODAY'S LIVE MARKET PRICES — {crop_label.upper()}*\n\n"
            f"📅 *Date:* {date_str} (IST)\n\n"
            f"{_DIVIDER}\n\n"
            + "\n\n".join(blocks)
            + best_block
            + "\n\nℹ️ *Note:* Prices may vary depending on quality, quantity, and market conditions."
        )

    body = reply.get("reply_ta", "") if is_ta else reply.get("reply_en", "")
    return sanitize_whatsapp_markdown(body)


def _format_weather(reply: dict[str, Any], lang: str = "ta") -> str:
    is_ta = lang == "ta"
    w = reply.get("data") or {}
    loc = w.get("district_ta", reply.get("district", "")) if is_ta else w.get("district_en", reply.get("district", ""))

    if not w.get("live"):
        if is_ta:
            return sanitize_whatsapp_markdown(
                "🌤️ *உள்ளூர் வானிலை தகவல்*\n\n"
                f"📍 *இடம்:* {loc}\n\n"
                f"{_DIVIDER}\n\n"
                f"⚠️ {w.get('today_ta', reply.get('reply_ta', ''))}\n"
                f"• {w.get('action_ta', '')}"
            )
        return sanitize_whatsapp_markdown(
            "🌤️ *LOCAL WEATHER UPDATE*\n\n"
            f"📍 *Location:* {loc}\n\n"
            f"{_DIVIDER}\n\n"
            f"⚠️ {w.get('today_en', reply.get('reply_en', ''))}\n"
            f"• {w.get('action_en', '')}"
        )

    obs_time = str(w.get("obs_time") or "")
    date_part = obs_time.replace("T", " ") + " IST" if obs_time else ("நேரடி" if is_ta else "Live")
    temp = w.get("temp_c")
    humidity = w.get("humidity")
    wind = w.get("wind_kmh")
    rain_prob = w.get("rain_prob")
    rain_mm = w.get("rain_mm")
    alert_level = w.get("alert_level", "NORMAL")

    if is_ta:
        metrics = [f"📍 *இடம்:* {loc}", f"📅 *நேரம்:* {date_part}"]
        if temp is not None:
            metrics.append(f"🌡️ *வெப்பநிலை:* *{temp}°C*")
        if humidity is not None:
            metrics.append(f"💧 *ஈரப்பதம்:* {humidity}%")
        if wind is not None:
            metrics.append(f"🌬️ *காற்றின் வேகம்:* {wind} கி.மீ/மணி")
        if rain_prob is not None:
            rain_detail = f"*{rain_prob}%* ({rain_mm} மி.மீ)" if rain_mm is not None else f"*{rain_prob}%*"
            metrics.append(f"🌧️ *நாளை மழை வாய்ப்பு:* {rain_detail}")

        alert_ta_map = {"HIGH": "அதிக எச்சரிக்கை", "MEDIUM": "மிதமான எச்சரிக்கை"}
        alert_block = f"\n\n⚠️ *வானிலை எச்சரிக்கை:* *{alert_ta_map[alert_level]}*" if alert_level in alert_ta_map else ""

        return sanitize_whatsapp_markdown(
            "🌤️ *உள்ளூர் வானிலை தகவல்*\n\n"
            + "\n".join(metrics)
            + f"\n\n{_DIVIDER}\n\n"
            + "🌾 *வேளாண் ஆலோசனை:*\n"
            + f"• {w.get('action_ta', '')}"
            + alert_block
        )

    metrics = [f"📍 *Location:* {loc}", f"📅 *Date:* {date_part}"]
    if temp is not None:
        metrics.append(f"🌡️ *Temperature:* *{temp}°C*")
    if humidity is not None:
        metrics.append(f"💧 *Humidity:* {humidity}%")
    if wind is not None:
        metrics.append(f"🌬️ *Wind:* {wind} km/h")
    if rain_prob is not None:
        rain_detail = f"*{rain_prob}%* ({rain_mm} mm)" if rain_mm is not None else f"*{rain_prob}%*"
        metrics.append(f"🌧️ *Tomorrow Rainfall Forecast:* {rain_detail}")

    alert_block = f"\n\n⚠️ *Weather Alert:* *{alert_level}*" if alert_level in {"HIGH", "MEDIUM"} else ""
    return sanitize_whatsapp_markdown(
        "🌤️ *LOCAL WEATHER UPDATE*\n\n"
        + "\n".join(metrics)
        + f"\n\n{_DIVIDER}\n\n"
        + "🌾 *Agricultural Advisory:*\n"
        + f"• {w.get('action_en', '')}"
        + alert_block
    )


def _format_scheme(reply: dict[str, Any], lang: str = "ta") -> str:
    is_ta = lang == "ta"
    s = reply.get("data") or {}
    if not s:
        heading = "🏛️ *அரசு வேளாண் திட்டம்*" if is_ta else "🏛️ *AGRICULTURAL GOVERNMENT SCHEME*"
        body = reply.get("reply_ta", "") if is_ta else reply.get("reply_en", "")
        return sanitize_whatsapp_markdown(f"{heading}\n\n{body}")

    if is_ta:
        return sanitize_whatsapp_markdown(
            "🏛️ *அரசு வேளாண் திட்டம்*\n\n"
            f"📌 *திட்டத்தின் பெயர்:* *{s.get('name_ta', '')}*\n\n"
            f"{_DIVIDER}\n\n"
            f"💰 *பலன்கள்:*\n• {s.get('benefit_ta', '')}\n\n"
            f"👨‍🌾 *யார் விண்ணப்பிக்கலாம்?*\n• {s.get('eligibility_ta', '')}\n\n"
            f"📝 *விண்ணப்பிக்கும் முறை:*\n• {s.get('how_to_apply_ta', '')}\n\n"
            f"{_DIVIDER}\n\n"
            "📌 *குறிப்பு:* தகுதி மற்றும் பலன்கள் தற்போதைய அரசு விதிமுறைகளுக்கு உட்பட்டது."
        )

    return sanitize_whatsapp_markdown(
        "🏛️ *AGRICULTURAL GOVERNMENT SCHEME*\n\n"
        f"📌 *Scheme Name:* *{s.get('name_en', '')}*\n\n"
        f"{_DIVIDER}\n\n"
        f"💰 *Benefits:*\n• {s.get('benefit_en', '')}\n\n"
        f"👨‍🌾 *Who Can Apply?*\n• {s.get('eligibility_en', '')}\n\n"
        f"📝 *How to Apply:*\n• {s.get('how_to_apply_en', '')}\n\n"
        f"{_DIVIDER}\n\n"
        "📌 *Note:* Eligibility and benefits are subject to current government guidelines."
    )


def _format_complaint(reply: dict[str, Any], lang: str = "ta") -> str:
    is_ta = lang == "ta"
    body = reply.get("reply_ta", "") if is_ta else reply.get("reply_en", "")
    if reply.get("intent") == "complaint_register":
        tid = reply.get("tracking_id", "")
        heading = "📋 *புகார் பதிவு செய்யப்பட்டது*" if is_ta else "📋 *COMPLAINT REGISTERED*"
        tid_label = "🔖 *புகார் எண்:*" if is_ta else "🔖 *Tracking ID:*"
        return sanitize_whatsapp_markdown(f"{heading}\n\n{tid_label} `{tid}`\n\n• {body}")
    heading = "🔎 *புகார் நிலை*" if is_ta else "🔎 *COMPLAINT STATUS*"
    return sanitize_whatsapp_markdown(f"{heading}\n\n• {body}")


def _format_price_alert(reply: dict[str, Any], lang: str = "ta") -> str:
    is_ta = lang == "ta"
    body = reply.get("reply_ta", "") if is_ta else reply.get("reply_en", "")
    heading = "🔔 *விலை எச்சரிக்கை செயல்பாட்டில் உள்ளது*" if is_ta else "🔔 *PRICE ALERT SUBSCRIPTION ACTIVE*"
    return sanitize_whatsapp_markdown(f"{heading}\n\n• {body}")


def _pick_agri_heading(user_text: str, reply_en: str, lang: str = "ta") -> str:
    is_ta = lang == "ta"
    primary = user_text.lower()
    combined = f"{user_text} {reply_en}".lower()

    if "yellow" in combined and "tomato" in combined:
        return "🍅 *தக்காளி இலை மஞ்சள் நோய் ஆலோசனை*" if is_ta else "🍅 *TOMATO LEAF YELLOWING GUIDANCE*"
    if any(k in primary for k in ["fertilizer", "urea", "soil", "compost", "vermicompost", "npk", "biofertilizer", "uram", "uramm", "உரம்"]):
        return "🧪 *உரம் மற்றும் மண் மேலாண்மை ஆலோசனை*" if is_ta else "🧪 *FERTILIZER & SOIL GUIDANCE*"
    if any(k in primary for k in ["irrigat", "drip", "sprinkler", "water", "mulch", "thanni", "paasanam", "பாசனம்", "தண்ணீர்"]):
        return "💧 *நீர் பாசன வழிகாட்டல்*" if is_ta else "💧 *IRRIGATION GUIDANCE*"
    if any(k in combined for k in ["yellow", "spot", "curl", "wilt", "pest", "disease", "not growing", "symptom", "leaf"]):
        return "🚨 *பயிர் நலன் மற்றும் பாதுகாப்பு ஆலோசனை*" if is_ta else "🚨 *CROP HEALTH GUIDANCE*"
    if any(k in combined for k in ["fertilizer", "urea", "soil", "compost", "vermicompost", "npk", "biofertilizer", "உரம்"]):
        return "🧪 *உரம் மற்றும் மண் மேலாண்மை ஆலோசனை*" if is_ta else "🧪 *FERTILIZER & SOIL GUIDANCE*"
    if any(k in combined for k in ["irrigat", "drip", "sprinkler", "water", "mulch", "பாசனம்", "தண்ணீர்"]):
        return "💧 *நீர் பாசன வழிகாட்டல்*" if is_ta else "💧 *IRRIGATION GUIDANCE*"
    if any(k in combined for k in ["cow", "cattle", "dairy", "goat", "poultry", "veterinar", "livestock"]):
        return "🐄 *கால்நடை நல ஆலோசனை*" if is_ta else "🐄 *LIVESTOCK HEALTH GUIDANCE*"
    if any(k in combined for k in ["acre", "what crop", "which crop", "cultivat", "enna payir"]):
        return "🌱 *பயிர் தேர்வு மற்றும் சாகுபடி வழிகாட்டி*" if is_ta else "🌱 *CROP SELECTION & CULTIVATION GUIDE*"
    if any(k in combined for k in ["drone", "iot", "polyhouse", "hydroponic", "organic"]):
        return "🚜 *நவீன வேளாண் தொழில்நுட்பம்*" if is_ta else "🚜 *MODERN FARMING GUIDANCE*"
    if any(k in combined for k in ["storage", "fpo", "budget", "cost", "sell"]):
        return "💰 *வேளாண் வணிகம் மற்றும் சேமிப்பு*" if is_ta else "💰 *AGRI-BUSINESS & STORAGE GUIDANCE*"
    return "🌾 *உழவர் வேளாண் ஆலோசகர்*" if is_ta else "🌾 *AGRICULTURAL ADVISOR*"


def _format_lines_as_bullets(block: str) -> str:
    lines = [ln.strip() for ln in block.splitlines() if ln.strip()]
    formatted: list[str] = []
    for ln in lines:
        if re.match(r"^[1-9]\)", ln):
            ln = re.sub(r"^([1-9])\)\s*", r"\1. ", ln)
            formatted.append(ln)
        elif ln.startswith("- "):
            formatted.append("• " + ln[2:])
        else:
            formatted.append(ln)
    return "\n".join(formatted)


def _format_ai_advisor(reply: dict[str, Any], user_text: str, lang: str = "ta") -> str:
    heading = _pick_agri_heading(user_text, reply.get("reply_en", ""), lang=lang)
    if lang == "ta":
        body = _format_lines_as_bullets(reply.get("reply_ta", ""))
    else:
        raw_en = reply.get("reply_en", "")
        # Strip optional Tanglish hint prefix when translating/presenting clean English
        if "\n\n" in raw_en and any(tok in raw_en.split("\n\n", 1)[0].lower() for tok in ["sollunga", "paarunga", "mukkiyam", "vasadhi"]):
            raw_en = raw_en.split("\n\n", 1)[1]
        body = _format_lines_as_bullets(raw_en)
    return sanitize_whatsapp_markdown(f"{heading}\n\n{body}")


def _format_diagnosis_card(diag: dict[str, Any], lang: str = "ta") -> str:
    is_ta = lang == "ta"
    is_plant = diag.get("is_plant_image", True)

    # Low-quality or non-plant photos: send the clear, helpful guidance directly
    if not is_plant or diag.get("image_quality") in {"poor", "unrelated", "blurry", "too_dark", "overexposed", "too_small", "corrupt_image", "invalid_or_empty"}:
        body = (diag.get("advice_ta") if is_ta else diag.get("advice_en")) or ""
        return sanitize_whatsapp_markdown(body)

    crop = (diag.get("crop_name_ta") or diag.get("crop_name") or "").strip() if is_ta else (diag.get("crop_name") or "").strip()
    part = (diag.get("plant_part_ta") or "").strip() if is_ta else (diag.get("plant_part") or "").strip()
    symptoms = (diag.get("visible_symptoms_ta") if is_ta else diag.get("visible_symptoms_en")) or []
    causes = (diag.get("possible_causes_ta") if is_ta else diag.get("possible_causes_en")) or []
    actions = (diag.get("recommended_actions_ta") if is_ta else diag.get("recommended_actions_en")) or []
    uncertainty = (diag.get("uncertainty_ta") if is_ta else diag.get("uncertainty_en")) or ""
    question = (diag.get("follow_up_question_ta") if is_ta else diag.get("follow_up_question_en")) or ""

    if is_ta:
        sections: list[str] = ["🌱 *பயிர் ஆய்வு*"]
        header_lines = []
        if crop and crop.lower() not in {"unknown", "unconfirmed crop"}:
            crop_disp = f"{crop} ({part})" if part else crop
            header_lines.append(f"🌿 *பயிர்:* *{crop_disp}*")
        issue = (diag.get("disease_name_ta") or diag.get("disease_name") or "").strip()
        if issue and issue.lower() not in {"needs visual ai review", "needs inspection", "uncertain"}:
            header_lines.append(f"🔎 *கவனிக்கப்பட்ட பிரச்சினை:* {issue}")
        if header_lines:
            sections.append("\n".join(header_lines))
        if symptoms:
            sections.append("🔍 *காணப்படும் அறிகுறிகள்:*\n" + "\n".join(f"• {s}" for s in symptoms[:4]))
        if causes:
            sections.append("🦠 *சாத்தியமான காரணங்கள்:*\n" + "\n".join(f"• {c}" for c in causes[:4]))
        if actions:
            sections.append("📋 *அடுத்து என்ன செய்ய வேண்டும்?*\n" + "\n".join(f"• {a}" for a in actions[:4]))
        elif diag.get("advice_ta"):
            sections.append(f"📋 *அடுத்து என்ன செய்ய வேண்டும்?*\n{diag.get('advice_ta')}")
        if question:
            sections.append(f"❓ *ஒரு முக்கியமான கேள்வி:*\n{question}")
        if uncertainty:
            sections.append(f"ℹ️ *குறிப்பு:* {uncertainty}")
        return sanitize_whatsapp_markdown("\n\n".join(sections))

    sections_en: list[str] = ["🌱 *CROP HEALTH ASSESSMENT*"]
    header_en = []
    if crop and crop.lower() not in {"unknown", "unconfirmed crop"}:
        crop_disp_en = f"{crop} ({part})" if part else crop
        header_en.append(f"🌿 *Crop:* *{crop_disp_en}*")
    issue_en = (diag.get("disease_name") or "").strip()
    if issue_en and issue_en.lower() not in {"needs visual ai review", "needs inspection", "uncertain"}:
        header_en.append(f"🔎 *Possible Issue:* {issue_en}")
    if header_en:
        sections_en.append("\n".join(header_en))
    if symptoms:
        sections_en.append("🔍 *Visible Symptoms:*\n" + "\n".join(f"• {s}" for s in symptoms[:4]))
    if causes:
        sections_en.append("🦠 *Possible Causes:*\n" + "\n".join(f"• {c}" for c in causes[:4]))
    if actions:
        sections_en.append("📋 *Recommended Next Steps:*\n" + "\n".join(f"• {a}" for a in actions[:4]))
    elif diag.get("advice_en"):
        sections_en.append(f"📋 *Recommended Next Steps:*\n{diag.get('advice_en')}")
    if question:
        sections_en.append(f"❓ *Quick Question:*\n{question}")
    if uncertainty:
        sections_en.append(f"ℹ️ *Note:* {uncertainty}")
    return sanitize_whatsapp_markdown("\n\n".join(sections_en))


def format_whatsapp_reply(reply: dict[str, Any], user_text: str = "", lang: str = "ta", include_footer: bool = False) -> str:
    """Synchronous formatter for Tamil ('ta') or English ('en') cards."""
    intent = reply.get("intent", "ai_advisor")
    if intent == "market_price":
        core = _format_market_price(reply, lang=lang)
    elif intent == "weather":
        core = _format_weather(reply, lang=lang)
    elif intent == "scheme":
        core = _format_scheme(reply, lang=lang)
    elif intent in {"complaint_register", "complaint_status"}:
        core = _format_complaint(reply, lang=lang)
    elif intent == "price_alert_subscribe":
        core = _format_price_alert(reply, lang=lang)
    else:
        core = _format_ai_advisor(reply, user_text, lang=lang)

    if include_footer:
        return f"{core}\n\n{LANGUAGE_FOOTER}"[:4096]
    return core[:4096]


def format_whatsapp_diagnosis(diag: dict[str, Any], lang: str = "ta", include_footer: bool = False) -> str:
    core = _format_diagnosis_card(diag, lang=lang)
    if include_footer:
        return f"{core}\n\n{LANGUAGE_FOOTER}"[:4096]
    return core[:4096]


async def render_whatsapp_message(
    payload_type: str,
    payload: dict[str, Any],
    user_text: str = "",
    target_lang: str = "ta",
    include_footer: bool = False,
) -> str:
    """Render any stored Brain reply or diagnosis into Tamil, English, Telugu, Kannada, or Malayalam."""
    if target_lang in {"ta", "en"}:
        if payload_type == "diagnosis":
            return format_whatsapp_diagnosis(payload, lang=target_lang, include_footer=include_footer)
        return format_whatsapp_reply(payload, user_text=user_text, lang=target_lang, include_footer=include_footer)

    # Render clean English card first, then translate cleanly into te / kn / ml
    if payload_type == "diagnosis":
        english_core = format_whatsapp_diagnosis(payload, lang="en", include_footer=False)
    else:
        english_core = format_whatsapp_reply(payload, user_text=user_text, lang="en", include_footer=False)

    translated_core = sanitize_whatsapp_markdown(await translate_formatted_message(english_core, target_lang))
    if include_footer:
        return f"{translated_core}\n\n{LANGUAGE_FOOTER}"[:4096]
    return translated_core[:4096]
