"""Multimodal Crop Health & Disease Diagnosis Service.

Pipeline:
  Image bytes -> Quality check -> JPEG normalization -> SHA-256 TTL cache
  -> Live Vision-Language Model (Groq qwen/qwen3.8-27b primary when GROQ_API_KEY set,
     Gemini Vision when GEMINI_API_KEY set)
  -> Structured schema validation (separate crop / symptom / disease confidence)
  -> Conservative offline fallback only when no live vision API succeeds.
"""

import asyncio
import base64
import hashlib
import io
import json
import logging
import re
import time
from typing import Any

from PIL import Image, ImageFilter, ImageStat

from app.config import get_settings
from app.data.sample_data import PLANT_DISEASE_PROFILES
from app.database import get_db, now_iso
from app.services.agri_prompt import MASTER_SYSTEM_PROMPT
from app.services.farmer_profile import record_farmer_issue, upsert_farmer_profile
from app.services.http_pool import get_http_client

logger = logging.getLogger("farmer_helpline.vision")

_VISION_CACHE: dict[str, tuple[float, dict[str, Any]]] = {}
_VISION_CACHE_TTL_SEC = 1800.0
_VISION_CACHE_MAX = 100

_LOW_QUALITY_TA = (
    "📸 *புகைப்படத் தரம் போதவில்லை*\n\n"
    "அனுப்பிய புகைப்படம் மங்கலாக அல்லது மிக இருட்டாக/வெளிறியதாக உள்ளதால் பயிரின் அறிகுறிகளைத் தெளிவாகப் பார்க்க முடியவில்லை.\n\n"
    "*சிறந்த பரிசோதனைக்கு:*\n"
    "• பகல் வெளிச்சத்தில் பாதிக்கப்பட்ட பகுதியை அருகிலிருந்து தெளிவாக எடுக்கவும்.\n"
    "• முழுச் செடியின் புகைப்படத்தையும் சேர்த்து அனுப்பவும்.\n"
    "• பயிரின் பெயர் மற்றும் வயதைக் குறிப்பிடவும்."
)
_LOW_QUALITY_EN = (
    "📸 *Photo Quality Insufficient*\n\n"
    "The image is too blurry, small, dark, or overexposed to examine symptoms reliably.\n\n"
    "*For a clearer check:*\n"
    "• Take a sharp close-up photo of the affected area in natural daylight.\n"
    "• Also send one photo of the whole plant.\n"
    "• Mention the crop name and plant age."
)

_NON_PLANT_TA = (
    "🌱 *பயிர் புகைப்படம் அடையாளம் காணப்படவில்லை*\n\n"
    "இந்தப் புகைப்படத்தில் தாவரம், இலை, காய் அல்லது தானியம் தெளிவாகத் தெரியவில்லை.\n\n"
    "தயவுசெய்து பாதிக்கப்பட்ட இலை, பழம், தண்டு, கதிர் அல்லது வேரின் தெளிவான புகைப்படத்தை அனுப்பவும்."
)
_NON_PLANT_EN = (
    "🌱 *No Crop or Plant Detected*\n\n"
    "This photo does not clearly show plant leaves, fruits, stems, cobs, or roots.\n\n"
    "Please send a clear photo of the affected crop part."
)

_VISION_PROMPT = """You are an expert agricultural vision diagnostician helping Indian (especially Tamil Nadu) farmers on WhatsApp.
Carefully examine the ACTUAL uploaded image (any plant part: leaf, fruit, cob, grain, stem, root, flower, seed, or whole plant).

SUPPORTED CROPS (identify whenever visually supported, including others):
Tomato, Paddy, Maize, Banana, Potato, Cotton, Brinjal, Chilli, Mango, Sugarcane, Groundnut, Coconut, Onion, Grapes, Papaya, Lemon, Wheat.

STRICT RULES:
1. First verify whether the image shows a plant/crop and whether it is sharp enough to inspect.
2. NEVER invent symptoms that are not visible in the image.
3. Do NOT classify every damaged plant as a disease. Consider ALL applicable possibilities:
   - fungal/bacterial/viral disease
   - insect/pest damage (borers, worms, chewing, sucking)
   - nutrient deficiency
   - environmental stress (heat, sunscald, waterlogging, cracking)
   - physical/mechanical injury
   - healthy plant
4. Separate confidence for crop identification, symptom visibility, and disease certainty. Even when the exact disease is uncertain, ALWAYS report the crop name and visible symptoms if you can see them!
5. If maize/grain/fruit shows possible mould/fungal growth, clearly advise NOT to consume or feed the affected grain/produce until checked by a qualified agricultural expert.
6. NEVER invent pesticide names, chemical dosages, or fertilizer quantities. Recommend safe TNAU/ICAR-aligned inspection, sanitation, and IPM steps; advise consulting a local Agricultural Officer / KVK when uncertain or severe.
7. Write natural, simple, farmer-friendly Tamil (NO English jargon like "Unconfirmed Crop", "Low Confidence", or "Uncertain Classification" in Tamil fields!).
8. Ask exactly ONE short, specific follow-up question based on the visible evidence (e.g., for fruit damage: "பழத்தின் உள்ளே புழு உள்ளதா?").

Return ONLY valid JSON with these exact keys:
{
  "is_plant_image": true,
  "image_quality": "good",
  "crop_name": "Tomato",
  "crop_name_ta": "தக்காளி",
  "plant_part": "fruit",
  "plant_part_ta": "பழம்",
  "category": "disease|pest|nutrient_deficiency|environmental_stress|physical_damage|healthy|unclear",
  "disease_name": "Short label of main possibility (or Healthy / Damage needs inspection)",
  "disease_name_ta": "சாத்தியமான பிரச்சினை (எளிய தமிழில்)",
  "visible_symptoms_ta": ["காணப்படும் அறிகுறி 1", "அறிகுறி 2"],
  "visible_symptoms_en": ["visible symptom 1", "symptom 2"],
  "possible_causes_ta": ["சாத்தியமான காரணம் 1", "காரணம் 2"],
  "possible_causes_en": ["possible cause 1", "cause 2"],
  "supporting_evidence": "Brief visual reasoning",
  "uncertainty_ta": "எளிய தமிழில் நிச்சயமற்ற நிலை (தேவையெனில் மட்டும்)",
  "uncertainty_en": "Plain uncertainty note (if applicable)",
  "crop_confidence": "high|medium|low",
  "symptom_confidence": "high|medium|low",
  "disease_confidence": "high|medium|low",
  "recommended_actions_ta": ["செயல் 1", "செயல் 2", "செயல் 3"],
  "recommended_actions_en": ["action 1", "action 2", "action 3"],
  "follow_up_question_ta": "ஒரு முக்கியமான கேள்வி",
  "follow_up_question_en": "One targeted follow-up question",
  "expert_referral": true,
  "advice_ta": "Short combined Tamil summary",
  "advice_en": "Short combined English summary"
}"""


def assess_image_quality(image_bytes: bytes) -> dict[str, Any]:
    """Validate image bytes, resolution, brightness, sharpness, and plant-like color ratio."""
    if not image_bytes or len(image_bytes) < 64:
        return {"ok": False, "reason": "invalid_or_empty", "sharpness": 0.0, "brightness": 0.0, "green_ratio": 0.0, "plant_ratio": 0.0}
    try:
        img = Image.open(io.BytesIO(image_bytes))
        img.load()
        width, height = img.size
        if width < 80 or height < 80:
            return {"ok": False, "reason": "too_small", "sharpness": 0.0, "brightness": 0.0, "green_ratio": 0.0, "plant_ratio": 0.0}

        rgb = img.convert("RGB")
        small = rgb.resize((128, 128))
        gray = small.convert("L")
        brightness = float(ImageStat.Stat(gray).mean[0])
        edges = gray.filter(ImageFilter.FIND_EDGES).crop((2, 2, 126, 126))
        sharpness = float(ImageStat.Stat(edges).stddev[0])

        pixels = list(small.get_flattened_data() if hasattr(small, "get_flattened_data") else small.getdata())
        total = max(len(pixels), 1)
        greenish = sum(1 for r, g, b in pixels if g > b + 8 and g >= r * 0.85 and g > 35)
        earth_warm = sum(1 for r, g, b in pixels if r > b + 15 and r > 70 and b < 130)
        green_ratio = greenish / total
        plant_ratio = (greenish + earth_warm * 0.5) / total

        if brightness < 25:
            return {"ok": False, "reason": "too_dark", "sharpness": round(sharpness, 1), "brightness": round(brightness, 1), "green_ratio": round(green_ratio, 3), "plant_ratio": round(plant_ratio, 3)}
        if brightness > 240:
            return {"ok": False, "reason": "overexposed", "sharpness": round(sharpness, 1), "brightness": round(brightness, 1), "green_ratio": round(green_ratio, 3), "plant_ratio": round(plant_ratio, 3)}
        if sharpness < 6.0:
            return {"ok": False, "reason": "blurry", "sharpness": round(sharpness, 1), "brightness": round(brightness, 1), "green_ratio": round(green_ratio, 3), "plant_ratio": round(plant_ratio, 3)}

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
        return {"ok": False, "reason": "corrupt_image", "sharpness": 0.0, "brightness": 0.0, "green_ratio": 0.0, "plant_ratio": 0.0}


def _preprocess_to_jpeg(image_bytes: bytes, max_side: int = 1024) -> tuple[bytes, str]:
    """Normalize uploaded image to clean RGB JPEG (<=1024px) for fast, compatible Vision API calls."""
    try:
        img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
        if max(img.size) > max_side:
            img.thumbnail((max_side, max_side), Image.Resampling.LANCZOS)
        buf = io.BytesIO()
        img.save(buf, format="JPEG", quality=85, optimize=True)
        return buf.getvalue(), "image/jpeg"
    except Exception:
        return image_bytes, "image/jpeg"


def _parse_json_object(raw: str) -> dict[str, Any] | None:
    cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", (raw or "").strip(), flags=re.IGNORECASE).strip()
    try:
        data = json.loads(cleaned)
        return data if isinstance(data, dict) else None
    except Exception:
        m = re.search(r"\{.*\}", cleaned, re.DOTALL)
        if not m:
            return None
        try:
            data = json.loads(m.group(0))
            return data if isinstance(data, dict) else None
        except Exception:
            return None


def _build_user_prompt(note: str, context_summary: str) -> str:
    parts = [_VISION_PROMPT]
    if note and note.strip():
        parts.append(f"Farmer note/question: {note.strip()}")
    if context_summary and context_summary.strip():
        parts.append(f"Farmer context (use only to refine advice, never invent symptoms): {context_summary.strip()}")
    return "\n\n".join(parts)


async def _analyze_with_groq_vision(
    jpeg_bytes: bytes,
    mime_type: str,
    note: str,
    context_summary: str = "",
) -> dict[str, Any] | None:
    """Analyze crop photo using Groq multimodal vision model (qwen/qwen3.8-27b)."""
    settings = get_settings()
    if not settings.groq_api_key:
        return None
    b64 = base64.b64encode(jpeg_bytes).decode("ascii")
    url = "https://api.groq.com/openai/v1/chat/completions"
    headers = {"Authorization": f"Bearer {settings.groq_api_key}", "Content-Type": "application/json"}
    payload = {
        "model": settings.groq_vision_model,
        "messages": [
            {
                "role": "user",
                "content": [
                    {"type": "text", "text": _build_user_prompt(note, context_summary)},
                    {"type": "image_url", "image_url": {"url": f"data:{mime_type};base64,{b64}"}},
                ],
            }
        ],
        "temperature": 0.2,
        "max_tokens": 1100,
    }
    client = get_http_client(timeout=25.0)
    for attempt in range(2):
        try:
            resp = await client.post(url, headers=headers, json=payload, timeout=25.0)
            if resp.status_code in {429, 500, 502, 503, 504} and attempt == 0:
                await asyncio.sleep(0.8)
                continue
            if not resp.is_success:
                logger.warning("Groq Vision API returned status=%s model=%s", resp.status_code, settings.groq_vision_model)
                return None
            raw = resp.json()["choices"][0]["message"]["content"]
            parsed = _parse_json_object(raw)
            if parsed is not None:
                return parsed
            logger.warning("Groq Vision returned non-JSON payload (len=%d)", len(raw or ""))
            return None
        except Exception as exc:
            if attempt == 0:
                await asyncio.sleep(0.5)
                continue
            logger.warning("Groq Vision request failed: %s", type(exc).__name__)
            return None
    return None


async def _analyze_with_gemini(
    jpeg_bytes: bytes,
    mime_type: str,
    note: str,
    context_summary: str = "",
) -> dict[str, Any] | None:
    """Analyze crop photo using Gemini Vision (used when GEMINI_API_KEY is configured)."""
    settings = get_settings()
    if not settings.gemini_api_key:
        return None
    b64 = base64.b64encode(jpeg_bytes).decode("ascii")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{settings.gemini_model}:generateContent"
    headers = {"x-goog-api-key": settings.gemini_api_key, "Content-Type": "application/json"}
    payload = {
        "system_instruction": {"parts": [{"text": MASTER_SYSTEM_PROMPT}]},
        "contents": [
            {
                "parts": [
                    {"text": _build_user_prompt(note, context_summary)},
                    {"inline_data": {"mime_type": mime_type, "data": b64}},
                ]
            }
        ],
        "generationConfig": {"temperature": 0.2, "maxOutputTokens": 1100, "responseMimeType": "application/json"},
    }
    try:
        client = get_http_client(timeout=25.0)
        resp = await client.post(url, headers=headers, json=payload, timeout=25.0)
        if not resp.is_success:
            logger.warning("Gemini Vision API returned status=%s", resp.status_code)
            return None
        raw = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
        return _parse_json_object(raw)
    except Exception as exc:
        logger.warning("Gemini Vision request failed: %s", type(exc).__name__)
        return None


def _offline_image_diagnosis(note: str, quality: dict[str, Any]) -> dict[str, Any]:
    """Conservative fallback ONLY when no live vision API is reachable."""
    combined = (note or "").lower().strip()
    if combined and quality.get("plant_ratio", 0.0) >= 0.12:
        for profile in PLANT_DISEASE_PROFILES:
            if any(kw in combined for kw in profile["keywords"]):
                return {
                    "is_plant_image": True,
                    "image_quality": "good",
                    "crop_name": profile["crop_name"],
                    "crop_name_ta": profile["crop_name"],
                    "plant_part": "leaf",
                    "plant_part_ta": "இலை",
                    "category": "disease",
                    "disease_name": profile["disease_name"],
                    "disease_name_ta": profile["disease_name"],
                    "visible_symptoms_ta": [],
                    "visible_symptoms_en": [],
                    "possible_causes_ta": [profile["disease_name"]],
                    "possible_causes_en": [profile["disease_name"]],
                    "uncertainty_ta": "படத்தை மட்டும் வைத்து நோயை உறுதிப்படுத்த முடியாது.",
                    "uncertainty_en": "Visual notes alone cannot confirm a disease.",
                    "crop_confidence": "medium",
                    "symptom_confidence": "medium",
                    "disease_confidence": "low",
                    "recommended_actions_ta": [profile["advice_ta"]],
                    "recommended_actions_en": [profile["advice_en"]],
                    "follow_up_question_ta": "இந்தப் பாதிப்பு மற்ற செடிகளிலும் பரவுகிறதா?",
                    "follow_up_question_en": "Is this spreading to nearby plants?",
                    "expert_referral": True,
                    "advice_ta": profile["advice_ta"],
                    "advice_en": profile["advice_en"],
                }

    if quality.get("plant_ratio", 0.0) < 0.12:
        return {
            "is_plant_image": False,
            "image_quality": "unrelated",
            "crop_name": "Unknown",
            "crop_name_ta": "அடையாளம் காணப்படவில்லை",
            "plant_part": "",
            "plant_part_ta": "",
            "category": "unclear",
            "disease_name": "No crop detected",
            "disease_name_ta": "பயிர் அடையாளம் காணப்படவில்லை",
            "visible_symptoms_ta": [],
            "visible_symptoms_en": [],
            "possible_causes_ta": [],
            "possible_causes_en": [],
            "uncertainty_ta": "",
            "uncertainty_en": "",
            "crop_confidence": "low",
            "symptom_confidence": "low",
            "disease_confidence": "low",
            "recommended_actions_ta": [],
            "recommended_actions_en": [],
            "follow_up_question_ta": "",
            "follow_up_question_en": "",
            "expert_referral": False,
            "advice_ta": _NON_PLANT_TA,
            "advice_en": _NON_PLANT_EN,
        }

    return {
        "is_plant_image": True,
        "image_quality": "good",
        "crop_name": "Crop photo received",
        "crop_name_ta": "பயிர் புகைப்படம்",
        "plant_part": "plant",
        "plant_part_ta": "செடி",
        "category": "unclear",
        "disease_name": "Needs visual AI review",
        "disease_name_ta": "கூடுதல் விவரம் தேவை",
        "visible_symptoms_ta": [],
        "visible_symptoms_en": [],
        "possible_causes_ta": ["ஊட்டச்சத்து குறைபாடு", "பூச்சி தாக்குதல்", "பூஞ்சை அல்லது நீர் அழுத்தம்"],
        "possible_causes_en": ["Nutrient deficiency", "Pest damage", "Fungal or water stress"],
        "uncertainty_ta": "தற்போது இணையப் பார்வை AI சேவை கிடைக்காததால் படத்தின் துல்லியமான காரணத்தை உறுதிப்படுத்த முடியவில்லை.",
        "uncertainty_en": "Live visual AI is temporarily unavailable, so the exact cause cannot be confirmed right now.",
        "crop_confidence": "low",
        "symptom_confidence": "low",
        "disease_confidence": "low",
        "recommended_actions_ta": [
            "பாதிக்கப்பட்ட செடியின் இலை, தண்டு அல்லது காயை அருகிலிருந்து பரிசோதிக்கவும்.",
            "இலைகளின் அடிப்பகுதியில் பூச்சி அல்லது புழு உள்ளதா பார்க்கவும்.",
        ],
        "recommended_actions_en": [
            "Inspect the affected leaves, stem, or fruit closely.",
            "Check leaf undersides for insects or larvae.",
        ],
        "follow_up_question_ta": "இது எந்தப் பயிர் மற்றும் என்ன அறிகுறி தெரிகிறது?",
        "follow_up_question_en": "Which crop is this and what symptoms do you see?",
        "expert_referral": True,
        "advice_ta": "படத்தைச் சரியாகப் பகுப்பாய்வு செய்ய எந்தப் பயிர் மற்றும் என்ன மாற்றம் தெரிகிறது என்பதைக் குறிப்பிடவும்.",
        "advice_en": "Please mention the crop name and visible symptoms so I can advise more accurately.",
    }


def _normalize_result(raw: dict[str, Any], source: str, quality_reason: str) -> dict[str, Any]:
    """Validate and normalize structured model output before sending to WhatsApp."""
    is_plant = bool(raw.get("is_plant_image", True))
    img_q = str(raw.get("image_quality") or quality_reason).lower()
    crop_conf = str(raw.get("crop_confidence") or raw.get("confidence") or "medium").lower()
    sym_conf = str(raw.get("symptom_confidence") or crop_conf).lower()
    dis_conf = str(raw.get("disease_confidence") or raw.get("confidence") or "medium").lower()
    if crop_conf not in {"high", "medium", "low"}:
        crop_conf = "medium"
    if sym_conf not in {"high", "medium", "low"}:
        sym_conf = "medium"
    if dis_conf not in {"high", "medium", "low"}:
        dis_conf = "medium"

    def _as_list(val: Any) -> list[str]:
        if isinstance(val, list):
            return [str(x).strip() for x in val if str(x).strip()]
        if isinstance(val, str) and val.strip():
            return [val.strip()]
        return []

    needs_better = (not is_plant) or (img_q in {"poor", "unrelated"})
    overall_conf = dis_conf if is_plant else "low"
    advice_ta = str(raw.get("advice_ta") or "").strip() or (_NON_PLANT_TA if not is_plant else _LOW_QUALITY_TA if needs_better else "")
    advice_en = str(raw.get("advice_en") or "").strip() or (_NON_PLANT_EN if not is_plant else _LOW_QUALITY_EN if needs_better else "")

    return {
        "source": source,
        "is_plant_image": is_plant,
        "image_quality": img_q,
        "category": str(raw.get("category") or "unclear"),
        "crop_name": str(raw.get("crop_name") or "Unknown").strip(),
        "crop_name_ta": str(raw.get("crop_name_ta") or raw.get("crop_name") or "").strip(),
        "plant_part": str(raw.get("plant_part") or "").strip(),
        "plant_part_ta": str(raw.get("plant_part_ta") or "").strip(),
        "disease_name": str(raw.get("disease_name") or "Needs inspection").strip(),
        "disease_name_ta": str(raw.get("disease_name_ta") or raw.get("disease_name") or "").strip(),
        "visible_symptoms_ta": _as_list(raw.get("visible_symptoms_ta")),
        "visible_symptoms_en": _as_list(raw.get("visible_symptoms_en") or raw.get("symptoms")),
        "possible_causes_ta": _as_list(raw.get("possible_causes_ta")),
        "possible_causes_en": _as_list(raw.get("possible_causes_en") or raw.get("possible_causes")),
        "supporting_evidence": str(raw.get("supporting_evidence") or "").strip(),
        "uncertainty_ta": str(raw.get("uncertainty_ta") or "").strip(),
        "uncertainty_en": str(raw.get("uncertainty_en") or "").strip(),
        "crop_confidence": crop_conf,
        "symptom_confidence": sym_conf,
        "disease_confidence": dis_conf,
        "confidence": overall_conf,
        "recommended_actions_ta": _as_list(raw.get("recommended_actions_ta")),
        "recommended_actions_en": _as_list(raw.get("recommended_actions_en")),
        "follow_up_question_ta": str(raw.get("follow_up_question_ta") or "").strip(),
        "follow_up_question_en": str(raw.get("follow_up_question_en") or "").strip(),
        "expert_referral": bool(raw.get("expert_referral", raw.get("consult_officer", False))),
        "consult_officer": bool(raw.get("expert_referral", raw.get("consult_officer", False))),
        "needs_better_photo": needs_better,
        "advice_ta": advice_ta,
        "advice_en": advice_en,
        "follow_up_status": "Awaiting clearer photo" if needs_better else "Scheduled (3 days)",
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
                    str(diag.get("disease_name") or "Needs inspection"),
                    str(diag.get("confidence") or "low"),
                    str(diag.get("advice_ta") or ""),
                    str(diag.get("advice_en") or ""),
                    now_iso(),
                ),
            )
    except Exception:
        pass


def _update_profile_from_vision(farmer_phone: str, diag: dict[str, Any]) -> None:
    """Persist detected crop & symptoms for multi-turn follow-up questions."""
    if not farmer_phone or not diag.get("is_plant_image"):
        return
    try:
        crop = diag.get("crop_name") or ""
        if crop and crop.lower() not in {"unknown", "crop photo received"} and diag.get("crop_confidence") in {"high", "medium"}:
            upsert_farmer_profile(farmer_phone, current_crops=crop)
        symptoms = ", ".join((diag.get("visible_symptoms_en") or [])[:3])
        causes = ", ".join((diag.get("possible_causes_en") or [])[:3])
        issue_note = f"{crop} ({diag.get('plant_part') or 'plant'}): {diag.get('disease_name')}"
        if symptoms:
            issue_note += f" — {symptoms}"
        rec_note = f"Possible causes: {causes}" if causes else (diag.get("advice_en") or "")
        record_farmer_issue(farmer_phone, issue_note, rec_note)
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
            "crop_name_ta": "அடையாளம் காணப்படவில்லை",
            "plant_part": "",
            "plant_part_ta": "",
            "disease_name": "Insufficient image quality",
            "disease_name_ta": "புகைப்படத் தரம் போதவில்லை",
            "visible_symptoms_ta": [],
            "visible_symptoms_en": [],
            "possible_causes_ta": [],
            "possible_causes_en": [],
            "uncertainty_ta": "",
            "uncertainty_en": "",
            "crop_confidence": "low",
            "symptom_confidence": "low",
            "disease_confidence": "low",
            "confidence": "low",
            "recommended_actions_ta": [],
            "recommended_actions_en": [],
            "follow_up_question_ta": "",
            "follow_up_question_en": "",
            "expert_referral": False,
            "needs_better_photo": True,
            "consult_officer": False,
            "advice_ta": _LOW_QUALITY_TA,
            "advice_en": _LOW_QUALITY_EN,
            "follow_up_status": "Awaiting clearer photo",
        }
        _persist_diagnosis(farmer_phone, channel, filename, diag)
        return diag

    jpeg_bytes, norm_mime = _preprocess_to_jpeg(image_bytes)
    cache_key = hashlib.sha256(jpeg_bytes + b"|" + (note or "").encode("utf-8") + b"|" + (context_summary or "").encode("utf-8")).hexdigest()
    now_m = time.monotonic()
    cached = _VISION_CACHE.get(cache_key)
    if cached and (now_m - cached[0]) < _VISION_CACHE_TTL_SEC:
        diag = dict(cached[1])
        diag["cache_hit"] = True
        _persist_diagnosis(farmer_phone, channel, filename, diag)
        _update_profile_from_vision(farmer_phone, diag)
        return diag

    raw_result: dict[str, Any] | None = None
    source = "Conservative Offline Plant Screening"
    settings = get_settings()

    if settings.groq_api_key:
        raw_result = await _analyze_with_groq_vision(jpeg_bytes, norm_mime, note, context_summary=context_summary)
        if raw_result:
            source = f"Groq Vision ({settings.groq_vision_model})"

    if raw_result is None and settings.gemini_api_key:
        raw_result = await _analyze_with_gemini(jpeg_bytes, norm_mime, note, context_summary=context_summary)
        if raw_result:
            source = f"Gemini Vision ({settings.gemini_model})"

    if raw_result is None:
        raw_result = _offline_image_diagnosis(note, quality)

    diag = _normalize_result(raw_result, source=source, quality_reason=quality["reason"])
    if source != "Conservative Offline Plant Screening":
        if len(_VISION_CACHE) >= _VISION_CACHE_MAX:
            oldest = min(_VISION_CACHE, key=lambda k: _VISION_CACHE[k][0])
            _VISION_CACHE.pop(oldest, None)
        _VISION_CACHE[cache_key] = (now_m, dict(diag))

    _persist_diagnosis(farmer_phone, channel, filename, diag)
    _update_profile_from_vision(farmer_phone, diag)
    return diag
