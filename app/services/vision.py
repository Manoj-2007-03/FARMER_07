"""Plant Photo Diagnosis service (Gemini Vision + Offline Image Analysis fallback)."""

import base64
import io
import json
import re
from typing import Any

import httpx
from PIL import Image

from app.config import get_settings
from app.data.sample_data import PLANT_DISEASE_PROFILES
from app.database import get_db, now_iso
from app.services.agri_prompt import MASTER_SYSTEM_PROMPT


async def _analyze_with_gemini(image_bytes: bytes, mime_type: str, note: str) -> dict[str, Any] | None:
    settings = get_settings()
    if not settings.gemini_api_key:
        return None
    b64 = base64.b64encode(image_bytes).decode("utf-8")
    prompt = (
        f"Farmer note: '{note or 'No extra note'}'. "
        "Analyze visible symptoms in this crop/plant photo carefully. "
        "Clearly indicate diagnostic uncertainty if the image or note is inconclusive, avoid recommending unapproved/banned pesticides or blind chemical mixes, "
        "and recommend consulting a local Agricultural Officer or KVK for severe outbreaks. "
        "Respond ONLY in valid JSON with keys: "
        "crop_name, disease_name, confidence, advice_ta (simple actionable Tamil), advice_en (concise English)."
    )
    url = (
        f"https://generativelanguage.googleapis.com/v1beta/models/{settings.gemini_model}:generateContent"
        f"?key={settings.gemini_api_key}"
    )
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
    }
    try:
        async with httpx.AsyncClient(timeout=20.0) as client:
            resp = await client.post(url, json=payload)
            resp.raise_for_status()
            raw = resp.json()["candidates"][0]["content"]["parts"][0]["text"]
            cleaned = re.sub(r"^```json\s*|\s*```$", "", raw.strip(), flags=re.MULTILINE)
            return json.loads(cleaned)
    except Exception:
        return None


def _offline_image_diagnosis(image_bytes: bytes, filename: str, note: str) -> dict[str, Any]:
    """Inspect image color distribution and metadata to select the closest disease profile."""
    combined = f"{filename} {note}".lower()
    for profile in PLANT_DISEASE_PROFILES:
        if any(kw in combined for kw in profile["keywords"]):
            return profile

    try:
        img = Image.open(io.BytesIO(image_bytes)).convert("RGB").resize((64, 64))
        pixels = list(img.getdata())
        avg_r = sum(p[0] for p in pixels) / len(pixels)
        avg_g = sum(p[1] for p in pixels) / len(pixels)
        avg_b = sum(p[2] for p in pixels) / len(pixels)
        # Yellow/brown dominance suggests blast/blight; pale green/white suggests leaf curl/mosaic
        if avg_r > avg_g * 0.95 and avg_b < 90:
            return PLANT_DISEASE_PROFILES[1]  # Rice Blast
        if avg_g > avg_r and avg_b > 95:
            return PLANT_DISEASE_PROFILES[2]  # Leaf Curl
    except Exception:
        pass

    return PLANT_DISEASE_PROFILES[0]  # Default: Tomato Early Blight


async def diagnose_plant_photo(
    image_bytes: bytes,
    filename: str = "leaf.jpg",
    mime_type: str = "image/jpeg",
    note: str = "",
    farmer_phone: str = "+91-9876543210",
    channel: str = "whatsapp",
) -> dict[str, Any]:
    gemini_result = await _analyze_with_gemini(image_bytes, mime_type, note)
    source = "Gemini Vision AI" if gemini_result else "Stage-1 Plant Pathology Engine (Demo)"
    diagnosis = gemini_result or _offline_image_diagnosis(image_bytes, filename, note)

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
                diagnosis["crop_name"],
                diagnosis["disease_name"],
                diagnosis["confidence"],
                diagnosis["advice_ta"],
                diagnosis["advice_en"],
                now_iso(),
            ),
        )

    return {
        "source": source,
        "crop_name": diagnosis["crop_name"],
        "disease_name": diagnosis["disease_name"],
        "confidence": diagnosis["confidence"],
        "advice_ta": diagnosis["advice_ta"],
        "advice_en": diagnosis["advice_en"],
        "follow_up_status": "Scheduled (3 days)",
    }
