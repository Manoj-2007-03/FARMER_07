"""Plant Photo Diagnosis service (Image Quality Validation + Gemini Vision + Safe Offline Fallback)."""

import base64
import io
import json
import re
from typing import Any

from PIL import Image, ImageFilter, ImageStat

from app.config import get_settings
from app.data.sample_data import PLANT_DISEASE_PROFILES
from app.database import get_db, now_iso
from app.services.agri_prompt import MASTER_SYSTEM_PROMPT
from app.services.http_pool import get_http_client

_LOW_QUALITY_TA = (
    "📸 *புகைப்படத் தரம் போதவில்லை*\n\n"
    "அனுப்பிய புகைப்படம் மங்கலாக அல்லது மிக இருட்டாக/வெளிறியதாக உள்ளதால் நோயைச் சரியாகக் கணிக்க முடியாது.\n\n"
    "*சிறந்த பரிசோதனைக்கு:*\n"
    "• பகல் வெளிச்சத்தில் பாதிக்கப்பட்ட இலையை அருகிலிருந்து தெளிவாக எடுக்கவும்.\n"
    "• முழுச் செடியின் புகைப்படத்தையும் சேர்த்து அனுப்பவும்.\n"
    "• பயிரின் பெயர் மற்றும் வயதைக் குறிப்பிடவும்."
)
_LOW_QUALITY_EN = (
    "📸 *Photo Quality Insufficient*\n\n"
    "The image is too blurry, small, dark, or overexposed to analyze reliably. No disease diagnosis is assumed.\n\n"
    "*For an accurate check:*\n"
    "• Take a clear close-up photo of the affected leaf in natural daylight.\n"
    "• Also send one photo of the whole plant.\n"
    "• Mention the crop name and plant age."
)

_NON_PLANT_TA = (
    "🌱 *பயிர் புகைப்படம் அடையாளம் காணப்படவில்லை*\n\n"
    "இந்தப் புகைப்படத்தில் தாவரம் அல்லது இலை அறிகுறிகள் தெளிவாகத் தெரியவில்லை. தவறான நோய் கணிப்பைத் தவிர்க்க முடிவு வழங்கப்படவில்லை.\n\n"
    "தயவுசெய்து பாதிக்கப்பட்ட இலை, தண்டு அல்லது காயின் தெளிவான புகைப்படத்தை அனுப்பவும்."
)
_NON_PLANT_EN = (
    "🌱 *No Crop/Plant Clearly Detected*\n\n"
    "This photo does not clearly show plant leaves, stems, or fruits. To avoid a wrong diagnosis, no disease name is guessed.\n\n"
    "Please send a clear photo of the affected leaf, stem, or fruit."
)


def assess_image_quality(image_bytes: bytes) -> dict[str, Any]:
    """Validate image bytes, resolution, brightness, sharpness, and basic plant-color ratio."""
    if not image_bytes or len(image_bytes) < 64:
        return {"ok": False, "reason": "invalid_or_empty", "sharpness": 0.0, "brightness": 0.0, "green_ratio": 0.0}
    try:
        img = Image.open(io.BytesIO(image_bytes))
        img.load()
        width, height = img.size
        if width < 80 or height < 80:
            return {"ok": False, "reason": "too_small", "sharpness": 0.0, "brightness": 0.0, "green_ratio": 0.0}

        rgb = img.convert("RGB")
        small = rgb.resize((128, 128))
        gray = small.convert("L")
        brightness = float(ImageStat.Stat(gray).mean[0])
        edges = gray.filter(ImageFilter.FIND_EDGES).crop((2, 2, 126, 126))
        sharpness = float(ImageStat.Stat(edges).stddev[0])

        pixels = list(small.get_flattened_data() if hasattr(small, "get_flattened_data") else small.getdata())
        total = max(len(pixels), 1)
        greenish = sum(1 for r, g, b in pixels if g > b + 8 and g >= r * 0.85 and g > 35)
        earth_brown = sum(1 for r, g, b in pixels if r > g > b and r > 70 and b < 110)
        green_ratio = greenish / total
        plant_ratio = (greenish + earth_brown * 0.5) / total

        if brightness < 25:
            return {"ok": False, "reason": "too_dark", "sharpness": round(sharpness, 1), "brightness": round(brightness, 1), "green_ratio": round(green_ratio, 3)}
        if brightness > 240:
            return {"ok": False, "reason": "overexposed", "sharpness": round(sharpness, 1), "brightness": round(brightness, 1), "green_ratio": round(green_ratio, 3)}
        if sharpness < 6.0:
            return {"ok": False, "reason": "blurry", "sharpness": round(sharpness, 1), "brightness": round(brightness, 1), "green_ratio": round(green_ratio, 3)}

        return {
            "ok": True,
            "reason": "ok",
            "width": width,
            "height": height,
            "sharpness": round(sharpness, 1),
            "brightness": round(brightness, 1),
            "green_ratio": round(green_ratio, 3),
            "plant_ratio": round(plant_ratio, 3),
        }
    except Exception:
        return {"ok": False, "reason": "corrupt_image", "sharpness": 0.0, "brightness": 0.0, "green_ratio": 0.0}


async def _analyze_with_gemini(
    image_bytes: bytes,
    mime_type: str,
    note: str,
    context_summary: str = "",
) -> dict[str, Any] | None:
    settings = get_settings()
    if not settings.gemini_api_key:
        return None
    b64 = base64.b64encode(image_bytes).decode("utf-8")
    prompt = (
        f"Farmer note: '{note or 'No extra note'}'.\n"
        + (f"Context (crop/location/weather/stage): {context_summary}\n" if context_summary else "")
        + "Carefully evaluate this image as a careful agricultural diagnostician.\n"
        "RULES:\n"
        "1. First check if the image actually shows a plant/crop and if it is sharp enough.\n"
        "2. Do NOT fabricate a disease name if the image is blurry, dark, non-agricultural, or healthy.\n"
        "3. Differentiate between disease, pest damage, nutrient deficiency, environmental stress, and healthy foliage.\n"
        "4. Never prescribe banned/unapproved pesticides or fabricated chemical dosages; prefer TNAU/ICAR IPM & organic/preventive steps.\n"
        "5. Recommend consulting a local Agricultural Officer / KVK when uncertain or severe.\n"
        "Return ONLY valid JSON with keys:\n"
        "is_plant_image (bool), image_quality ('good'|'poor'|'unrelated'), "
        "crop_name (string), category ('disease'|'pest'|'nutrient_deficiency'|'environmental_stress'|'healthy'|'unclear'), "
        "disease_name (string), symptoms (list of strings), possible_causes (list of strings), "
        "severity ('low'|'moderate'|'severe'|'unknown'), confidence ('high'|'medium'|'low'), "
        "consult_officer (bool), advice_ta (clear structured Tamil WhatsApp reply), advice_en (clear structured English WhatsApp reply)."
    )
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.gemini_model}:generateContent"
    headers = {"x-goog-api-key": settings.gemini_api_key, "Content-Type": "application/json"}
    payload = {
        "system_instruction": {"parts": [{"text": MASTER_SYSTEM_PROMPT}]},
        "contents": [
            {
                "parts": [
                    {"text": prompt},
                    {"inline_data": {"mime_type": mime_type, "data": b64}},
                ]
            }
        ],
        "generationConfig": {"temperature": 0.2, "maxOutputTokens": 900, "responseMimeType": "application/json"},
    }
    try:
        client = get_http_client(timeout=20.0)
        resp = await client.post(url, headers=headers, json=payload, timeout=20.0)
        resp.raise_for_status()
        raw = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
        cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw.strip(), flags=re.IGNORECASE).strip()
        data = json.loads(cleaned)
        return data if isinstance(data, dict) else None
    except Exception:
        return None


def _offline_image_diagnosis(
    image_bytes: bytes,
    filename: str,
    note: str,
    quality: dict[str, Any],
) -> dict[str, Any]:
    """Conservative offline fallback: matches explicit keywords, or flags uncertain/non-plant rather than guessing."""
    # Match only farmer-supplied note (never default filename "leaf.jpg") when image looks plant-like
    combined = (note or "").lower().strip()
    if combined and quality.get("plant_ratio", 0.0) >= 0.12:
        for profile in PLANT_DISEASE_PROFILES:
            if any(kw in combined for kw in profile["keywords"]):
                return {
                    "is_plant_image": True,
                    "image_quality": "good",
                    "category": "disease",
                    "crop_name": profile["crop_name"],
                    "disease_name": profile["disease_name"],
                    "symptoms": [],
                    "possible_causes": [],
                    "severity": "unknown",
                    "confidence": profile["confidence"],
                    "consult_officer": True,
                    "advice_ta": (
                        f"{profile['advice_ta']}\n\n"
                        "குறிப்பு: புகைப்படத்தின் அடிப்படையில் மட்டும் நோயை உறுதிப்படுத்த முடியாது. "
                        "தீவிரப் பாதிப்புக்கு அருகிலுள்ள வேளாண் அலுவலர் அல்லது KVK மையத்தை அணுகவும்."
                    ),
                    "advice_en": (
                        f"{profile['advice_en']}\n\n"
                        "Note: Visual screening alone cannot confirm a disease. Consult your local Agricultural Officer or KVK for severe outbreaks."
                    ),
                }

    # If the image has almost no plant-like color pixels, do NOT fabricate a disease!
    if quality.get("plant_ratio", 0.0) < 0.12:
        return {
            "is_plant_image": False,
            "image_quality": "unrelated",
            "category": "unclear",
            "crop_name": "Unknown",
            "disease_name": "Not clearly a plant image",
            "symptoms": [],
            "possible_causes": [],
            "severity": "unknown",
            "confidence": "low",
            "consult_officer": False,
            "advice_ta": _NON_PLANT_TA,
            "advice_en": _NON_PLANT_EN,
        }

    # Otherwise acknowledge plant foliage conservatively without inventing a specific disease
    return {
        "is_plant_image": True,
        "image_quality": "good",
        "category": "unclear",
        "crop_name": "Unconfirmed Crop",
        "disease_name": "Uncertain — needs closer symptom details",
        "symptoms": [],
        "possible_causes": ["Nutrient deficiency", "Fungal/bacterial stress", "Pest damage", "Water stress"],
        "severity": "unknown",
        "confidence": "low",
        "consult_officer": True,
        "advice_ta": (
            "🌱 *முதற்கட்டப் பார்வை (உறுதிப்படுத்தப்படவில்லை)*\n\n"
            "தாவரப் பகுதி காணப்படுகிறது, ஆனால் இணைய AI பரிசோதனை தற்போது கிடைக்காததால் துல்லியமான நோயை உறுதிப்படுத்த முடியவில்லை.\n\n"
            "*சரியான ஆலோசனைக்குத் தெரிவிக்கவும்:*\n"
            "• எந்தப் பயிர் மற்றும் செடியின் வயது?\n"
            "• புள்ளிகள், வாடல், அல்லது மஞ்சள் நிறம் உள்ளதா?\n"
            "• இலைகளின் அடிப்பகுதியில் பூச்சிகள் தெரிகிறதா?"
        ),
        "advice_en": (
            "🌱 *Preliminary Check (Uncertain)*\n\n"
            "Plant foliage is detected, but exact diagnosis cannot be confirmed safely without live visual AI review. No disease is guessed.\n\n"
            "*Please share:*\n"
            "• Crop name and plant age\n"
            "• Visible symptoms (spots, yellowing, curling, or wilting)\n"
            "• Whether insects are seen under the leaves"
        ),
    }


def _persist_diagnosis(farmer_phone: str, channel: str, filename: str, diag: dict[str, Any]) -> None:
    try:
        with get_db() as conn:
            conn.execute(
                """
                INSERT INTO plant_diagnoses (farmer_phone, channel, filename, crop_name, disease_name, confidence, advice_ta, advice_en, created_at)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    farmer_phone,
                    channel,
                    filename,
                    str(diag.get("crop_name") or "Unknown"),
                    str(diag.get("disease_name") or "Uncertain"),
                    str(diag.get("confidence") or "low"),
                    str(diag.get("advice_ta") or ""),
                    str(diag.get("advice_en") or ""),
                    now_iso(),
                ),
            )
    except Exception:
        pass


async def diagnose_plant_photo(
    image_bytes: bytes,
    filename: str = "leaf.jpg",
    mime_type: str = "image/jpeg",
    note: str = "",
    farmer_phone: str = "+91-9876543210",
    channel: str = "whatsapp",
    context_summary: str = "",
) -> dict[str, Any]:
    quality = assess_image_quality(image_bytes)
    if not quality["ok"]:
        diag = {
            "source": "Image Quality Validator",
            "is_plant_image": False,
            "image_quality": quality["reason"],
            "category": "unclear",
            "crop_name": "Unknown",
            "disease_name": "Insufficient image quality",
            "symptoms": [],
            "possible_causes": [],
            "severity": "unknown",
            "confidence": "low",
            "needs_better_photo": True,
            "consult_officer": False,
            "advice_ta": _LOW_QUALITY_TA,
            "advice_en": _LOW_QUALITY_EN,
            "follow_up_status": "Awaiting clearer photo",
        }
        _persist_diagnosis(farmer_phone, channel, filename, diag)
        return diag

    gemini_result = await _analyze_with_gemini(image_bytes, mime_type, note, context_summary=context_summary)
    if gemini_result:
        source = "Gemini Vision AI"
        diagnosis = gemini_result
        is_plant = bool(diagnosis.get("is_plant_image", True))
        if not is_plant or diagnosis.get("image_quality") in {"poor", "unrelated"}:
            diagnosis["advice_ta"] = diagnosis.get("advice_ta") or (_NON_PLANT_TA if not is_plant else _LOW_QUALITY_TA)
            diagnosis["advice_en"] = diagnosis.get("advice_en") or (_NON_PLANT_EN if not is_plant else _LOW_QUALITY_EN)
            diagnosis["needs_better_photo"] = True
        else:
            diagnosis["needs_better_photo"] = str(diagnosis.get("confidence", "")).lower() == "low"
    else:
        source = "Conservative Offline Plant Screening"
        diagnosis = _offline_image_diagnosis(image_bytes, filename, note, quality)
        diagnosis["needs_better_photo"] = not diagnosis.get("is_plant_image", True) or diagnosis.get("confidence") == "low"

    _persist_diagnosis(farmer_phone, channel, filename, diagnosis)

    return {
        "source": source,
        "is_plant_image": bool(diagnosis.get("is_plant_image", True)),
        "image_quality": diagnosis.get("image_quality", quality["reason"]),
        "category": diagnosis.get("category", "unclear"),
        "crop_name": diagnosis.get("crop_name", "Unknown"),
        "disease_name": diagnosis.get("disease_name", "Uncertain"),
        "symptoms": diagnosis.get("symptoms") or [],
        "possible_causes": diagnosis.get("possible_causes") or [],
        "severity": diagnosis.get("severity", "unknown"),
        "confidence": str(diagnosis.get("confidence", "low")),
        "needs_better_photo": bool(diagnosis.get("needs_better_photo", False)),
        "consult_officer": bool(diagnosis.get("consult_officer", False)),
        "advice_ta": diagnosis.get("advice_ta", _LOW_QUALITY_TA),
        "advice_en": diagnosis.get("advice_en", _LOW_QUALITY_EN),
        "follow_up_status": "Awaiting clearer photo" if diagnosis.get("needs_better_photo") else "Scheduled (3 days)",
    }
