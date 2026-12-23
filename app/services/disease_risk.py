"""Weather-based proactive crop disease & stress early-warning engine.

Uses ONLY verified live weather observations/forecasts and agricultural risk rules.
Always distinguishes *risk predictions* from confirmed diseases.
"""

from typing import Any


def assess_weather_disease_risk(
    weather: dict[str, Any],
    crop: str | None = None,
    growth_stage: str | None = None,
) -> dict[str, Any] | None:
    """Return a structured risk advisory dict when live weather indicates elevated crop risk, else None."""
    if not weather or not weather.get("live"):
        return None

    temp = weather.get("temp_c")
    tmax = weather.get("temp_max_c") or temp
    humidity = weather.get("humidity")
    rain_prob = weather.get("rain_prob") or 0
    rain_mm = weather.get("rain_mm") or 0.0
    wind = weather.get("wind_kmh") or 0
    crop_l = (crop or "").strip().lower()
    stage_l = (growth_stage or "").strip().lower()

    risks_ta: list[str] = []
    risks_en: list[str] = []
    actions_ta: list[str] = []
    actions_en: list[str] = []
    level = "LOW"

    high_humidity_rain = (humidity is not None and humidity >= 78 and (rain_prob >= 50 or rain_mm >= 5)) or (
        rain_prob >= 70 and rain_mm >= 10
    )
    cool_humid = humidity is not None and humidity >= 80 and temp is not None and 18 <= temp <= 28
    heat_stress = tmax is not None and tmax >= 38
    strong_wind = wind is not None and wind >= 30

    if high_humidity_rain or cool_humid:
        level = "HIGH" if (rain_prob >= 65 or rain_mm >= 10) else "MEDIUM"
        if "tomato" in crop_l or "thakkali" in crop_l or "தக்காளி" in crop_l:
            risks_ta.append("தக்காளி பயிரில் இலைப்புள்ளி / பூஞ்சை (Blight) நோய் ஏற்படும் அபாயம் இருக்கலாம்")
            risks_en.append("Elevated fungal leaf-spot / blight risk in tomato due to high humidity and rain")
            actions_ta.append("இன்று இலைகளின் அடிப்பகுதியைப் பரிசோதிக்கவும்; இலைகளில் நீர் படாமல் தவிர்க்கவும்")
            actions_en.append("Inspect lower tomato leaves today and avoid overhead watering")
        elif "paddy" in crop_l or "rice" in crop_l or "nel" in crop_l or "நெல்" in crop_l:
            risks_ta.append("நெல் பயிரில் குலை நோய் (Blast) அல்லது பாக்டீரியா இலைக்கருகல் அபாயம் இருக்கலாம்")
            risks_en.append("Elevated blast / bacterial leaf blight risk in paddy under humid conditions")
            actions_ta.append("அதிக தழைச்சத்து (யூரியா) இடுவதைத் தற்காலிகமாகத் தவிர்க்கவும்; வயலைக் கண்காணிக்கவும்")
            actions_en.append("Avoid excess nitrogen (urea) right now and monitor paddy leaves closely")
        elif "onion" in crop_l or "vengayam" in crop_l or "வெங்காயம்" in crop_l:
            risks_ta.append("வெங்காயத்தில் ஊதாப் புள்ளி (Purple blotch) நோய் அபாயம் இருக்கலாம்")
            risks_en.append("Elevated purple blotch fungal risk in onion due to high moisture")
            actions_ta.append("வயல் வடிகால் வசதியைச் சரிபார்த்து, நீர் தேங்காமல் பாதுகாக்கவும்")
            actions_en.append("Ensure good field drainage so water does not stagnate around bulbs")
        else:
            risks_ta.append("அதிக ஈரப்பதம் மற்றும் மழையால் பூஞ்சை நோய்கள் மற்றும் வேர் அழுகல் அபாயம் இருக்கலாம்")
            risks_en.append("Elevated fungal disease and waterlogging/root-rot risk due to high humidity and rain")
            actions_ta.append("இன்று பயிரின் இலைகளைப் பரிசோதிக்கவும்; வயல் வடிகால் வழிகளைச் சுத்தம் செய்யவும்")
            actions_en.append("Inspect crop leaves today and clear field drainage channels")

        if "flowering" in stage_l or "fruiting" in stage_l:
            actions_ta.append("பூ/காய் பருவம் என்பதால் அறிகுறி தெரிந்தால் உடனடியாகப் புகைப்படம் அனுப்பவும்")
            actions_en.append("During flowering/fruiting stage, send a leaf photo promptly if spots appear")

    if heat_stress:
        if level == "LOW":
            level = "MEDIUM"
        risks_ta.append("அதிக வெப்பத்தால் வாடல், பூ உதிர்வு மற்றும் சாறு உறிஞ்சும் பூச்சி (இலைப்பேன்/சிலந்தி) அபாயம்")
        risks_en.append("High heat may increase moisture stress, flower drop, and thrips/mite pressure")
        actions_ta.append("காலை/மாலை வேளையில் மட்டும் பாசனம் செய்யவும்; மூடாக்கு (Mulching) பயன்படுத்தவும்")
        actions_en.append("Irrigate only in early morning or evening and apply mulching")

    if strong_wind:
        if level == "LOW":
            level = "MEDIUM"
        risks_ta.append("பலத்த காற்றால் வாழை/உயரப் பயிர்கள் சாயும் அபாயம்")
        risks_en.append("Strong winds may lodge banana or tall crops and reduce spray effectiveness")
        actions_ta.append("உயரப் பயிர்களுக்கு முட்டுக் கொடுக்கவும்; காற்றில் மருந்து தெளிப்பதைத் தவிர்க்கவும்")
        actions_en.append("Prop tall crops and postpone foliar spraying during strong winds")

    if not risks_ta:
        return None

    return {
        "alert_type": "weather_disease_risk",
        "risk_level": level,
        "confirmed_disease": False,
        "crop": crop,
        "growth_stage": growth_stage,
        "risks_ta": risks_ta,
        "risks_en": risks_en,
        "actions_ta": actions_ta,
        "actions_en": actions_en,
        "message_ta": (
            "⚠️ *பயிர் நோய் அபாய எச்சரிக்கை*\n\n"
            + "\n".join(f"• {r}." for r in risks_ta)
            + "\n\n*முன்னெச்சரிக்கை:*\n"
            + "\n".join(f"• {a}." for a in actions_ta)
            + "\n\n_குறிப்பு: இது வானிலை அடிப்படையிலான அபாயக் கணிப்பு மட்டுமே; உறுதிப்படுத்தப்பட்ட நோய் அல்ல. அறிகுறி தெரிந்தால் புகைப்படம் அனுப்பவும்._"
        ),
        "message_en": (
            "⚠️ *Proactive Crop Risk Alert*\n\n"
            + "\n".join(f"• {r}." for r in risks_en)
            + "\n\n*Preventive steps:*\n"
            + "\n".join(f"• {a}." for a in actions_en)
            + "\n\n_Note: This is a weather-based risk advisory only, not a confirmed disease outbreak. Send a leaf photo if symptoms appear._"
        ),
    }
