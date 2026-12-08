"""Optional Farmer Profile persistence and natural-language profile extraction."""

import re
from typing import Any

from app.database import get_db, now_iso

_SOIL_PATTERNS = {
    "black soil": ["black soil", "black cotton", "karisal", "கரிசல்"],
    "red soil": ["red soil", "red loam", "semman", "செம்மண்"],
    "alluvial soil": ["alluvial", "vandal", "வண்டல்"],
    "sandy soil": ["sandy soil", "sandy loam", "manal", "மணல்"],
    "clay soil": ["clay soil", "kaliman", "களிமண்"],
    "laterite soil": ["laterite", "செம்புறை"],
    "loamy soil": ["loamy", "loam", "வளமான மண்"],
    "saline soil": ["saline", "உவர் மண்"],
    "alkaline soil": ["alkaline", "kalari", "களர் மண்"],
}

_IRRIGATION_PATTERNS = {
    "drip irrigation": ["drip", "சொட்டு நீர்"],
    "sprinkler irrigation": ["sprinkler", "தெளிப்பு நீர்"],
    "borewell": ["borewell", "bore well", "போர்வெல்", "ஆழ்துளை"],
    "canal / river": ["canal", "river", "வாய்க்கால்", "ஆற்றுப் பாசனம்"],
    "rainfed": ["rainfed", "maanavari", "மானாவாரி"],
}


def get_farmer_profile(farmer_phone: str) -> dict[str, Any]:
    with get_db() as conn:
        row = conn.execute(
            "SELECT farmer_phone, state, district, village, preferred_language, land_area, irrigation_type, soil_type, current_crops, updated_at "
            "FROM farmer_profiles WHERE farmer_phone = ?",
            (farmer_phone,),
        ).fetchone()
    if not row:
        return {"farmer_phone": farmer_phone}
    return {k: v for k, v in dict(row).items() if v is not None}


def upsert_farmer_profile(farmer_phone: str, **fields: str | None) -> dict[str, Any]:
    existing = get_farmer_profile(farmer_phone)
    merged = {
        "state": fields.get("state") or existing.get("state"),
        "district": fields.get("district") or existing.get("district"),
        "village": fields.get("village") or existing.get("village"),
        "preferred_language": fields.get("preferred_language") or existing.get("preferred_language") or "ta",
        "land_area": fields.get("land_area") or existing.get("land_area"),
        "irrigation_type": fields.get("irrigation_type") or existing.get("irrigation_type"),
        "soil_type": fields.get("soil_type") or existing.get("soil_type"),
        "current_crops": fields.get("current_crops") or existing.get("current_crops"),
    }
    ts = now_iso()
    with get_db() as conn:
        conn.execute(
            """
            INSERT INTO farmer_profiles (
                farmer_phone, state, district, village, preferred_language,
                land_area, irrigation_type, soil_type, current_crops, updated_at
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            ON CONFLICT(farmer_phone) DO UPDATE SET
                state = excluded.state,
                district = excluded.district,
                village = excluded.village,
                preferred_language = excluded.preferred_language,
                land_area = excluded.land_area,
                irrigation_type = excluded.irrigation_type,
                soil_type = excluded.soil_type,
                current_crops = excluded.current_crops,
                updated_at = excluded.updated_at
            """,
            (
                farmer_phone,
                merged["state"],
                merged["district"],
                merged["village"],
                merged["preferred_language"],
                merged["land_area"],
                merged["irrigation_type"],
                merged["soil_type"],
                merged["current_crops"],
                ts,
            ),
        )
    return get_farmer_profile(farmer_phone)


def extract_and_save_profile_hints(farmer_phone: str, text: str, detected_location: str | None = None) -> dict[str, Any]:
    """Capture optional soil, irrigation, land area, and crop details naturally without nagging."""
    lowered = text.lower()
    updates: dict[str, str | None] = {}

    for soil_name, kws in _SOIL_PATTERNS.items():
        if any(k in lowered for k in kws):
            updates["soil_type"] = soil_name
            break

    for irr_name, kws in _IRRIGATION_PATTERNS.items():
        if any(k in lowered for k in kws):
            updates["irrigation_type"] = irr_name
            break

    area_m = re.search(r"(\d+(?:\.\d+)?)\s*(acres?|hectares?|ha|cents?|ஏக்கர்)", lowered)
    if area_m:
        updates["land_area"] = f"{area_m.group(1)} {area_m.group(2)}"

    if detected_location and detected_location not in {"madurai", ""}:
        updates["district"] = detected_location

    if updates:
        return upsert_farmer_profile(farmer_phone, **updates)
    return get_farmer_profile(farmer_phone)
